# Project, ModelRun, EstimationRun, Task (schema="app")

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..base import Base, CreatedAt, UpdatedAt, UUIDv7PK


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = ({"schema": "app"},)

    id: Mapped[UUIDv7PK]
    title: Mapped[str] = mapped_column(String(100), nullable=False)
    specification: Mapped[str] = mapped_column(Text, nullable=False)
    team_constraints: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[CreatedAt]
    updated_at: Mapped[UpdatedAt]

    runs: Mapped[list[EstimationRun]] = relationship(
        back_populates="project",
        cascade="all, delete-orphan",
    )


class ModelRun(Base):
    __tablename__ = "model_runs"
    __table_args__ = (
        CheckConstraint(
            "conformal_alpha > 0 AND conformal_alpha < 1",
            name="conformal_alpha_range",
        ),
        CheckConstraint(
            "train_count >= 0 AND cal_count >= 0 AND test_count >= 0",
            name="split_counts_non_negative",
        ),
        Index(
            "ix_model_runs_single_active",
            "is_active",
            unique=True,
            postgresql_where=text("is_active IS TRUE"),
        ),
        {"schema": "app"},
    )

    id: Mapped[UUIDv7PK]
    model_version: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    model_type: Mapped[str] = mapped_column(String(64), nullable=False)
    embedding_model: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        default="BAAI/bge-m3",
        server_default=text("'BAAI/bge-m3'"),
    )
    conformal_alpha: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.2,
        server_default=text("0.2"),
    )
    train_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    cal_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    test_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )

    # Hivatalos kiértékelési metrikák
    sa: Mapped[float | None] = mapped_column(Float, nullable=True)
    mae: Mapped[float | None] = mapped_column(Float, nullable=True)
    mdae: Mapped[float | None] = mapped_column(Float, nullable=True)
    pred25: Mapped[float | None] = mapped_column(Float, nullable=True)
    picp: Mapped[float | None] = mapped_column(Float, nullable=True)
    pinaw: Mapped[float | None] = mapped_column(Float, nullable=True)
    winkler: Mapped[float | None] = mapped_column(Float, nullable=True)
    metrics_extra: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    artifact_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    created_at: Mapped[CreatedAt]


class EstimationRun(Base):
    __tablename__ = "estimation_runs"
    __table_args__ = (
        CheckConstraint(
            "status IN ('pending', 'running', 'completed', 'failed')",
            name="status_valid",
        ),
        CheckConstraint("seed_used >= 0", name="seed_non_negative"),
        CheckConstraint("n_simulations >= 100", name="n_simulations_min"),
        Index("ix_estimation_runs_project_created", "project_id", "created_at"),
        Index("ix_estimation_runs_parent_run_id", "parent_run_id"),
        {"schema": "app"},
    )

    id: Mapped[UUIDv7PK]
    project_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app.projects.id", ondelete="CASCADE"),
        nullable=False,
    )
    parent_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app.estimation_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    model_run_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app.model_runs.id", ondelete="SET NULL"),
        nullable=True,
    )
    model_version: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        default="completed",
        server_default=text("'completed'"),
    )

    specification_snapshot: Mapped[str] = mapped_column(Text, nullable=False)
    team_constraints_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    clarifications_applied: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    seed_used: Mapped[int] = mapped_column(BigInteger, nullable=False)
    n_simulations: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10000,
        server_default=text("10000"),
    )
    dag_valid: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )
    cycles_broken: Mapped[list[Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    checklist_applied: Mapped[str | None] = mapped_column(String(128), nullable=True)
    critic_summary: Mapped[str | None] = mapped_column(Text, nullable=True)

    # JSONB snapshotok
    triage: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    effort_summary: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    makespan_summary: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB, nullable=True
    )
    result_snapshot: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    voi_questions: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    warnings: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )

    # Kiemelt skalárok gyors lekérdezéshez / összehasonlításhoz
    effort_p50_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    effort_p90_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    makespan_p50_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    makespan_p90_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    ambiguity_overall: Mapped[float | None] = mapped_column(Float, nullable=True)

    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[CreatedAt]

    project: Mapped[Project] = relationship(back_populates="runs")
    parent_run: Mapped[EstimationRun | None] = relationship(
        remote_side="EstimationRun.id",
    )
    model_run: Mapped[ModelRun | None] = relationship()
    tasks: Mapped[list[Task]] = relationship(
        back_populates="run",
        cascade="all, delete-orphan",
    )


class Task(Base):
    __tablename__ = "tasks"
    __table_args__ = (
        UniqueConstraint("run_id", "task_key"),
        CheckConstraint(
            "optimistic_hours > 0 "
            "AND optimistic_hours <= most_likely_hours "
            "AND most_likely_hours <= pessimistic_hours",
            name="pert_hours_ordered",
        ),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="confidence_score_range",
        ),
        CheckConstraint("start_h >= 0", name="start_h_non_negative"),
        CheckConstraint("slack_h >= 0", name="slack_h_non_negative"),
        CheckConstraint("end_h >= start_h", name="end_h_after_start_h"),
        CheckConstraint(
            "(start_h IS NULL) = (end_h IS NULL)",
            name="schedule_bounds_paired",
        ),
        CheckConstraint(
            "criticality_index >= 0 AND criticality_index <= 1",
            name="criticality_index_range",
        ),
        CheckConstraint("actual_hours > 0", name="actual_hours_positive"),
        Index("ix_tasks_role", "role"),
        Index(
            "ix_tasks_unsynced_feedback",
            "actual_hours",
            postgresql_where=text(
                "actual_hours IS NOT NULL AND feedback_synced_at IS NULL"
            ),
        ),
        {"schema": "app"},
    )

    id: Mapped[UUIDv7PK]
    run_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("app.estimation_runs.id", ondelete="CASCADE"),
        nullable=False,
    )
    task_key: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False)

    dependencies: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    ambiguity_axes: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    rag_analogues: Mapped[list[dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    risk_notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    added_by_critic: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    # Layer 2 — Kalibrált PERT becslés
    optimistic_hours: Mapped[float] = mapped_column(Float, nullable=False)
    most_likely_hours: Mapped[float] = mapped_column(Float, nullable=False)
    pessimistic_hours: Mapped[float] = mapped_column(Float, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    is_cold_start: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    # Layer 3 — Ütemezés és kritikus út
    start_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    end_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    slack_h: Mapped[float | None] = mapped_column(Float, nullable=True)
    is_critical: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    criticality_index: Mapped[float | None] = mapped_column(Float, nullable=True)

    # Zárt feedback loop
    actual_hours: Mapped[float | None] = mapped_column(Float, nullable=True)
    actual_logged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    feedback_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    created_at: Mapped[CreatedAt]

    run: Mapped[EstimationRun] = relationship(back_populates="tasks")
