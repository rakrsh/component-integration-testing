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
    download_root = storage_root.parent / "unicode-downloads"
    download_root.mkdir(parents=True, exist_ok=True)
    downloads = DownloadManager(
        DownloaderConfig(secret_key="unicode-audit-secret-key-must-be-at-least-32"),
        local_root=download_root,
    )
    app.server.register_blueprint(create_blueprint(downloads))

    labels = ["München", "東京", "São Paulo", "मुंबई", "القاهرة", "Москва", "Seoul", "Nairobi"]
    values = [81, 67, 73, 92, 58, 64, 88, 71]
    locations = [
        ("München", 11.576124, 48.137154),
        ("東京", 139.6917, 35.6895),
        ("São Paulo", -46.6333, -23.5505),
        ("मुंबई", 72.8777, 19.0760),
        ("القاهرة", 31.2357, 30.0444),
        ("Москва", 37.6173, 55.7558),
        ("Seoul", 126.9780, 37.5665),
        ("Nairobi", 36.8219, -1.2921),
    ]
    features = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [longitude, latitude]},
            "properties": {"name": name},
        }
        for name, longitude, latitude in locations
    ]

    app.layout = html.Main([
        html.H1("Unicode, localization, and audit scenario"),
        FileUploader(
            id="unicode-uploader",
            maxFiles=8,
            acceptedFileTypes=[".txt", ".csv", ".json", ".pdf"],
        ),
        html.Div(id="unicode-upload-summary"),
        DashEChartsX(
            id="unicode-chart",
            option={
                "title": {"text": "Regional completion"},
                "xAxis": {"type": "category", "data": labels},
                "yAxis": {"type": "value", "max": 100},
                "series": [{"type": "bar", "data": values}],
            },
            style={"height": "420px"},
        ),
        html.Div(id="unicode-chart-summary"),
        dol.Map(
            id="unicode-map",
            center=[20, 20],
            zoom=2,
            children=[dol.TileLayer(source="OSM"), dol.VectorLayer(id="unicode-features", geojson={"type": "FeatureCollection", "features": features})],
            style={"height": "420px"},
        ),
        html.Div(id="unicode-map-summary"),
        html.Button("Export UTF-8 audit", id="unicode-download-button"),
        Downloader(id="unicode-downloader", mode="stream"),
    ])

    @app.callback(Output("unicode-upload-summary", "children"), Input("unicode-uploader", "completedFiles"))
    def upload(files):
        return f"{len(files or [])} Unicode upload(s)"

    @app.callback(Output("unicode-chart-summary", "children"), Input("unicode-chart", "click_data"))
    def chart(event):
        return event.get("name", "No region") if event else "No region"

    @app.callback(Output("unicode-map-summary", "children"), Input("unicode-map", "clickData"))
    def map(event):
        return event.get("feature", {}).get("properties", {}).get("name", "No location") if event else "No location"

    @app.callback(
        Output("unicode-downloader", "download"),
        Input("unicode-download-button", "n_clicks"),
        prevent_initial_call=True,
    )
    def export(_: int):
        return downloads.stream_generator(
            lambda: iter(["region,status\n".encode(), "東京,done\n".encode(), "São Paulo,done\n".encode(), "القاهرة,pending\n".encode()]),
            filename="audit-東京.csv",
        )

    return app
