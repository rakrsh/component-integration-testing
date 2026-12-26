import re
from typing import Any

import pytest
from flask.testing import FlaskClient

from examples.streams_app import app


@pytest.fixture
def client() -> FlaskClient:
    return app.server.test_client()


def test_stream_component_layout_and_bundle(client: FlaskClient) -> None:
    layout_response = client.get("/_dash-layout")
    assert layout_response.status_code == 200
    layout = layout_response.get_json()
    stream = next(
        node
        for node in _walk_layout(layout)
        if node.get("props", {}).get("id") == "event-stream"
    )
    assert stream["props"]["url"] == "/stream/events"
    assert stream["props"]["format"] == "ndjson"

    page = client.get("/")
    assert page.status_code == 200
    scripts = re.findall(r'<script[^>]+src="([^"]+)"', page.get_data(as_text=True))
    bundle_urls = [url for url in scripts if "/dash_streams/" in url]
    assert bundle_urls, "No JavaScript bundle registered for dash-streams"
    for url in bundle_urls:
        bundle = client.get(url)
        assert bundle.status_code == 200, f"{url}: {bundle.status_code}"
        assert bundle.data


def test_sse_endpoint_emits_stream_events(client: FlaskClient) -> None:
    response = client.get("/stream/events")
    assert response.status_code == 200
    assert response.mimetype == "text/event-stream"
    assert b"id: 1" in response.data
    assert b"Example stream event 1" in response.data


def test_stream_status_callback(client: FlaskClient) -> None:
    response = client.post(
        "/_dash-update-component",
        json={
            "output": "stream-status.children",
            "outputs": {"id": "stream-status", "property": "children"},
            "inputs": [
                {"id": "event-stream", "property": "status", "value": "connected"},
                {"id": "event-stream", "property": "stats", "value": {"received": 5}},
            ],
            "state": [],
            "changedPropIds": ["event-stream.stats"],
        },
    )
    assert response.status_code == 200
    assert response.get_json()["response"]["stream-status"]["children"] == (
        "connected: 5 events received"
    )


def _walk_layout(node: Any):
    if isinstance(node, dict):
        yield node
        yield from _walk_layout(node.get("props", {}).get("children"))
    elif isinstance(node, list):
        for child in node:
            yield from _walk_layout(child)


