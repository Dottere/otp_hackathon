from pydantic import BaseModel, ConfigDict, Field, StrictInt, field_validator


class TeamConstraints(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    roles: dict[str, StrictInt] = Field(
        default_factory=dict,
        description="Optional role counts (empty = automatic 1 person per role detected by WBS)",
    )
    hours_per_day: float = Field(
        default=6.0,
        gt=0.0,
        le=24.0,
        description="Daily effective working hours (meetings excluded)",
    )
    correlation_rho: float | None = Field(
        default=None,
        ge=0.0,
        lt=1.0,
        description="Optional task correlation for Monte Carlo simulation (0 = independent, <1 = strongly correlated)",
    )

    @field_validator("roles")
    @classmethod
    def validate_and_normalize_roles(cls, v: dict[str, int]) -> dict[str, int]:
        normalized: dict[str, int] = {}
        for role, count in v.items():
            key = role.strip().lower()
            if not key:
                raise ValueError("The name of a role cannot be empty.")
            if key in normalized:
                raise ValueError(f"Duplicate role name after normalization: '{key}'.")
            if isinstance(count, bool) or count <= 0:
                raise ValueError(
                    f"The '{key}' role must have at least one person assigned. Got '{count}'."
                )
            normalized[key] = count
        return normalized


class ProjectInput(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(
        min_length=1,
        max_length=100,
        description="The short title of a project or a feature",
    )
    specification: str = Field(
        min_length=10,
        max_length=20_000,
        description="Raw project specification provided by the user",
    )
    team: TeamConstraints = Field(
        default_factory=TeamConstraints,
        description="Optional team constraints (defaults to 1 person per role, 6h/day)",
    )
    seed: int | None = Field(
        default=None,
        ge=0,
        description="Optional deterministic random seed (if None, derived from input hash)",
    )
