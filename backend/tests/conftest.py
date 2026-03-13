from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from backend.core.config import Settings
from backend.main import create_app


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    data_dir = tmp_path / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    return Settings(
        app_env="test",
        debug=False,
        database_url=f"sqlite:///{data_dir / 'test.db'}",
        workflow_checkpointer_path=str(data_dir / "checkpoints.sqlite"),
        frontend_origins=["http://localhost:3000"],
        trusted_hosts=["localhost", "127.0.0.1", "testserver"],
        openai_api_key=None,
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    app = create_app(settings)
    with TestClient(app) as test_client:
        yield test_client
