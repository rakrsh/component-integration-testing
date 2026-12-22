from pathlib import Path

import pytest
from dash import Dash
from flask.testing import FlaskClient

from integration_app import create_app


@pytest.fixture
def app(tmp_path: Path) -> Dash:
    return create_app(tmp_path / "uploads")


@pytest.fixture
def client(app: Dash) -> FlaskClient:
    return app.server.test_client()
