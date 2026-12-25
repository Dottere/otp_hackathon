# HistoricalIssue, Checklist (schema="rag")

from __future__ import annotations

from typing import Any

from pgvector.sqlalchemy import Vector
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Computed,
    Float,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column

from ..base import Base, CreatedAt, UUIDv7PK


class HistoricalIssue(Base):
    __tablename__ = "historical_issues"
    __table_args__ = (
        UniqueConstraint("source_dataset", "source_id"),
        CheckConstraint(
            "source_dataset IN ('josse', 'tawos', 'user_feedback')",
            name="source_dataset_valid",
        ),
        CheckConstraint(
            "split IN ('train', 'cal', 'test')",
            name="split_valid",
        ),
        CheckConstraint("actual_hours > 0", name="actual_hours_positive"),
        Index("ix_historical_issues_split_dataset", "split", "source_dataset"),
        Index(
            "ix_historical_issues_search_tsv",
            "search_tsv",
            postgresql_using="gin",
        ),
        Index(
            "ix_historical_issues_embedding_hnsw",
            "embedding",
            postgresql_using="hnsw",
            postgresql_ops={"embedding": "vector_cosine_ops"},
        ),
        {"schema": "rag"},
    )

    id: Mapped[UUIDv7PK]
    source_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_dataset: Mapped[str] = mapped_column(String(32), nullable=False)
    project_key: Mapped[str | None] = mapped_column(String(64), nullable=True)
    issue_type: Mapped[str | None] = mapped_column(String(64), nullable=True)
    role: Mapped[str | None] = mapped_column(String(50), nullable=True)

    title: Mapped[str] = mapped_column(String(500), nullable=False)
    description: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        default="",
        server_default=text("''"),
    )
    actual_hours: Mapped[float] = mapped_column(Float, nullable=False)
    story_points: Mapped[float | None] = mapped_column(Float, nullable=True)

    split: Mapped[str] = mapped_column(String(16), nullable=False)
    is_outlier: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    embedding: Mapped[list[float] | None] = mapped_column(
        Vector(1024),
        nullable=True,
    )
    search_tsv: Mapped[Any] = mapped_column(
        TSVECTOR,
        Computed(
            "to_tsvector('english', coalesce(title, '') || ' ' || coalesce(description, ''))",
            persisted=True,
        ),
        nullable=False,
    )

    extra_metadata: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[CreatedAt]


class Checklist(Base):
    __tablename__ = "checklists"
    __table_args__ = (
        UniqueConstraint("name", "version"),
        {"schema": "rag"},
    )

    id: Mapped[UUIDv7PK]
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    version: Mapped[str] = mapped_column(String(32), nullable=False)
    domain: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="general",
        server_default=text("'general'"),
    )
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    items: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    created_at: Mapped[CreatedAt]
