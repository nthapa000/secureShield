"""Knowledge routes: POST /api/ai/knowledge/ask and the admin document list (owner: Track C)."""

from typing import Any

from fastapi import APIRouter, Body, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_gateway.public import finish_trace, start_trace
from app.knowledge import fakes  # noqa: F401  (registers the fake handler)
from app.knowledge.models import KnowledgeDocument
from app.knowledge.service import answer_question
from app.shared.auth import CurrentUser, current_user, require_roles
from app.shared.db import get_session

router = APIRouter()

MAX_QUESTION_CHARS = 500  # brief: AI-B input cap
STAFF_ROLES = {"CLAIMS_OFFICER", "SENIOR_CLAIMS_MANAGER", "UNDERWRITER", "ADMIN"}
OUTCOMES = {
    "ANSWER": "ok",
    "FALLBACK": "fallback",
    "NOT_FOUND": "not_found",
    "NO_ACCESS": "blocked",
}


# Ask a question; the reply is built by code around the model's grounded answer.
@router.post("/ai/knowledge/ask")
def ask(
    body: dict[str, Any] = Body(...),
    user: CurrentUser = Depends(current_user),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return a grounded answer, NOT_FOUND, NO_ACCESS, CLARIFY or the fallback."""
    trace = start_trace(
        session, "knowledge", user.id, str(body.get("question", "")), MAX_QUESTION_CHARS
    )
    reply = answer_question(
        session,
        trace,
        trace.input_masked,
        role="STAFF" if user.role in STAFF_ROLES else "CUSTOMER",
        plan_id=body.get("planId"),
        policy_start=body.get("policyStartDate"),
    )
    outcome = OUTCOMES.get(reply["mode"], "clarify")
    finish_trace(
        session,
        trace,
        output=reply,
        outcome=outcome,
        sources=reply["sources"],
        confidence=reply["confidence"],
    )
    return reply


# Admin: the indexed documents with their state (upload and withdraw are COULD).
@router.get("/knowledge/documents")
def list_documents(
    _admin: CurrentUser = Depends(require_roles("ADMIN")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return every document with version, audience and state."""
    rows = session.scalars(select(KnowledgeDocument).order_by(KnowledgeDocument.title)).all()
    items = [
        {
            "id": str(row.id),
            "title": row.title,
            "version": row.version,
            "audience": row.audience,
            "state": row.state,
            "effectiveDate": row.effective_date.isoformat(),
            "supersededOn": row.superseded_on.isoformat() if row.superseded_on else None,
        }
        for row in rows
    ]
    return {"items": items, "page": 1, "size": len(items), "total": len(items)}
