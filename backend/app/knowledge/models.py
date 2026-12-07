"""Tables owned by the knowledge module (MAIN_PLAN 10.8); no other module touches them."""

import uuid
from datetime import date

from pgvector.sqlalchemy import Vector
from sqlalchemy import Boolean, Date, ForeignKey, Index, Integer, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.db import Base

EMBEDDING_DIMENSIONS = 384  # BAAI/bge-small-en-v1.5


class KnowledgeDocument(Base):
    """One approved document version with its lifecycle state."""

    __tablename__ = "knowledge_documents"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(Text)
    doc_type: Mapped[str] = mapped_column(Text)
    plan: Mapped[str] = mapped_column(Text)  # plan name or ALL
    version: Mapped[str] = mapped_column(Text)
    effective_date: Mapped[date] = mapped_column(Date)
    superseded_on: Mapped[date | None] = mapped_column(Date, nullable=True)
    audience: Mapped[str] = mapped_column(Text)  # CUSTOMER or STAFF
    state: Mapped[str] = mapped_column(Text, default="INDEXED")  # INDEXED, WITHDRAWN
    sha256: Mapped[str] = mapped_column(Text, unique=True)


class KnowledgeChunk(Base):
    """One section of a document with its embedding; flagged chunks are never searched."""

    __tablename__ = "knowledge_chunks"
    __table_args__ = (
        Index(
            "knowledge_chunks_embedding_idx",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    document_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("knowledge_documents.id"))
    section: Mapped[str] = mapped_column(Text)
    ordinal: Mapped[int] = mapped_column(Integer)
    text: Mapped[str] = mapped_column(Text)
    flagged: Mapped[bool] = mapped_column(Boolean, default=False)
    embedding = mapped_column(Vector(EMBEDDING_DIMENSIONS))
