"""Seed the three AI kill switches (all on)."""

from sqlalchemy.orm import Session

from app.ai_gateway.models import AiSwitch

AI_MODULES = ("advisor", "knowledge", "agents")


# Insert any missing switch row as enabled.
def seed(session: Session) -> None:
    """Make sure every AI module has a switch row."""
    for module in AI_MODULES:
        if session.get(AiSwitch, module) is None:
            session.add(AiSwitch(module=module, enabled=True))
