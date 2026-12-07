"""Retrieval: filter in SQL first (audience, plan, version, state), then vector top 10, top 4."""

from datetime import date

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.knowledge.embeddings import embed, rerank_scores
from app.knowledge.models import KnowledgeChunk, KnowledgeDocument

CANDIDATES = 10
TOP_K = 4
POLICY_WORDING = "POLICY_WORDING"


# One retrieved passage with its source and cosine similarity.
class Found:
    """A passage returned by search."""

    def __init__(self, chunk, document, score):
        self.chunk_id = chunk.id
        self.document = document.title
        self.section = chunk.section
        self.version = document.version
        self.audience = document.audience
        self.text = chunk.text
        self.score = round(float(score), 4)


# The version filter: wording uses the policy start date, every other document uses today.
def version_filter(wording_date: date, today: date):
    """Return the SQL condition that keeps only documents in force."""

    def in_force(day: date):
        open_end = or_(
            KnowledgeDocument.superseded_on.is_(None), KnowledgeDocument.superseded_on >= day
        )
        return and_(KnowledgeDocument.effective_date <= day, open_end)

    wording = and_(KnowledgeDocument.doc_type == POLICY_WORDING, in_force(wording_date))
    return or_(wording, and_(KnowledgeDocument.doc_type != POLICY_WORDING, in_force(today)))


# Top passages for a question under the filters; staff may read customer documents too.
def search_passages(
    session: Session,
    question: str,
    *,
    audiences: list[str],
    plan_name: str | None,
    wording_date: date,
    today: date,
) -> list[Found]:
    """Return up to TOP_K passages, best first."""
    vector = embed([question])[0]
    distance = KnowledgeChunk.embedding.cosine_distance(vector)
    conditions = [
        KnowledgeDocument.state == "INDEXED",
        KnowledgeDocument.audience.in_(audiences),
        KnowledgeChunk.flagged.is_(False),
        version_filter(wording_date, today),
    ]
    if plan_name:
        conditions.append(KnowledgeDocument.plan.in_([plan_name, "ALL"]))
    statement = (
        select(KnowledgeChunk, KnowledgeDocument, distance)
        .join(KnowledgeDocument, KnowledgeDocument.id == KnowledgeChunk.document_id)
        .where(*conditions)
        .order_by(distance)
        .limit(CANDIDATES)
    )
    rows = session.execute(statement).all()
    if not rows:
        return []
    texts = [f"{document.title} - {chunk.section} {chunk.text}" for chunk, document, _ in rows]
    order = sorted(
        zip(rerank_scores(question, texts), rows, strict=True), key=lambda pair: -pair[0]
    )
    return [Found(chunk, document, 1 - dist) for _, (chunk, document, dist) in order[:TOP_K]]
