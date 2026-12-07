"""Drop and recreate every table, then seed: python -m scripts.reset_db (make reset)."""

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.shared.db import Base, get_engine
from scripts.seed import seed_all

# Importing the models registers every table on Base.metadata.
MODEL_MODULES = [
    "app.platform.models",
    "app.ai_gateway.models",
    "app.identity.models",
    "app.pricing.models",
    "app.proposal.models",
    "app.policy.models",
    "app.claims.models",
    "app.knowledge.models",
    "app.agents.models",
]


# Import every module's models so create_all sees all tables.
def load_models() -> None:
    """Import all model modules."""
    for name in MODEL_MODULES:
        __import__(name)


# Recreate the schema from scratch; never run against real data.
def reset(session_engine=None) -> None:
    """Drop all tables, create them again and seed."""
    load_models()
    engine = session_engine or get_engine()
    with engine.begin() as conn:
        conn.execute(text("create extension if not exists vector"))
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed_all(session)


if __name__ == "__main__":
    reset()
    print("database reset and seeded")
