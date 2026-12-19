from uuid import uuid4

import pytest
from pydantic import ValidationError

from otp_hackathon.schemas import (
    AmbiguityAxis,
    AmbiguityScores,
    CalibratedTaskNode,
    ClarificationCandidate,
    EffortSummary,
    EstimationResult,
    HistogramBins,
    MakespanSummary,
    PertEstimate,
    ProjectInput,
    RagAnalogue,
    RawTaskNode,
    ScheduledTask,
    TeamConstraints,
    TriageReport,
    VoiQuestion,
    WBSModel,
)


def test_project_input_normalizes_roles():
    inp = ProjectInput(
        title="  Login Feature  ",
        specification="  A simple web login feature with backend API and tests.  ",
        team=TeamConstraints(roles={" Backend ": 2, "Frontend": 1}),
    )
    assert inp.title == "Login Feature"
    assert inp.team.roles == {"backend": 2, "frontend": 1}


@pytest.mark.parametrize(
    "bad_roles",
    [
        {"Backend": 1, "backend": 2},
        {"backend": 0},
        {"backend": True},
        {"   ": 1},
    ],
)
def test_team_constraints_rejects_invalid_roles(bad_roles):
    with pytest.raises(ValidationError):
        TeamConstraints(roles=bad_roles)


def test_correlation_rho_rejects_one():
    with pytest.raises(ValidationError):
        TeamConstraints(roles={"backend": 1}, correlation_rho=1.0)


def test_wbs_rejects_self_and_missing_dependencies():
    with pytest.raises(ValidationError):
        RawTaskNode(
            id="TASK-01",
            title="Self dep",
            description="Task depending on itself should fail.",
            role="backend",
            dependencies=["TASK-01"],
        )

    with pytest.raises(ValidationError):
        WBSModel(
            tasks=[
                RawTaskNode(
                    id="TASK-01",
                    title="Missing dep",
                    description="Task referencing unknown dependency.",
                    role="backend",
                    dependencies=["TASK-99"],
                )
            ]
        )


def test_pert_rejects_invalid_order():
    with pytest.raises(ValidationError):
        PertEstimate(optimistic=10.0, most_likely=8.0, pessimistic=12.0)


def test_estimation_result_json_roundtrip():
    triage = TriageReport(
        ambiguity=AmbiguityScores(
            auth=0.8, nfr=0.5, integration=0.6, data=0.4, audit=0.8
        ),
        complexity_tier=1,
        detected_gaps=["MFA unspecified"],
        clarification_candidates=[
            ClarificationCandidate(
                axis=AmbiguityAxis.AUTH,
                question="Is MFA or OAuth2 SSO required?",
            )
        ],
    )
    task = CalibratedTaskNode(
        id="TASK-01",
        title="Auth Backend API",
        description="Login endpoint with Argon2 hashing and JWT token issuance.",
        role="Backend",
        dependencies=[],
        ambiguity_axes=[AmbiguityAxis.AUTH],
        pert_hours=PertEstimate(optimistic=9.5, most_likely=11.5, pessimistic=16.5),
        rag_analogues=[
            RagAnalogue(source_id="JOSSE-412", similarity=0.88, actual_hours=11.5)
        ],
        confidence_score=0.79,
    )
    result = EstimationResult(
        run_id=uuid4(),
        project_id=uuid4(),
        seed_used=42,
        dag_valid=True,
        triage=triage,
        tasks=[task],
        schedule=[
            ScheduledTask(
                task_id="TASK-01",
                role="Backend",
                start_h=0.0,
                end_h=12.0,
                slack_h=0.0,
                is_critical=True,
                criticality_index=1.0,
            )
        ],
        effort_summary=EffortSummary(
            mean_hours=12.0,
            p10_hours=10.0,
            p50_hours=11.8,
            p90_hours=14.5,
            abs_min_hours=9.5,
            abs_max_hours=16.5,
            histogram=HistogramBins(bin_edges=[9.0, 12.0, 17.0], counts=[5000, 5000]),
        ),
        makespan_summary=MakespanSummary(
            mean_hours=12.0,
            p10_hours=10.0,
            p50_hours=11.8,
            p90_hours=14.5,
            working_days_p50=2.0,
            working_days_p90=2.5,
        ),
        voi_questions=[
            VoiQuestion(
                priority_rank=1,
                axis=AmbiguityAxis.AUTH,
                question="Is MFA or OAuth2 SSO required?",
                related_task_ids=["TASK-01"],
                spearman_correlation=0.72,
                delta_hours_saved=4.2,
            )
        ],
        model_version="cqr-v0.1",
    )

    payload = result.model_dump_json()
    reloaded = EstimationResult.model_validate_json(payload)
    assert reloaded.triage.ambiguity.overall == pytest.approx(0.62)
    assert reloaded.tasks[0].pert_hours.expected_hours == pytest.approx(12.0)
    assert reloaded.schedule[0].role == "backend"
