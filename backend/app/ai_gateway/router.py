"""AI admin routes: kill switches and today's stats."""

from datetime import UTC, datetime

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai_gateway import service
from app.ai_gateway.models import AiSwitch
from app.ai_gateway.schemas import SwitchUpdate
from app.platform.public import write_audit
from app.shared import clock
from app.shared.auth import CurrentUser, require_roles
from app.shared.db import get_session
from app.shared.errors import AppError

router = APIRouter()


# All kill switches (ADMIN only).
@router.get("/admin/ai-switches")
def list_switches(
    _admin: CurrentUser = Depends(require_roles("ADMIN")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return each AI module and whether it is on."""
    rows = session.scalars(select(AiSwitch).order_by(AiSwitch.module)).all()
    return {"items": [{"module": row.module, "enabled": row.enabled} for row in rows]}


# Turn one AI module on or off, with an audit row.
@router.put("/admin/ai-switches/{module}")
def set_switch(
    module: str,
    body: SwitchUpdate,
    admin: CurrentUser = Depends(require_roles("ADMIN")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Flip the kill switch for a module."""
    switch = session.get(AiSwitch, module)
    if switch is None:
        raise AppError("NOT_FOUND", "That AI module does not exist.", 404)
    switch.enabled, switch.changed_by, switch.changed_at = body.enabled, admin.id, clock.now()
    write_audit(
        session,
        actor_id=admin.id,
        actor_role=admin.role,
        action="AI_SWITCH_CHANGED",
        entity="ai_switch",
        entity_id=module,
        details={"enabled": body.enabled},
    )
    return {"module": module, "enabled": body.enabled}


# Today's AI numbers: counts by module and outcome, guard hits, tokens, cost, latency.
@router.get("/admin/ai-stats")
def ai_stats(
    _admin: CurrentUser = Depends(require_roles("ADMIN")),
    session: Session = Depends(get_session, scope="function"),
) -> dict:
    """Return today's (UTC) AI stats from ai_interactions."""
    return service.ai_stats(session, datetime.now(UTC).date())
