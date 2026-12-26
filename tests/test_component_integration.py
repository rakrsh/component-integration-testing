import re
from collections.abc import Iterator
from threading import Thread
from typing import Any

import pytest
from dash import Dash
from flask.testing import FlaskClient
from playwright.sync_api import sync_playwright
from werkzeug.serving import make_server

from integration_apps.financial_app import create_app as create_financial_app
from integration_apps.logistics_app import create_app as create_logistics_app
from integration_apps.resilience_app import create_app as create_resilience_app
from integration_apps.telemetry_app import create_app as create_telemetry_app
from integration_apps.unicode_audit_app import create_app as create_unicode_app


def _walk_layout(node: Any) -> Iterator[dict[str, Any]]:
    if isinstance(node, dict):
        yield node
        yield from _walk_layout(node.get("props", {}).get("children"))
    elif isinstance(node, list):
        for child in node:
            yield from _walk_layout(child)


def _dispatch_callback(
    client: FlaskClient,
    output: str,
    input_id: str,
    input_property: str,
    value: Any,
) -> dict[str, Any]:
    response = client.post(
        "/_dash-update-component",
        json={
            "output": f"{output}.children",
            "outputs": {"id": output, "property": "children"},
            "inputs": [{"id": input_id, "property": input_property, "value": value}],
            "state": [],
            "changedPropIds": [f"{input_id}.{input_property}"],
        },
    )
    assert response.status_code == 200, response.get_data(as_text=True)
    return response.get_json()["response"]


def test_all_components_serialize_in_one_dash_layout(
    app: Dash, client: FlaskClient
) -> None:
    response = client.get("/_dash-layout")
    assert response.status_code == 200

    components = {
        node.get("props", {}).get("id"): node
        for node in _walk_layout(response.get_json())
        if node.get("props", {}).get("id")
    }
    assert {
        "uploader",
        "chart",
        "map",
        "sample-features",
        "downloader",
        "stream",
    } <= components.keys()
    assert components["chart"]["props"]["option"]["series"][0]["data"] == [1, 2]
    assert components["map"]["props"]["center"] == [0, 0]
    assert len(components["uploader"]["props"]["acceptedFileTypes"]) == 1
    assert len(app.callback_map) == 6


def test_component_bundles_are_included_and_served(
    client: FlaskClient,
) -> None:
    page = client.get("/")
    assert page.status_code == 200

    script_urls = re.findall(r'<script[^>]+src="([^"]+)"', page.get_data(as_text=True))
    for package in (
        "dash_file_uploader",
        "dash_echartsx",
        "dash_openlayers",
        "dash_downloader",
        "dash_streams",
    ):
        package_scripts = [
            url for url in script_urls if f"/{package}/" in url
        ]
        assert package_scripts, f"No JavaScript bundle registered for {package}"
        for url in package_scripts:
            bundle = client.get(url)
            assert bundle.status_code == 200, f"{url}: {bundle.status_code}"
            assert bundle.data


def test_all_components_mount_without_browser_errors(app: Dash) -> None:
    server = make_server("127.0.0.1", 0, app.server)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    errors: list[str] = []

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                page.locator("#uploader").wait_for()
                page.locator("#chart canvas").wait_for()
                page.locator("#map .ol-viewport").wait_for()
                page.locator("#download-button").wait_for()
                page.locator("#stream").wait_for()
                assert errors == []
            finally:
                browser.close()
    finally:
        server.shutdown()
        thread.join()


@pytest.mark.parametrize(
    ("output", "input_id", "input_property", "value", "expected"),
    [
        (
            "upload-summary",
            "uploader",
            "completedFiles",
            [{"uploadRef": "ref-1", "filename": "sample.txt"}],
            "1 completed file(s)",
        ),
        (
            "chart-click-summary",
            "chart",
            "click_data",
            {"name": "A", "value": 1},
            "A",
        ),
        (
            "map-click-summary",
            "map",
            "clickData",
            {"feature": {"properties": {"name": "Origin"}}},
            "Origin",
        ),
    ],
)
def test_component_callback_props_reach_dash_callbacks(
    client: FlaskClient,
    output: str,
    input_id: str,
    input_property: str,
    value: Any,
    expected: str,
) -> None:
    result = _dispatch_callback(
        client, output, input_id, input_property, value
    )
    assert result[output]["children"] == expected


def test_uploader_requires_authorization(client: FlaskClient) -> None:
    response = client.post(
        "/_dash_file_uploader/sessions",
        json={"files": [{"filename": "sample.txt", "size": 1}]},
    )
    assert response.status_code == 401
    assert response.get_json()["code"] == "UNAUTHENTICATED"


def test_uploader_upload_finalize_and_download(
    client: FlaskClient,
) -> None:
    headers = {"X-Test-User": "integration-user"}
    created = client.post(
        "/_dash_file_uploader/sessions",
        json={
            "files": [
                {"filename": "sample.txt", "size": 5, "mediaType": "text/plain"}
            ]
        },
        headers=headers,
    )
    assert created.status_code == 201
    payload = created.get_json()
    session_id = payload["sessionId"]
    file_id = payload["files"][0]["fileId"]

    chunk = client.post(
        f"/_dash_file_uploader/sessions/{session_id}/files/{file_id}/chunks",
        data=b"hello",
        headers={**headers, "Upload-Offset": "0"},
    )
    assert chunk.status_code == 200
    assert chunk.get_json()["receivedSize"] == 5

    finalized = client.post(
        f"/_dash_file_uploader/sessions/{session_id}/files/{file_id}/finalize",
        headers=headers,
    )
    assert finalized.status_code == 200
    upload_ref = finalized.get_json()["uploadRef"]

    downloaded = client.get(f"/_dash_file_uploader/files/{upload_ref}", headers=headers)
    assert downloaded.status_code == 200
    resolved = downloaded.get_json()
    assert resolved["uploadRef"] == upload_ref
    assert resolved["filename"] == "sample.txt"
    assert resolved["size"] == 5


def test_uploader_rejects_path_like_filenames(client: FlaskClient) -> None:
    response = client.post(
        "/_dash_file_uploader/sessions",
        json={"files": [{"filename": "../sample.txt", "size": 1}]},
        headers={"X-Test-User": "integration-user"},
    )
    assert response.status_code == 400


SCENARIO_APPS = [
    pytest.param(create_logistics_app, "logistics", id="logistics"),
    pytest.param(create_financial_app, "finance", id="financial"),
    pytest.param(create_telemetry_app, "telemetry", id="telemetry"),
    pytest.param(create_unicode_app, "unicode", id="unicode-audit"),
    pytest.param(create_resilience_app, "resilience", id="resilience"),
]


@pytest.mark.parametrize(("create_scenario_app", "prefix"), SCENARIO_APPS)
def test_complex_scenario_layouts_serialize(
    tmp_path: Any,
    create_scenario_app: Any,
    prefix: str,
) -> None:
    app = create_scenario_app(tmp_path / f"{prefix}-uploads")
    client = app.server.test_client()
    response = client.get("/_dash-layout")
    assert response.status_code == 200

    layout = response.get_json()
    components = {
        node["props"]["id"]: node
        for node in _walk_layout(layout)
        if node.get("props", {}).get("id")
    }
    assert f"{prefix}-uploader" in components
    assert f"{prefix}-chart" in components
    assert f"{prefix}-map" in components
    assert f"{prefix}-downloader" in components
    assert len(app.callback_map) >= 4


@pytest.mark.parametrize(("create_scenario_app", "prefix"), SCENARIO_APPS)
def test_complex_scenario_apps_mount_without_browser_errors(
    tmp_path: Any,
    create_scenario_app: Any,
    prefix: str,
) -> None:
    app = create_scenario_app(tmp_path / f"{prefix}-uploads")
    server = make_server("127.0.0.1", 0, app.server)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    errors: list[str] = []

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page()
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                page.locator(f"#{prefix}-uploader").wait_for()
                page.locator(f"#{prefix}-chart canvas").wait_for()
                page.locator(f"#{prefix}-map .ol-viewport").wait_for()
                assert errors == []
            finally:
                browser.close()
    finally:
        server.shutdown()
        thread.join()


def test_large_scenario_data_is_retained_in_layout(tmp_path: Any) -> None:
    logistics = create_logistics_app(tmp_path / "logistics")
    logistics_layout = logistics.server.test_client().get("/_dash-layout").get_json()
    logistics_components = {
        node["props"]["id"]: node
        for node in _walk_layout(logistics_layout)
        if node.get("props", {}).get("id")
    }
    assert len(logistics_components["fleet-features"]["props"]["geojson"]["features"]) == 1200
    assert len(logistics_components["logistics-chart"]["props"]["option"]["series"][0]["data"]) == 365

    telemetry = create_telemetry_app(tmp_path / "telemetry")
    telemetry_layout = telemetry.server.test_client().get("/_dash-layout").get_json()
    telemetry_components = {
        node["props"]["id"]: node
        for node in _walk_layout(telemetry_layout)
        if node.get("props", {}).get("id")
    }
    assert len(telemetry_components["sensor-features"]["props"]["geojson"]["features"]) == 3000
    assert len(telemetry_components["telemetry-chart"]["props"]["option"]["series"][0]["data"]) == 5000


@pytest.mark.parametrize(
    ("create_scenario_app", "prefix", "expected_features"),
    [
        pytest.param(create_resilience_app, "resilience", 0, id="empty"),
        pytest.param(create_unicode_app, "unicode", 8, id="unicode"),
    ],
)
def test_scenario_map_edge_cases(
    tmp_path: Any,
    create_scenario_app: Any,
    prefix: str,
    expected_features: int,
) -> None:
    app = create_scenario_app(tmp_path / f"{prefix}-uploads")
    layout = app.server.test_client().get("/_dash-layout").get_json()
    components = {
        node["props"]["id"]: node
        for node in _walk_layout(layout)
        if node.get("props", {}).get("id")
    }
    map_features = next(
        node
        for node in components.values()
        if node.get("props", {}).get("geojson", {}).get("type") == "FeatureCollection"
    )
    assert len(map_features["props"]["geojson"]["features"]) == expected_features
