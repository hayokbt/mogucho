from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def app(tmp_path: Path):
    return create_app(Settings(database_path=tmp_path / "master.db"))


@pytest.fixture
def client(app):
    with TestClient(app) as client:
        yield client
