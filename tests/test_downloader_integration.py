from pathlib import Path

import pytest
from dash import Dash
from flask.testing import FlaskClient

from integration_app import create_app


@pytest.fixture
def downloader_app(tmp_path: Path) -> Dash:
    return create_app(tmp_path / "uploads")


@pytest.fixture
def downloader_client(downloader_app: Dash) -> FlaskClient:
    return downloader_app.server.test_client()


def test_downloader_layout_and_callback(downloader_app: Dash, downloader_client: FlaskClient) -> None:
    layout = downloader_client.get("/_dash-layout")
    assert layout.status_code == 200
    assert "downloader" in layout.get_data(as_text=True)

    response = downloader_client.post(
        "/_dash-update-component",
        json={
            "output": "downloader.download",
            "outputs": {"id": "downloader", "property": "download"},
            "inputs": [{"id": "download-button", "property": "n_clicks", "value": 1}],
            "state": [],
            "changedPropIds": ["download-button.n_clicks"],
        },
    )
    assert response.status_code == 200
    descriptor = response.get_json()["response"]["downloader"]["download"]
    assert descriptor["filename"] == "report.txt"
    assert descriptor["size_bytes"] > 0
    assert descriptor["request_id"]
    assert descriptor["url"].startswith("/_dash_downloader/")


def test_local_download_and_byte_range(
    downloader_app: Dash, downloader_client: FlaskClient
) -> None:
    descriptor = downloader_app.downloads.stream_file(
        "report.txt", filename="report.txt"
    )
    downloaded = downloader_client.get(descriptor["url"])
    assert downloaded.status_code == 200
    assert downloaded.data.startswith(b"component,integration")

    ranged = downloader_client.get(
        descriptor["url"],
        headers={"Range": "bytes=0-8"},
    )
    assert ranged.status_code == 206
    assert ranged.data == b"component"
    assert ranged.headers["Accept-Ranges"] == "bytes"
    assert ranged.headers["Content-Range"].startswith("bytes 0-8/")


def test_generated_download_descriptor(downloader_app: Dash, downloader_client: FlaskClient) -> None:
    downloads = downloader_app.downloads
    descriptor = downloads.stream_generator(
        lambda: iter([b"name,score\n", b"Dash,100\n"]),
        filename="scores.csv",
        size_bytes=20,
    )
    ticket_url = descriptor["url"]
    response = downloader_client.get(ticket_url)
    assert response.status_code == 200
    assert response.data == b"name,score\nDash,100\n"
    assert "filename=" in response.headers["Content-Disposition"]


def test_invalid_and_expired_style_download_tickets(downloader_client: FlaskClient) -> None:
    assert downloader_client.get("/_dash_downloader/not-a-ticket").status_code == 403
    assert downloader_client.get("/_dash_downloader/not-a-ticket", headers={"Range": "bytes=0-9"}).status_code == 403
