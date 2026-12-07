"""Ingest approved documents: parse front matter, split by heading, sanitise, embed, store."""

import hashlib
import re
from datetime import date
from pathlib import Path

import yaml
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.ai_gateway.guards import injection_score
from app.knowledge.embeddings import embed
from app.knowledge.models import KnowledgeChunk, KnowledgeDocument

FRONT_MATTER_RE = re.compile(r"\A---\n(.*?)\n---\n(.*)\Z", re.DOTALL)
HEADING_RE = re.compile(r"^## (.+)$", re.MULTILINE)


# Split a markdown file into its metadata dictionary and body text.
def parse_document(raw: str) -> tuple[dict, str]:
    """Return (front matter, body); raises ValueError when the header is missing."""
    match = FRONT_MATTER_RE.match(raw.replace("\r\n", "\n"))
    if match is None:
        raise ValueError("document has no front matter")
    return yaml.safe_load(match.group(1)), match.group(2)


# One chunk per "##" section, with the document title and plan in front for the embedding.
def split_sections(body: str) -> list[tuple[str, str]]:
    """Return (section heading, section text) pairs."""
    parts = HEADING_RE.split(body)
    return [(parts[i].strip(), parts[i + 1].strip()) for i in range(1, len(parts) - 1, 2)]


# Supersede the older version of the same title: it ends the day before the new one starts.
def supersede_older(session: Session, title: str, plan: str, new_effective: date) -> None:
    """Set superseded_on on earlier versions that are still open."""
    older = select(KnowledgeDocument).where(
        KnowledgeDocument.title == title,
        KnowledgeDocument.plan == plan,
        KnowledgeDocument.superseded_on.is_(None),
        KnowledgeDocument.effective_date < new_effective,
    )
    for document in session.scalars(older):
        document.superseded_on = new_effective.fromordinal(new_effective.toordinal() - 1)


# Ingest one file; returns the status (INDEXED, SKIPPED_NOT_APPROVED or UNCHANGED).
def ingest_text(session: Session, raw: str) -> str:
    """Store a document and its chunks; the same bytes twice change nothing."""
    meta, body = parse_document(raw)
    if meta.get("status") != "APPROVED":
        return "SKIPPED_NOT_APPROVED"
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    if session.scalar(select(KnowledgeDocument.id).where(KnowledgeDocument.sha256 == digest)):
        return "UNCHANGED"
    effective = date.fromisoformat(str(meta["effective_date"]))
    superseded = meta.get("superseded_on")
    document = KnowledgeDocument(
        title=meta["title"],
        doc_type=meta["doc_type"],
        plan=meta["plan"],
        version=str(meta["version"]),
        effective_date=effective,
        superseded_on=date.fromisoformat(str(superseded)) if superseded else None,
        audience=meta["audience"],
        sha256=digest,
    )
    session.add(document)
    session.flush()
    supersede_older(session, document.title, document.plan, effective)
    sections = split_sections(body)
    texts = [f"{document.title} ({document.plan}) - {name}\n{text}" for name, text in sections]
    for ordinal, ((name, text), vector) in enumerate(zip(sections, embed(texts), strict=True)):
        session.add(
            KnowledgeChunk(
                document_id=document.id,
                section=name,
                ordinal=ordinal,
                text=text,
                flagged=bool(injection_score(text)),  # instruction-like text is quarantined
                embedding=vector,
            )
        )
    return "INDEXED"


# Ingest every markdown file under a folder (approved and adversarial samples).
def ingest_folder(session: Session, folder: Path) -> dict[str, int]:
    """Return a count of results per status."""
    counts: dict[str, int] = {}
    for path in sorted(folder.rglob("*.md")):
        status = ingest_text(session, path.read_text(encoding="utf-8"))
        counts[status] = counts.get(status, 0) + 1
    return counts


# Admin: stop a document from being searched; chunks are deleted by purge.
def withdraw(session: Session, document_id) -> None:
    """Mark the document WITHDRAWN."""
    session.execute(
        update(KnowledgeDocument)
        .where(KnowledgeDocument.id == document_id)
        .values(state="WITHDRAWN")
    )
