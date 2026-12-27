# sync Engine, sessionmaker, FastAPI get_db()

from collections.abc import Generator
from functools import lru_cache
from typing import Any

from sqlalchemy import URL, Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from ..core.config import get_settings


def create_db_engine(
    url: URL | str | None = None,
    *,
    echo: bool = False,
    connect_args: dict[str, Any] | None = None,
) -> Engine:
    return create_engine(
        url or get_settings().database_url,
        pool_pre_ping=True,
        echo=echo,
        connect_args=connect_args or {},
    )


@lru_cache
def get_engine() -> Engine:
    return create_db_engine()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        expire_on_commit=False,
    )


def get_db() -> Generator[Session]:
    with get_session_factory()() as session:
        yield session
