"""Knowledge routes (Phase 0: gateway plumbing plus a fixed answer; owner: Track C)."""

from typing import Any

from fastapi import APIRouter, Body, Depends
from sqlalchemy.orm import Session

from app.ai_gateway.public import AiUnavailable, complete, finish_trace, start_trace
from app.knowledge import fakes  # noqa: F401  (registers the fake handler)
from app.knowledge.public import search
from app.knowledge.schemas import GroundedAnswer
from app.shared import clock
from app.shared.auth import CurrentUser, current_user, require_roles
from app.shared.db import get_session

router = APIRouter()

MAX_QUESTION_CHARS = 500  # brief: AI-B input cap
DISCLAIMER = (
    "Answers come only from approved SecureShield documents. A claims officer decides every claim."
)


# POST /api/ai/knowledge/ask: guard, answer with the (fake) model, FALLBACK shows passages.
@router.post("/ai/knowledge/ask")
def ask(
    body: dict[str, Any] = Body(...),
    user: CurrentUser = Depends(current_user),
    session: Session = Depends(get_session),
) -> dict:
    """Return a grounded answer or the fallback with top passages."""
    trace = start_trace(session, "knowledge", user.id, body.get("question", ""), MAX_QUESTION_CHARS)
    passages = search(
        session,
        trace.input_masked,
        audience="CUSTOMER",
        plan_id=body.get("planId"),
        as_of=clock.today(),
    )
    top = passages[0]
    evidence = [
        {
            "document": top.document,
            "section": top.section,
            "version": top.version,
            "score": top.score,
        }
    ]
    try:
        result = complete(
            trace,
            "knowledge/answer",
            {"question": trace.input_masked, "chunks": top.text},
            GroundedAnswer,
            "mid",
        )
    except AiUnavailable:
        reply = {
            "mode": "FALLBACK",
            "answer": None,
            "confidence": "LOW",
            "sources": [],
            "passages": [
                {
                    "document": top.document,
                    "section": top.section,
                    "version": top.version,
                    "text": top.text,
                }
            ],
            "followUpRequired": True,
            "nextStep": "CUSTOMER_CARE",
            "disclaimer": DISCLAIMER,
        }
        finish_trace(session, trace, output=reply, outcome="fallback")
        return reply
    reply = {
        "answer": result.answer,
        "confidence": "HIGH",
        "sources": [{"document": top.document, "section": top.section, "version": top.version}],
        "followUpRequired": False,
        "nextStep": None,
        "evidence": evidence,
        "filters": {
            "planId": body.get("planId"),
            "asOf": clock.today().isoformat(),
            "audience": "CUSTOMER",
            "wordingVersion": top.version,
        },
        "mode": "ANSWER",
        "disclaimer": DISCLAIMER,
    }
    finish_trace(
        session, trace, output=reply, outcome="ok", sources=reply["sources"], confidence="HIGH"
    )
    return reply


# COULD stubs for the admin document routes (task C7).
@router.get("/knowledge/documents")
def list_documents(_admin: CurrentUser = Depends(require_roles("ADMIN"))) -> dict:
    """Return the documents (empty for now)."""
    return {"items": [], "page": 1, "size": 20, "total": 0}


@router.post("/knowledge/documents", status_code=201)
def upload_document(
    body: dict[str, Any] = Body(default={}), _admin: CurrentUser = Depends(require_roles("ADMIN"))
) -> dict:
    """Pretend the document was ingested."""
    return {"status": "INDEXED"}


@router.post("/knowledge/documents/{document_id}/reindex")
def reindex(document_id: str, _admin: CurrentUser = Depends(require_roles("ADMIN"))) -> dict:
    """Pretend the document was re-indexed."""
    return {"documentId": document_id, "status": "INDEXED"}
