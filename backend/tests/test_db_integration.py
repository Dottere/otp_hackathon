import uuid
from collections.abc import Generator
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, func, select, text, update
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from otp_hackathon.__main__ import app
from otp_hackathon.db.models import (
    Checklist,
    EstimationRun,
    HistoricalIssue,
    ModelRun,
    Project,
    Task,
)
from otp_hackathon.db.session import create_db_engine


@pytest.fixture(scope="session")
def db_engine() -> Generator[Engine]:
    engine = create_db_engine(connect_args={"connect_timeout": 2})
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except OperationalError:
        engine.dispose()
        pytest.skip("PostgreSQL unavailable")

    yield engine
    engine.dispose()


@pytest.fixture
def db_session(db_engine: Engine) -> Generator[Session]:
    connection = db_engine.connect()
    transaction = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")
    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


def _make_unit_vector(hot_index: int, dim: int = 1024) -> list[float]:
    vec = [0.0] * dim
    vec[hot_index] = 1.0
    return vec


def _create_base_run(db_session: Session) -> tuple[Project, ModelRun, EstimationRun]:
    project = Project(
        title="EstiGraph Test Project",
        specification="Build an OAuth2-protected REST API with PostgreSQL.",
        team_constraints={"backend": 2, "frontend": 1},
    )
    model_run = ModelRun(
        model_version=f"v-test-{uuid.uuid4().hex[:8]}",
        model_type="lightgbm_conformal",
        conformal_alpha=0.2,
        train_count=100,
        cal_count=20,
        test_count=20,
        is_active=False,
    )
    db_session.add_all([project, model_run])
    db_session.flush()

    run = EstimationRun(
        project_id=project.id,
        model_run_id=model_run.id,
        model_version=model_run.model_version,
        status="completed",
        specification_snapshot=project.specification,
        team_constraints_snapshot=project.team_constraints,
        seed_used=42,
        n_simulations=1000,
    )
    db_session.add(run)
    db_session.flush()
    return project, model_run, run


def test_pg18_extensions_schemas_and_indexes(db_session: Session) -> None:
    ext = db_session.execute(
        text("SELECT extname FROM pg_extension WHERE extname = 'vector'")
    ).scalar_one_or_none()
    assert ext == "vector"

    schemas = set(
        db_session.execute(
            text(
                "SELECT schema_name FROM information_schema.schemata "
                "WHERE schema_name IN ('app', 'rag')"
            )
        ).scalars()
    )
    assert schemas == {"app", "rag"}

    generated_uuid = db_session.execute(text("SELECT uuidv7()")).scalar_one()
    assert isinstance(generated_uuid, uuid.UUID)
    assert generated_uuid.version == 7

    indexes = set(
        db_session.execute(
            text("SELECT indexname FROM pg_indexes WHERE schemaname IN ('app', 'rag')")
        ).scalars()
    )
    expected_indexes = {
        "ix_historical_issues_embedding_hnsw",
        "ix_historical_issues_search_tsv",
        "ix_model_runs_single_active",
        "ix_tasks_unsynced_feedback",
    }
    assert expected_indexes.issubset(indexes)


def test_health_db_endpoint_live(db_engine: Engine) -> None:
    # db_engine fixture gondoskodik a skip-ről, ha a Postgres nem elérhető
    _ = db_engine
    client = TestClient(app)
    resp = client.get("/api/health/db")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok", "database": "ok"}


def test_project_run_task_full_crud_and_cascade(db_session: Session) -> None:
    project, model_run, parent_run = _create_base_run(db_session)

    assert isinstance(project.id, uuid.UUID)
    assert isinstance(model_run.id, uuid.UUID)
    assert isinstance(parent_run.id, uuid.UUID)

    # Scope-Shock / VoI újrafuttatás (parent_run_id hivatkozás)
    # Ha az EstimationResult séma már elérhető, itt cserélhető:
    # snapshot_payload = sample_result.model_dump(mode="json")
    snapshot_payload = {
        "run_id": str(parent_run.id),
        "model_version": model_run.model_version,
        "effort_p50_hours": 24.0,
        "effort_p90_hours": 36.0,
    }
    child_run = EstimationRun(
        project_id=project.id,
        parent_run_id=parent_run.id,
        model_run_id=model_run.id,
        model_version=model_run.model_version,
        status="completed",
        specification_snapshot=project.specification + "\nClarification: SSO required.",
        team_constraints_snapshot=project.team_constraints,
        clarifications_applied=[{"q": "SSO?", "a": "Yes, OIDC"}],
        seed_used=123456789,
        n_simulations=10000,
        result_snapshot=snapshot_payload,
    )
    db_session.add(child_run)
    db_session.flush()

    task = Task(
        run_id=child_run.id,
        task_key="TASK-01",
        title="Implement OIDC login flow",
        description="Add OAuth2/OIDC callback and JWT session handling.",
        role="backend",
        optimistic_hours=4.0,
        most_likely_hours=8.0,
        pessimistic_hours=14.0,
        confidence_score=0.82,
        start_h=0.0,
        end_h=8.0,
        slack_h=0.0,
        is_critical=True,
        criticality_index=0.95,
    )
    db_session.add(task)
    db_session.flush()

    assert isinstance(task.id, uuid.UUID)
    db_session.refresh(child_run)
    assert child_run.parent_run_id == parent_run.id
    assert child_run.result_snapshot == snapshot_payload

    # Zárt feedback loop első fele: actual_hours + actual_logged_at rögzítése
    now = datetime.now(UTC)
    task.actual_hours = 9.5
    task.actual_logged_at = now
    db_session.flush()
    db_session.refresh(task)
    assert task.actual_hours == 9.5
    assert task.actual_logged_at is not None
    assert task.feedback_synced_at is None

    # Project törlése -> CASCADE törli az EstimationRun és Task sorokat is
    project_id = project.id
    child_run_id = child_run.id
    task_id = task.id

    db_session.delete(project)
    db_session.flush()

    assert db_session.get(Project, project_id) is None
    assert db_session.get(EstimationRun, child_run_id) is None
    assert db_session.get(Task, task_id) is None


def test_app_constraints_enforced(db_session: Session) -> None:
    project, model_run, run = _create_base_run(db_session)
    db_session.commit()  # belső savepoint commit, hogy rollback ne törölje az alap rekordokat

    db_session.execute(
        update(ModelRun).where(ModelRun.is_active.is_(True)).values(is_active=False)
    )

    # 1. ModelRun: max 1 aktív modell (ix_model_runs_single_active)
    active_1 = ModelRun(
        model_version=f"v-active-1-{uuid.uuid4().hex[:6]}",
        model_type="lgbm",
        is_active=True,
    )
    db_session.add(active_1)
    db_session.flush()

    active_2 = ModelRun(
        model_version=f"v-active-2-{uuid.uuid4().hex[:6]}",
        model_type="lgbm",
        is_active=True,
    )
    db_session.add(active_2)
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # 2. ModelRun: conformal_alpha tartományon kívül
    db_session.add(
        ModelRun(
            model_version=f"v-bad-alpha-{uuid.uuid4().hex[:6]}",
            model_type="lgbm",
            conformal_alpha=1.5,
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # 3. EstimationRun: rossz status / seed_used / n_simulations
    for bad_kwargs in (
        {"status": "unknown", "seed_used": 1, "n_simulations": 1000},
        {"status": "completed", "seed_used": -1, "n_simulations": 1000},
        {"status": "completed", "seed_used": 1, "n_simulations": 10},
    ):
        db_session.add(
            EstimationRun(
                project_id=project.id,
                model_run_id=model_run.id,
                model_version=model_run.model_version,
                specification_snapshot="spec",
                **bad_kwargs,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.flush()
        db_session.rollback()

    # 4. Task: PERT sorrend, féloldalas ütemezés, end_h < start_h, actual_hours=0
    base_task_kwargs = {
        "run_id": run.id,
        "title": "Constraint test task",
        "description": "desc",
        "role": "backend",
        "optimistic_hours": 2.0,
        "most_likely_hours": 4.0,
        "pessimistic_hours": 8.0,
        "confidence_score": 0.7,
    }
    bad_task_cases = [
        {
            "task_key": "T-BAD-1",
            "optimistic_hours": 10.0,
            "most_likely_hours": 5.0,
            "pessimistic_hours": 12.0,
        },
        {"task_key": "T-BAD-2", "start_h": 0.0, "end_h": None},
        {"task_key": "T-BAD-3", "start_h": 10.0, "end_h": 5.0},
        {"task_key": "T-BAD-4", "actual_hours": 0.0},
    ]
    for overrides in bad_task_cases:
        db_session.add(Task(**(base_task_kwargs | overrides)))
        with pytest.raises(IntegrityError):
            db_session.flush()
        db_session.rollback()

    # 5. Task: duplikált (run_id, task_key)
    db_session.add(Task(**(base_task_kwargs | {"task_key": "T-DUP"})))
    db_session.flush()
    db_session.add(Task(**(base_task_kwargs | {"task_key": "T-DUP"})))
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()


def test_historical_issue_fts_and_vector_search(db_session: Session) -> None:
    auth_issue = HistoricalIssue(
        source_id=f"auth-{uuid.uuid4().hex[:8]}",
        source_dataset="josse",
        title="OAuth2 authentication token refresh",
        description="Implement rotating refresh tokens and revoke expired sessions.",
        actual_hours=12.0,
        split="train",
        embedding=_make_unit_vector(0),
    )
    db_issue = HistoricalIssue(
        source_id=f"pg-{uuid.uuid4().hex[:8]}",
        source_dataset="tawos",
        title="PostgreSQL migration backup script",
        description="Automate nightly pg_dump backups and retention rotation.",
        actual_hours=6.0,
        split="train",
        embedding=_make_unit_vector(1),
    )
    db_session.add_all([auth_issue, db_issue])
    db_session.flush()

    # FTS ellenőrzés: 'english' stemming ("authenticate tokens" -> "authentication token")
    fts_hits = db_session.scalars(
        select(HistoricalIssue).where(
            HistoricalIssue.id.in_([auth_issue.id, db_issue.id]),
            HistoricalIssue.search_tsv.op("@@")(
                func.plainto_tsquery("english", "authenticate tokens")
            ),
        )
    ).all()
    assert [hit.id for hit in fts_hits] == [auth_issue.id]

    # Vektoros cosine távolság rendezés
    query_vec = _make_unit_vector(0)
    nearest = db_session.scalars(
        select(HistoricalIssue)
        .where(HistoricalIssue.id.in_([auth_issue.id, db_issue.id]))
        .order_by(HistoricalIssue.embedding.cosine_distance(query_vec))
    ).all()
    assert [row.id for row in nearest] == [auth_issue.id, db_issue.id]


def test_rag_constraints_and_checklist_crud(db_session: Session) -> None:
    # HistoricalIssue constraint-ek
    bad_issues = [
        {"source_dataset": "josse", "split": "invalid", "actual_hours": 5.0},
        {"source_dataset": "unknown", "split": "train", "actual_hours": 5.0},
        {"source_dataset": "josse", "split": "train", "actual_hours": 0.0},
    ]
    for i, overrides in enumerate(bad_issues):
        db_session.add(
            HistoricalIssue(
                source_id=f"bad-{i}-{uuid.uuid4().hex[:6]}",
                title="Bad issue",
                **overrides,
            )
        )
        with pytest.raises(IntegrityError):
            db_session.flush()
        db_session.rollback()

    # Duplikált (source_dataset, source_id)
    dup_source_id = f"dup-{uuid.uuid4().hex[:8]}"
    db_session.add(
        HistoricalIssue(
            source_id=dup_source_id,
            source_dataset="josse",
            title="First",
            actual_hours=4.0,
            split="train",
        )
    )
    db_session.flush()
    db_session.add(
        HistoricalIssue(
            source_id=dup_source_id,
            source_dataset="josse",
            title="Second",
            actual_hours=5.0,
            split="cal",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()

    # Checklist CRUD + duplikált (name, version)
    checklist_name = f"security-checklist-{uuid.uuid4().hex[:6]}"
    checklist = Checklist(
        name=checklist_name,
        version="1.0.0",
        domain="security",
        description="Core security review items",
        items=[{"id": "SEC-1", "text": "Check auth boundaries"}],
    )
    db_session.add(checklist)
    db_session.flush()

    loaded = db_session.get(Checklist, checklist.id)
    assert loaded is not None
    assert loaded.name == checklist_name
    assert loaded.items == [{"id": "SEC-1", "text": "Check auth boundaries"}]

    db_session.add(
        Checklist(
            name=checklist_name,
            version="1.0.0",
            domain="security",
        )
    )
    with pytest.raises(IntegrityError):
        db_session.flush()
    db_session.rollback()
