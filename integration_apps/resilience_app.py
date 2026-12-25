from pathlib import Path

import dash
import dash_openlayers as dol
from dash import Input, Output, html
from dash_downloader import DownloadManager, Downloader, DownloaderConfig
from dash_downloader.adapters.flask import create_blueprint
from dash_echartsx import DashEChartsX
from dash_file_uploader import FileUploader, UploaderConfig, configure_uploader


def create_app(storage_root: Path) -> dash.Dash:
    app = dash.Dash(__name__)
    configure_uploader(
        app,
        UploaderConfig(
            storage_root=storage_root,
            authorizer=lambda request, operation, owner: (
                request.headers.get("X-Test-User")
                if owner is None or request.headers.get("X-Test-User") == owner
                else None
            ),
        ),
    )
    download_root = storage_root.parent / "resilience-downloads"
    download_root.mkdir(parents=True, exist_ok=True)
    downloads = DownloadManager(
        DownloaderConfig(secret_key="resilience-secret-key-must-be-at-least-32"),
        local_root=download_root,
    )
    app.server.register_blueprint(create_blueprint(downloads))

    app.layout = html.Main([
        html.H1("Empty and resilience edge-case scenario"),
        FileUploader(id="resilience-uploader", maxFiles=0),
        html.Div(id="resilience-upload-summary"),
        DashEChartsX(
            id="resilience-chart",
            option={
                "title": {"text": "Empty dataset"},
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": []},
                "yAxis": {"type": "value"},
                "series": [{"type": "line", "data": []}],
            },
            style={"height": "320px"},
        ),
        html.Div(id="resilience-chart-summary"),
        dol.Map(
            id="resilience-map",
            center=[0, 0],
            zoom=0,
            children=[dol.TileLayer(source="OSM"), dol.VectorLayer(id="empty-features", geojson={"type": "FeatureCollection", "features": []})],
            style={"height": "320px"},
        ),
        html.Div(id="resilience-map-summary"),
        html.Button("Download empty CSV", id="resilience-download-button"),
        Downloader(id="resilience-downloader", mode="stream"),
    ])

    @app.callback(Output("resilience-upload-summary", "children"), Input("resilience-uploader", "completedFiles"))
    def upload(files):
        return "0 completed files" if not files else f"{len(files)} unexpected files"

    @app.callback(Output("resilience-chart-summary", "children"), Input("resilience-chart", "click_data"))
    def chart(event):
        return "No chart data" if not event else str(event)

    @app.callback(Output("resilience-map-summary", "children"), Input("resilience-map", "clickData"))
    def map(event):
        return "No map feature" if not event else str(event)

    @app.callback(
        Output("resilience-downloader", "download"),
        Input("resilience-download-button", "n_clicks"),
        prevent_initial_call=True,
    )
    def empty_download(_: int):
        return downloads.stream_generator(
            lambda: iter([b"column_a,column_b\n"]),
            filename="empty.csv",
            size_bytes=16,
        )

    return app
