"""Shared test setup: a throwaway Postgres database, rolled-back sessions and a client."""

import os

os.environ["LLM_PROVIDER"] = "fake"  # tests never call a real model

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.config import get_settings
from app.main import app
from app.shared.auth import create_access_token
from app.shared.db import Base, get_session
from scripts.reset_db import load_models
from scripts.seed import seed_all

TEST_DB_NAME = "secureshield_test"
# Demo accounts (AGENTS.md section 6) and their roles; real lookup arrives with task A2.
DEMO_ROLES = {
    "neha.kulkarni@example.com": ("00000000-0000-4000-8000-000000000001", "CUSTOMER"),
    "priya.nair@example.com": ("00000000-0000-4000-8000-000000000002", "CUSTOMER"),
    "sunil.pawar@secureshield.example": ("00000000-0000-4000-8000-000000000003", "CLAIMS_OFFICER"),
    "rahul.verma@secureshield.example": (
        "00000000-0000-4000-8000-000000000004",
        "SENIOR_CLAIMS_MANAGER",
    ),
    "meena.iyer@secureshield.example": ("00000000-0000-4000-8000-000000000005", "UNDERWRITER"),
    "admin@secureshield.example": ("00000000-0000-4000-8000-000000000006", "ADMIN"),
}


# Create secureshield_test once per run, with the vector extension and every table.
@pytest.fixture(scope="session")
def test_engine():
    """Return an engine for the test database."""
    base_url = make_url(get_settings().database_url)
    admin = create_engine(base_url.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as conn:
        exists = conn.execute(
            text("select 1 from pg_database where datname = :n"), {"n": TEST_DB_NAME}
        ).scalar()
        if not exists:
            conn.execute(text(f"create database {TEST_DB_NAME}"))
    admin.dispose()
    engine = create_engine(base_url.set(database=TEST_DB_NAME))
    with engine.begin() as conn:
        conn.execute(text("create extension if not exists vector"))
    load_models()
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with Session(engine) as seed_session:
        seed_all(seed_session)  # rating tables and demo accounts, committed once
    yield engine
    engine.dispose()


# One session per test inside a transaction that is rolled back afterwards.
@pytest.fixture
def session(test_engine):
    """Yield a session whose changes disappear after the test."""
    connection = test_engine.connect()
    transaction = connection.begin()
    db_session = Session(bind=connection, join_transaction_mode="create_savepoint")
    yield db_session
    db_session.close()
    transaction.rollback()
    connection.close()


# TestClient whose requests use the rolled-back session.
@pytest.fixture
def client(session):
    """Return an API client wired to the test session."""
    app.dependency_overrides[get_session] = lambda: session
    yield TestClient(app)
    app.dependency_overrides.clear()


# Build an Authorization header for one of the demo accounts.
@pytest.fixture
def login_as():
    """Return a function email -> headers."""

    def make_headers(email: str) -> dict[str, str]:
        user_id, role = DEMO_ROLES[email]
        from uuid import UUID

        return {"Authorization": f"Bearer {create_access_token(UUID(user_id), role, email)}"}

    return make_headers
