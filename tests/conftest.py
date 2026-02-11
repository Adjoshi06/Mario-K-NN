import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client(tmp_path_factory):
    db_dir = tmp_path_factory.mktemp("db")
    db_path = db_dir / "ragkart-test.sqlite3"

    os.environ["RAGKART_DATABASE_URL"] = f"sqlite:///{db_path}"
    os.environ["RAGKART_QUEUE_MODE"] = "inline"
    os.environ["RAGKART_REPORTS_DIR"] = str(tmp_path_factory.mktemp("reports"))

    from ragkart_api.main import app  # noqa: WPS433

    with TestClient(app) as test_client:
        yield test_client