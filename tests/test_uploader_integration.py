from pathlib import Path

import pytest
from dash import Dash
from flask.testing import FlaskClient

from examples.uploader_app import app


@pytest.fixture
def uploader_app(tmp_path: Path) -> Dash:
    app.server.config["TESTING"] = True
    return app


@pytest.fixture
def uploader_client(uploader_app: Dash) -> FlaskClient:
    return uploader_app.server.test_client()


def test_uploader_example_layout(uploader_app: Dash, uploader_client: FlaskClient) -> None:
    response = uploader_client.get("/_dash-layout")
    assert response.status_code == 200
    assert "uploader" in response.get_data(as_text=True)


def test_uploader_example_rejects_missing_authorization(uploader_client: FlaskClient) -> None:
    response = uploader_client.post(
        "/_dash_file_uploader/sessions",
        json={"files": [{"filename": "example.txt", "size": 4}]},
    )
    assert response.status_code == 401
