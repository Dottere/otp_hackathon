from typing import Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    model_validator,
)

from .layer1 import RawTaskNode, TriageReport


class RagAnalogue(BaseModel):
    """Single historical Jira issue retrieved via Hybrid RAG for auditability & grounding."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    source_id: str = Field(
        min_length=1,
        max_length=64,
        description="Unique historical issue key (e.g.: 'JOSSE-412', 'TAWOS-109', 'FEEDBACK-12')",
    )
    source_dataset: str = Field(
        default="josse",
        min_length=1,
        max_length=32,
        description="Origin dataset or feedback source (e.g.: 'josse', 'tawos', 'user_feedback')",
    )
    title: str | None = Field(
        default=None,
        max_length=200,
        description="Optional short title shown in the UI tooltip for explainability",
    )
    similarity: float = Field(
        ge=0.0,
        le=1.0,
        description="Normalized hybrid/reranker similarity score",
    )
    actual_hours: float = Field(
        gt=0.0,
        description="Real logged person-hours (timespent) of the historical issue",
    )


class PertEstimate(BaseModel):
    """Calibrated three-point Beta-PERT effort estimate in person-hours (from log1p ML + MAPIE CQR)."""

    model_config = ConfigDict(extra="forbid")

    optimistic: float = Field(gt=0.0, description="Optimistic lower bound (O) in hours")
    most_likely: float = Field(gt=0.0, description="Most likely mode (M) in hours")
    pessimistic: float = Field(
        gt=0.0, description="Pessimistic upper bound (P) in hours"
    )

    @model_validator(mode="after")
    def validate_pert_order(self) -> Self:
        if not (self.optimistic <= self.most_likely <= self.pessimistic):
            raise ValueError(
                f"Invalid PERT ordering: expected O <= M <= P, got "
                f"({self.optimistic}, {self.most_likely}, {self.pessimistic})."
            )
        return self

    @computed_field
    @property
    def expected_hours(self) -> float:
        """Classic PERT mean: (O + 4M + P) / 6."""
        return round(
            (self.optimistic + 4.0 * self.most_likely + self.pessimistic) / 6.0, 2
        )

    @computed_field
    @property
    def std_dev(self) -> float:
        """Classic PERT standard deviation approximation: (P - O) / 6."""
        return round((self.pessimistic - self.optimistic) / 6.0, 2)

    @model_validator(mode="before")
    @classmethod
    def drop_computed_fields(cls, data: object) -> object:
        if isinstance(data, dict):
            return {
                k: v for k, v in data.items() if k not in {"expected_hours", "std_dev"}
            }
        return data


class CalibratedTaskNode(RawTaskNode):
    """WBS task enriched with historical RAG analogues and statistically calibrated PERT hours."""

    pert_hours: PertEstimate
    rag_analogues: list[RagAnalogue] = Field(
        default_factory=list,
        description="Top-k historical Jira analogues (may be empty in cold-start scenarios)",
    )
    confidence_score: float = Field(
        ge=0.0,
        le=1.0,
        description="Composite confidence score combining ambiguity, RAG similarity, and variance",
    )
    is_cold_start: bool = Field(
        default=False,
        description="True when no historical analogue passed the similarity threshold",
    )


class CalibratedWBS(BaseModel):
    """Calibrated task graph passed into Layer 3 (Deterministic Math Subsystem)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    tasks: list[CalibratedTaskNode] = Field(min_length=1)
    model_version: str = Field(
        min_length=1,
        max_length=64,
        description="Identifier of the LightGBM/Ridge + MAPIE calibrator artifact used",
    )
    conformal_alpha: float = Field(
        default=0.20,
        gt=0.0,
        lt=1.0,
        description="Miscoverage level alpha (e.g.: 0.20 => 80% P10-P90 coverage target)",
    )
    checklist_applied: str | None = None
    critic_summary: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def validate_task_graph_integrity(self) -> Self:
        ids = [t.id for t in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate task IDs detected in CalibratedWBS.")
        id_set = set(ids)
        for task in self.tasks:
            missing = [dep for dep in task.dependencies if dep not in id_set]
            if missing:
                raise ValueError(
                    f"Task '{task.id}' references non-existent dependencies: {missing}"
                )
        return self


class Layer2Payload(BaseModel):
    """Full output of Layer 2 (RAG + Calibration) consumed by Layer 3 (Deterministic Math)."""

    model_config = ConfigDict(extra="forbid")

    triage: TriageReport
    calibrated_wbs: CalibratedWBS
    warnings: list[str] = Field(
        default_factory=list,
        description="Calibration warnings (e.g. cold-start tasks or high RAG variance)",
    )
