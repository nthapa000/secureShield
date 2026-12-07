"""What other modules may use from platform: audit rows and simulated emails."""

from uuid import UUID

from sqlalchemy.orm import Session

from app.platform.models import AuditLog, EmailOutbox


# Insert one audit row in the caller's transaction.
def write_audit(
    session: Session,
    *,
    actor_id: UUID | None,
    actor_role: str,
    action: str,
    entity: str,
    entity_id: str,
    details: dict,
) -> None:
    """Record who did what to which record."""
    session.add(
        AuditLog(
            actor_id=actor_id,
            actor_role=actor_role,
            action=action,
            entity=entity,
            entity_id=entity_id,
            details=details,
        )
    )


# Insert one simulated email in the caller's transaction.
def queue_email(session: Session, *, user_id: UUID, subject: str, body: str) -> None:
    """Queue an email that appears in the user's Inbox."""
    session.add(EmailOutbox(user_id=user_id, subject=subject, body=body))
