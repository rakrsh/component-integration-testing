from dash import Dash
from flask.testing import FlaskClient

from examples.echarts_app import app


def test_echarts_example_layout() -> None:
    client: FlaskClient = app.server.test_client()
    response = client.get("/_dash-layout")
    assert response.status_code == 200
    assert "chart" in response.get_data(as_text=True)
