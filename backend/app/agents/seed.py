"""Seed data for the agents module: the 'all' pause switch, not paused."""

from sqlalchemy.orm import Session

from app.agents.models import AgentSwitch


# Insert the 'all' switch (running) when it is missing.
def seed(session: Session) -> None:
    """Make sure agents are running by default."""
    if session.get(AgentSwitch, "all") is None:
        session.add(AgentSwitch(agent="all", paused=False))
