from datetime import UTC, datetime
from typing import Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from .layer1 import AmbiguityAxis, TriageReport
from .layer2 import CalibratedTaskNode


class ScheduledTask(BaseModel):
    """Deterministic CPM + RCPSP schedule entry for a single task (for Gantt rendering)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    task_id: str = Field(min_length=1, max_length=32)
    role: str = Field(min_length=1, max_length=50)
    start_h: float = Field(ge=0.0, description="RCPSP scheduled start hour")
    end_h: float = Field(ge=0.0, description="RCPSP scheduled finish hour")
    slack_h: float = Field(
        default=0.0,
        ge=0.0,
        description="CPM total float / slack in hours (0.0 on the critical path)",
    )
    is_critical: bool = Field(
        description="True if task lies on the deterministic Most-Likely critical path",
    )
    criticality_index: float = Field(
        ge=0.0,
        le=1.0,
        description="Fraction of Monte Carlo runs where this task was on the critical path",
    )

    @model_validator(mode="after")
    def validate_time_bounds(self) -> Self:
        if self.end_h < self.start_h:
            raise ValueError(
                f"Task '{self.task_id}' has end_h ({self.end_h}) < start_h ({self.start_h})."
            )
        return self

    @field_validator("role")
    @classmethod
    def normalize_role(cls, v: str) -> str:
        key = v.strip().lower()
        if not key:
            raise ValueError("ScheduledTask role cannot be empty.")
        return key


class HistogramBins(BaseModel):
    """Compact pre-binned histogram so the Frontend renders 10k MC charts without transferring 10k floats."""

    model_config = ConfigDict(extra="forbid")

    bin_edges: list[float] = Field(min_length=2)
    counts: list[int] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_bins(self) -> Self:
        if len(self.bin_edges) != len(self.counts) + 1:
            raise ValueError(
                f"Expected len(bin_edges) == len(counts) + 1, got "
                f"{len(self.bin_edges)} vs {len(self.counts)}."
            )
        if any(c < 0 for c in self.counts):
            raise ValueError("Histogram counts must be non-negative.")
        if any(
            self.bin_edges[i] >= self.bin_edges[i + 1]
            for i in range(len(self.bin_edges) - 1)
        ):
            raise ValueError("Histogram bin_edges must be strictly increasing.")
        return self


class EffortSummary(BaseModel):
    """Total person-hours distribution across Monte Carlo runs (for budget / cost)."""

    model_config = ConfigDict(extra="forbid")

    mean_hours: float = Field(gt=0.0)
    p10_hours: float = Field(gt=0.0)
    p50_hours: float = Field(gt=0.0, description="Median total person-hours")
    p90_hours: float = Field(gt=0.0)
    abs_min_hours: float = Field(
        gt=0.0, description="Lower bound of simulated/calibrated total effort"
    )
    abs_max_hours: float = Field(
        gt=0.0, description="Upper bound of simulated/calibrated total effort"
    )
    histogram: HistogramBins | None = Field(default=None)

    @model_validator(mode="after")
    def validate_monotonic_quantiles(self) -> Self:
        if not (
            self.abs_min_hours
            <= self.p10_hours
            <= self.p50_hours
            <= self.p90_hours
            <= self.abs_max_hours
        ):
            raise ValueError(
                "EffortSummary quantiles must satisfy abs_min <= p10 <= p50 <= p90 <= abs_max."
            )
        return self


class MakespanSummary(BaseModel):
    """Calendar duration distribution after parallelization & team constraints (for deadlines)."""

    model_config = ConfigDict(extra="forbid")

    mean_hours: float = Field(gt=0.0)
    p10_hours: float = Field(gt=0.0)
    p50_hours: float = Field(gt=0.0)
    p90_hours: float = Field(gt=0.0)
    working_days_p50: float = Field(
        gt=0.0, description="Median calendar working days (using hours_per_day)"
    )
    working_days_p90: float = Field(
        gt=0.0, description="Conservative P90 calendar working days"
    )
    histogram: HistogramBins | None = Field(default=None)

    @model_validator(mode="after")
    def validate_monotonic_makespan(self) -> Self:
        if not (self.p10_hours <= self.p50_hours <= self.p90_hours):
            raise ValueError("MakespanSummary must satisfy p10 <= p50 <= p90.")
        if self.working_days_p90 < self.working_days_p50:
            raise ValueError("working_days_p90 cannot be less than working_days_p50.")
        return self


class VoiQuestion(BaseModel):
    """Sensitivity-ranked clarifying question showing how much uncertainty its answer removes."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    priority_rank: int = Field(ge=1)
    axis: AmbiguityAxis
    question: str = Field(min_length=5, max_length=300)
    related_task_ids: list[str] = Field(
        default_factory=list,
        description="Tasks whose uncertainty is driven by this ambiguity axis",
    )
    spearman_correlation: float | None = Field(
        default=None,
        ge=-1.0,
        le=1.0,
        description="Spearman rank correlation with final makespan / effort",
    )
    delta_hours_saved: float = Field(
        ge=0.0,
        description="Estimated reduction in P90-P10 (or P90-P50) spread if clarified",
    )


class EstimationResult(BaseModel):
    """Final API response & persisted snapshot of an EstiGraph AI estimation run."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    run_id: UUID
    project_id: UUID
    seed_used: int = Field(
        ge=0, description="Exact deterministic seed used for reproducibility"
    )
    n_simulations: int = Field(default=10_000, ge=100)
    dag_valid: bool = Field(
        description="True once NetworkX verified an acyclic dependency graph"
    )
    cycles_broken: list[tuple[str, str]] = Field(
        default_factory=list,
        description="Edges automatically removed if the raw LLM graph contained a cycle",
    )
    triage: TriageReport
    tasks: list[CalibratedTaskNode] = Field(min_length=1)
    schedule: list[ScheduledTask] = Field(min_length=1)
    effort_summary: EffortSummary
    makespan_summary: MakespanSummary
    voi_questions: list[VoiQuestion] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    checklist_applied: str | None = Field(
        default=None,
        description="Name/version of the banking/SDLC checklist used for hardening",
    )
    critic_summary: str | None = Field(
        default=None,
        max_length=1000,
        description="Summary of missing NFR/QA/security gaps caught by the Pre-Mortem Critic",
    )
    model_version: str = Field(min_length=1, max_length=64)
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))

    @model_validator(mode="after")
    def validate_schedule_matches_tasks(self) -> Self:
        task_ids = {t.id for t in self.tasks}
        sched_ids = [s.task_id for s in self.schedule]
        if len(sched_ids) != len(set(sched_ids)):
            raise ValueError("Duplicate task_id entries found in schedule.")
        if set(sched_ids) != task_ids:
            missing = task_ids - set(sched_ids)
            extra = set(sched_ids) - task_ids
            raise ValueError(
                f"Schedule mismatch with tasks (missing={missing}, extra={extra})."
            )
        return self
