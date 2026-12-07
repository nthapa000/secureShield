"""Seed every module in dependency order: python -m scripts.seed."""

from sqlalchemy.orm import Session

from app.agents.seed import seed as seed_agents
from app.ai_gateway.seed import seed as seed_ai_gateway
from app.claims.seed import seed as seed_claims
from app.identity.seed import seed as seed_identity
from app.knowledge.seed import seed as seed_knowledge
from app.policy.seed import seed as seed_policy
from app.pricing.seed import seed as seed_pricing
from app.shared.db import get_engine


# Run each module's seed(session) in one transaction.
def seed_all(session: Session) -> None:
    """Load all seed data (each module's seed is safe to run again)."""
    for seed in (
        seed_ai_gateway,
        seed_identity,
        seed_pricing,
        seed_knowledge,
        seed_policy,
        seed_claims,
        seed_agents,
    ):
        seed(session)
    session.commit()


if __name__ == "__main__":
    with Session(get_engine()) as db_session:
        seed_all(db_session)
    print("seeded")
