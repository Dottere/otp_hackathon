from collections.abc import Generator
from pathlib import Path
from unittest.mock import MagicMock

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi.testclient import TestClient
from pgvector.sqlalchemy import Vector
from sqlalchemy.exc import SQLAlchemyError

from otp_hackathon.__main__ import app
from otp_hackathon.core.config import get_settings
from otp_hackathon.db import models  # noqa: F401
from otp_hackathon.db.base import Base
from otp_hackathon.db.session import get_db

BACKEND_ROOT = Path(__file__).resolve().parents[1]


def test_all_expected_tables_registered() -> None:
    expected = {
        "app.projects",
        "app.model_runs",
        "app.estimation_runs",
        "app.tasks",
        "rag.historical_issues",
        "rag.checklists",
    }
    assert set(Base.metadata.tables.keys()) == expected


def test_historical_issues_vector_and_indexes() -> None:
    table = Base.metadata.tables["rag.historical_issues"]

    embedding_col = table.c["embedding"]
    assert isinstance(embedding_col.type, Vector)
    assert embedding_col.type.dim == 1024
    assert embedding_col.nullable is True

    search_tsv_col = table.c["search_tsv"]
    assert search_tsv_col.computed is not None
    assert search_tsv_col.computed.persisted is True

    indexes = {str(idx.name): idx for idx in table.indexes if idx.name is not None}

    split_dataset_idx = indexes["ix_historical_issues_split_dataset"]
    assert [col.name for col in split_dataset_idx.columns] == [
        "split",
        "source_dataset",
    ]

    gin_idx = indexes["ix_historical_issues_search_tsv"]
    assert gin_idx.dialect_options["postgresql"]["using"] == "gin"

    hnsw_idx = indexes["ix_historical_issues_embedding_hnsw"]
    assert hnsw_idx.dialect_options["postgresql"]["using"] == "hnsw"
    assert hnsw_idx.dialect_options["postgresql"]["ops"] == {
        "embedding": "vector_cosine_ops",
    }


def test_app_schema_partial_and_composite_indexes() -> None:
    model_run_indexes = {
        str(idx.name): idx
        for idx in Base.metadata.tables["app.model_runs"].indexes
        if idx.name is not None
    }
    assert "ix_model_runs_single_active" in model_run_indexes
    assert model_run_indexes["ix_model_runs_single_active"].unique is True

    task_indexes = {
        str(idx.name): idx
        for idx in Base.metadata.tables["app.tasks"].indexes
        if idx.name is not None
    }
    assert "ix_tasks_role" in task_indexes
    assert "ix_tasks_unsynced_feedback" in task_indexes
    assert "ix_tasks_run_id" not in task_indexes

    run_indexes = {
        str(idx.name): idx
        for idx in Base.metadata.tables["app.estimation_runs"].indexes
        if idx.name is not None
    }
    assert "ix_estimation_runs_project_created" in run_indexes
    assert "ix_estimation_runs_parent_run_id" in run_indexes


def test_settings_database_url_uses_psycopg_v3() -> None:
    settings = get_settings()
    url = settings.database_url

    assert url.drivername == "postgresql+psycopg"
    assert "***" in str(url)
    secret = settings.postgres_password.get_secret_value()
    if secret:
        assert secret not in str(url)


def test_alembic_single_head() -> None:
    alembic_cfg = Config(str(BACKEND_ROOT / "alembic.ini"))
    alembic_cfg.set_main_option("script_location", str(BACKEND_ROOT / "alembic"))
    script = ScriptDirectory.from_config(alembic_cfg)

    assert len(script.get_heads()) == 1


def test_health_endpoints_unit() -> None:
    client = TestClient(app)

    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}

    def override_ok() -> Generator[MagicMock]:
        session = MagicMock()
        yield session

    def override_fail() -> Generator[MagicMock]:
        session = MagicMock()
        session.execute.side_effect = SQLAlchemyError("connection refused")
        yield session

    try:
        app.dependency_overrides[get_db] = override_ok
        ok_resp = client.get("/api/health/db")
        assert ok_resp.status_code == 200
        assert ok_resp.json() == {"status": "ok", "database": "ok"}

        app.dependency_overrides[get_db] = override_fail
        fail_resp = client.get("/api/health/db")
        assert fail_resp.status_code == 503
        assert fail_resp.json() == {"detail": "Database unavailable"}
    finally:
        app.dependency_overrides.clear()
