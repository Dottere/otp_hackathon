from enum import StrEnum
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    computed_field,
    field_validator,
    model_validator,
)


class AmbiguityAxis(StrEnum):
    AUTH = "auth"
    NFR = "nfr"
    INTEGRATION = "integration"
    DATA = "data"
    AUDIT = "audit"


class AmbiguityScores(BaseModel):
    """5-axis ambiguity breakdown filled by the Triage LLM (0.0 = crystal clear, 1.0 = completely unspecified)."""

    model_config = ConfigDict(extra="forbid")

    auth: float = Field(
        ge=0.0, le=1.0, description="Authentication & authorization clarity"
    )
    nfr: float = Field(
        ge=0.0,
        le=1.0,
        description="Non-functional requirements (SLA, performance, scaling)",
    )
    integration: float = Field(
        ge=0.0, le=1.0, description="External APIs, legacy/core system integrations"
    )
    data: float = Field(
        ge=0.0, le=1.0, description="Data model, storage, migration clarity"
    )
    audit: float = Field(
        ge=0.0, le=1.0, description="Logging, GDPR/DORA/banking compliance clarity"
    )

    @computed_field
    @property
    def overall(self) -> float:
        """Deterministic average so the LLM never does arithmetic."""
        vals = (self.auth, self.nfr, self.integration, self.data, self.audit)
        return round(sum(vals) / len(vals), 4)

    @model_validator(mode="before")
    @classmethod
    def drop_computed_fields(cls, data: object) -> object:
        if isinstance(data, dict):
            return {k: v for k, v in data.items() if k != "overall"}
        return data


class ClarificationCandidate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    axis: AmbiguityAxis
    question: str = Field(
        min_length=5,
        max_length=300,
        description="Concrete clarifying question for the PO/stakeholder",
    )


class TriageReport(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    ambiguity: AmbiguityScores
    complexity_tier: Literal[1, 2, 3] = Field(
        description="1 = simple feature, 2 = medium service, 3 = complex enterprise module",
    )
    detected_gaps: list[str] = Field(
        default_factory=list,
        description="Short list of missing or underspecified areas found in the spec",
    )
    clarification_candidates: list[ClarificationCandidate] = Field(
        default_factory=list,
        description="Candidate questions later ranked by the VoI engine",
    )


class RawTaskNode(BaseModel):
    """Atomic WBS task node — strictly NO hour estimates in Layer 1 (prevents anchoring bias)."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    id: str = Field(
        min_length=1,
        max_length=32,
        pattern=r"^[A-Za-z0-9_-]+$",
        description="Unique task identifier (e.g.: 'TASK-01')",
    )
    title: str = Field(
        min_length=3,
        max_length=150,
        description="Short imperative title of the task",
    )
    description: str = Field(
        min_length=10,
        max_length=2000,
        description="Technical scope used by the Layer 2 Hybrid RAG retriever",
    )
    role: str = Field(
        min_length=1,
        max_length=50,
        description="Primary owner role (normalized lowercase, e.g.: 'backend', 'frontend', 'qa')",
    )
    dependencies: list[str] = Field(
        default_factory=list,
        description="IDs of prerequisite tasks that must finish before this task starts",
    )
    ambiguity_axes: list[AmbiguityAxis] = Field(
        default_factory=list,
        description="Which ambiguity axes affect this task (links tasks to VoI questions)",
    )
    risk_notes: str | None = Field(
        default=None,
        max_length=500,
        description="Known technical/compliance risks or assumptions",
    )
    added_by_critic: bool = Field(
        default=False,
        description="True if inserted during the Pre-Mortem Critic hardening pass",
    )

    @field_validator("role")
    @classmethod
    def normalize_role(cls, v: str) -> str:
        key = v.strip().lower()
        if not key:
            raise ValueError("Task role cannot be empty.")
        return key

    @field_validator("dependencies")
    @classmethod
    def deduplicate_dependencies(cls, v: list[str]) -> list[str]:
        return list(dict.fromkeys(dep.strip() for dep in v if dep.strip()))

    @field_validator("ambiguity_axes")
    @classmethod
    def deduplicate_axes(cls, v: list[AmbiguityAxis]) -> list[AmbiguityAxis]:
        return list(dict.fromkeys(v))

    @model_validator(mode="after")
    def forbid_self_dependency(self) -> "RawTaskNode":
        if self.id in self.dependencies:
            raise ValueError(f"Task '{self.id}' cannot depend on itself.")
        return self


class WBSModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tasks: list[RawTaskNode] = Field(
        min_length=1,
        description="Unestimated WBS task nodes with role assignments and dependencies",
    )

    @model_validator(mode="after")
    def validate_task_graph_integrity(self) -> "WBSModel":
        ids = [t.id for t in self.tasks]
        if len(ids) != len(set(ids)):
            raise ValueError("Duplicate task IDs detected in WBSModel.")
        id_set = set(ids)
        for task in self.tasks:
            missing = [dep for dep in task.dependencies if dep not in id_set]
            if missing:
                raise ValueError(
                    f"Task '{task.id}' references non-existent dependencies: {missing}"
                )
        return self


class EnrichedWBSModel(WBSModel):
    """Hardened WBS output produced by the Pre-Mortem Critic."""

    checklist_applied: str | None = Field(
        default=None,
        description="Name/version of the banking/SDLC checklist used for hardening",
    )
    critic_summary: str | None = Field(
        default=None,
        max_length=1000,
        description="Summary of missing NFR/QA/security gaps caught by the critic",
    )


class Layer1Payload(BaseModel):
    """Validated JSONPayload passed from Layer 1 (AI WBS + Critic) to Layer 2 (RAG + Calibration)."""

    model_config = ConfigDict(extra="forbid")

    triage: TriageReport
    wbs: EnrichedWBSModel
