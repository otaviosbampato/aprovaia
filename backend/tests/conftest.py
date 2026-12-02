from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import Settings
from app.main import create_app

ORIGIN = "https://app.aprova.test"


def make_settings(tmp_path: Path, **overrides) -> Settings:  # noqa: ANN003
    return Settings(
        _env_file=None,
        environment="test",
        database_url=f"sqlite:///{tmp_path / 'test.db'}",
        cors_origins=[ORIGIN],
        frontend_base_url=ORIGIN,
        **overrides,
    )


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return make_settings(tmp_path)


@pytest.fixture
def client(settings: Settings) -> Iterator[TestClient]:
    from app.db.base import Base

    application = create_app(settings)
    Base.metadata.create_all(application.state.database_engine)
    with TestClient(application, headers={"Origin": ORIGIN}) as test_client:
        yield test_client


@pytest.fixture
def db(client: TestClient) -> Iterator[Session]:
    factory = sessionmaker(bind=client.app.state.database_engine, expire_on_commit=False)
    with factory() as session:
        yield session
