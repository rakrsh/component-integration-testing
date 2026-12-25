from dash import Dash
from flask.testing import FlaskClient

from examples.openlayers_app import app


def test_openlayers_example_layout() -> None:
    client: FlaskClient = app.server.test_client()
    response = client.get("/_dash-layout")
    assert response.status_code == 200
    assert "map" in response.get_data(as_text=True)
