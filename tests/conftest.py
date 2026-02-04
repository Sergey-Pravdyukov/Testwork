from __future__ import annotations

import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def api_key() -> str:
    return "dev-key"


@pytest.fixture(scope="session")
def client(tmp_path_factory: pytest.TempPathFactory, api_key: str) -> TestClient:
    """
    End-to-end test client:
    - creates a clean SQLite DB file
    - runs Alembic migrations
    - runs seed
    - returns FastAPI TestClient
    """
    db_path: Path = tmp_path_factory.mktemp("db") / "test.db"
    database_url = f"sqlite+pysqlite:///{db_path}"

    os.environ["DATABASE_URL"] = database_url
    os.environ["API_KEY"] = api_key
    os.environ["SEED_BUILDINGS"] = "10"
    os.environ["SEED_ORGS"] = "40"

    # Import after env is set (settings/db are created at import time).
    from alembic import command
    from alembic.config import Config

    alembic_cfg = Config("alembic.ini")
    command.upgrade(alembic_cfg, "head")

    from app.seed import seed

    seed()

    from app.main import app

    return TestClient(app)
