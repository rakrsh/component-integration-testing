from pathlib import Path

import dash
import dash_openlayers as dol
from dash import Input, Output, html
from dash_echartsx import DashEChartsX
from dash_file_uploader import FileUploader, UploaderConfig, configure_uploader
from dash_downloader import DownloadManager, Downloader, DownloaderConfig
from dash_downloader.adapters.flask import create_blueprint
from dash_streams import LogStream, SseEvent, format_sse
from flask import Request, Response


def _authorize_upload(
    request: Request, operation: str, owner: str | None
) -> str | None:
    del operation
    principal = request.headers.get("X-Test-User")
    if principal is None or (owner is not None and principal != owner):
        return None
    return principal


def create_app(storage_root: Path) -> dash.Dash:
    app = dash.Dash(__name__)
    @app.server.get("/streams/events")
    def stream_events() -> Response:
        def generate():
            for index in range(3):
                yield format_sse(
                    SseEvent(
                        id=str(index + 1),
                        event="log",
                        data={
                            "severity": "INFO",
                            "message": f"Integration event {index + 1}",
                        },
                    )
                )

        return Response(generate(), mimetype="text/event-stream")

    configure_uploader(
        app,
        UploaderConfig(storage_root=storage_root, authorizer=_authorize_upload),
    )
    download_root = storage_root.parent / "downloads"
    download_root.mkdir(parents=True, exist_ok=True)
    (download_root / "report.txt").write_text(
        "component,integration\nDash,working\n",
        encoding="utf-8",
    )
    downloads = DownloadManager(
        DownloaderConfig(secret_key="integration-test-secret-key-at-least-32-bytes"),
        local_root=download_root,
    )
    app.server.register_blueprint(create_blueprint(downloads))
    app.downloads = downloads

    app.layout = html.Main(
        [
            html.H1("Dash component integration test"),
            FileUploader(
                id="uploader",
                maxFileSize=1024 * 1024,
                maxFiles=3,
                acceptedFileTypes=[".txt"],
            ),
            html.Div(id="upload-summary"),
            DashEChartsX(
                id="chart",
                option={
                    "title": {"text": "Integration chart"},
                    "tooltip": {},
                    "xAxis": {"type": "category", "data": ["A", "B"]},
                    "yAxis": {"type": "value"},
                    "series": [{"type": "bar", "data": [1, 2]}],
                },
                style={"height": "320px"},
            ),
            html.Div(id="chart-click-summary"),
            dol.Map(
                id="map",
                center=[0, 0],
                zoom=2,
                children=[
                    dol.TileLayer(source="OSM"),
                    dol.VectorLayer(
                        id="sample-features",
                        geojson={
                            "type": "FeatureCollection",
                            "features": [
                                {
                                    "type": "Feature",
                                    "geometry": {
                                        "type": "Point",
                                        "coordinates": [0, 0],
                                    },
                                    "properties": {"name": "Origin"},
                                }
                            ],
                        },
                    ),
                ],
                style={"height": "320px"},
            ),
            html.Div(id="map-click-summary"),
            html.Button("Download report", id="download-button"),
            Downloader(id="downloader", mode="stream"),
            html.Div(id="download-status-summary"),
            LogStream(
                id="stream",
                url="/streams/events",
                format="ndjson",
                max_items=100,
                throttle_ms=100,
                height="240px",
            ),
            html.Div(id="stream-status-summary"),
        ]
    )

    @app.callback(
        Output("upload-summary", "children"),
        Input("uploader", "completedFiles"),
    )
    def summarize_uploads(files: list[dict] | None) -> str:
        return f"{len(files or [])} completed file(s)"

    @app.callback(
        Output("chart-click-summary", "children"),
        Input("chart", "click_data"),
    )
    def summarize_chart_click(event: dict | None) -> str:
        return event.get("name", "No chart click") if event else "No chart click"

    @app.callback(
        Output("map-click-summary", "children"),
        Input("map", "clickData"),
    )
    def summarize_map_click(event: dict | None) -> str:
        return event.get("feature", {}).get("properties", {}).get(
            "name", "No map click"
        ) if event else "No map click"

    @app.callback(
        Output("downloader", "download"),
        Input("download-button", "n_clicks"),
        prevent_initial_call=True,
    )
    def prepare_download(_: int) -> dict:
        return downloads.stream_file("report.txt", filename="report.txt")

    @app.callback(
        Output("download-status-summary", "children"),
        Input("downloader", "status"),
        Input("downloader", "effective_mode"),
    )
    def summarize_download(status: str | None, mode: str | None) -> str:
        return f"{status or 'idle'}:{mode or 'none'}"

    @app.callback(
        Output("stream-status-summary", "children"),
        Input("stream", "status"),
        Input("stream", "stats"),
    )
    def summarize_stream(status: str | None, stats: dict | None) -> str:
        received = (stats or {}).get("received", 0)
        return f"{status or 'idle'}:{received} received"

    return app
