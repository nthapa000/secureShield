"""Platform routes: health check and the simulated inbox."""

from fastapi import APIRouter, Depends
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.platform.models import EmailOutbox
from app.shared.auth import CurrentUser, current_user
from app.shared.db import get_session

router = APIRouter()


# Liveness plus a database round trip.
@router.get("/health")
def health(session: Session = Depends(get_session, scope="function")) -> dict:
    """Return ok when the database answers."""
    session.execute(text("select 1"))
    return {"status": "ok", "database": "ok"}


# The caller's simulated emails, newest first.
@router.get("/me/inbox")
def inbox(
    page: int = 1,
    size: int = 20,
    user: CurrentUser = Depends(current_user),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """List the caller's inbox (Phase 0: first page only, no total count query)."""
    query = (
        select(EmailOutbox.subject, EmailOutbox.body, EmailOutbox.created_at)
        .where(EmailOutbox.user_id == user.id)
        .order_by(EmailOutbox.created_at.desc())
        .limit(min(size, 100))
    )
    rows = session.execute(query).all()
    items = [
        {"subject": r.subject, "body": r.body, "createdAt": r.created_at.isoformat()} for r in rows
    ]
    return {"items": items, "page": page, "size": size, "total": len(items)}
