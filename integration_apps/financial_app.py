from pathlib import Path

import dash
import dash_openlayers as dol
from dash import Input, Output, html
from dash_downloader import DownloadManager, Downloader, DownloaderConfig
from dash_downloader.adapters.flask import create_blueprint
from dash_echartsx import DashEChartsX
from dash_file_uploader import FileUploader, UploaderConfig, configure_uploader
from flask import Request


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
    download_root = storage_root.parent / "financial-downloads"
    download_root.mkdir(parents=True, exist_ok=True)
    downloads = DownloadManager(
        DownloaderConfig(secret_key="financial-secret-key-must-be-at-least-32-bytes"),
        local_root=download_root,
    )
    app.server.register_blueprint(create_blueprint(downloads))

    hours = list(range(24 * 90))
    prices = [100 + (i * 0.37) % 30 - ((i // 168) * 0.2) for i in hours]
    branches = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-170 + i * 0.29, -70 + i * 0.19]},
            "properties": {"name": f"Branch-{i:05}", "balance": i * 1253.25},
        }
        for i in range(2500)
    ]

    app.layout = html.Main([
        html.H1("Financial market and branch scenario"),
        FileUploader(id="finance-uploader", maxFiles=50, acceptedFileTypes=[".csv", ".json"]),
        html.Div(id="finance-upload-summary"),
        DashEChartsX(
            id="finance-chart",
            option={
                "title": {"text": "Intraday portfolio simulation"},
                "tooltip": {"trigger": "axis"},
                "dataZoom": [{"type": "inside"}, {"start": 80, "end": 100}],
                "xAxis": {"type": "category", "data": hours},
                "yAxis": {"type": "value"},
                "series": [{"type": "line", "data": prices, "sampling": "lttb", "showSymbol": False}],
            },
            style={"height": "480px"},
        ),
        html.Div(id="finance-chart-summary"),
        dol.Map(
            id="finance-map",
            center=[15, 0],
            zoom=2,
            children=[dol.TileLayer(source="OSM"), dol.VectorLayer(id="branch-features", geojson={"type": "FeatureCollection", "features": branches})],
            style={"height": "480px"},
        ),
        html.Div(id="finance-map-summary"),
        html.Button("Generate report", id="finance-download-button"),
        Downloader(id="finance-downloader", mode="auto"),
    ])

    @app.callback(Output("finance-upload-summary", "children"), Input("finance-uploader", "completedFiles"))
    def summarize(files):
        return f"{len(files or [])} finance files"

    @app.callback(Output("finance-chart-summary", "children"), Input("finance-chart", "click_data"))
    def chart(event):
        return str(event) if event else "No market point"

    @app.callback(Output("finance-map-summary", "children"), Input("finance-map", "clickData"))
    def map(event):
        return event.get("feature", {}).get("properties", {}).get("name", "No branch") if event else "No branch"

    @app.callback(
        Output("finance-downloader", "download"),
        Input("finance-download-button", "n_clicks"),
        prevent_initial_call=True,
    )
    def report(_: int):
        rows = (f"hour,balance\n{i},{i * 1253.25:.2f}\n" for i in range(2160))
        return downloads.stream_generator(rows, filename="finance-report.csv", size_bytes=2160 * 30)

    return app
