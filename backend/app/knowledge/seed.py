"""Seed data loader for the knowledge module: builds the index from data/knowledge/."""

from pathlib import Path

from sqlalchemy.orm import Session

from app.config import get_settings
from app.knowledge.ingest import ingest_folder


# Index the approved and adversarial sample documents (the DRAFT note is skipped).
def seed(session: Session) -> None:
    """Ingest data/knowledge; the index is rebuilt by make reset, never committed."""
    ingest_folder(session, Path(get_settings().data_dir) / "knowledge")
