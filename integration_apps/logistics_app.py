from pathlib import Path

import dash
import dash_openlayers as dol
from dash import Input, Output, html
from dash_downloader import DownloadManager, Downloader, DownloaderConfig
from dash_downloader.adapters.flask import create_blueprint
from dash_echartsx import DashEChartsX
from dash_file_uploader import FileUploader, UploaderConfig, configure_uploader
from flask import Request


def _authorize(request: Request, operation: str, owner: str | None) -> str | None:
    del operation
    principal = request.headers.get("X-Test-User")
    if principal is None or (owner is not None and principal != owner):
        return None
    return principal


def create_app(storage_root: Path) -> dash.Dash:
    app = dash.Dash(__name__)
    configure_uploader(app, UploaderConfig(storage_root=storage_root, authorizer=_authorize))

    download_root = storage_root.parent / "logistics-downloads"
    download_root.mkdir(parents=True, exist_ok=True)
    (download_root / "fleet.csv").write_text(
        "vehicle,latitude,longitude,load\n"
        + "".join(f"V{i:04},{-90 + i % 180},{-180 + i % 360},{i % 100}\n" for i in range(1000)),
        encoding="utf-8",
    )
    downloads = DownloadManager(
        DownloaderConfig(secret_key="logistics-secret-key-must-be-at-least-32-bytes"),
        local_root=download_root,
    )
    app.server.register_blueprint(create_blueprint(downloads))
    app.downloads = downloads

    route = list(range(365))
    utilization = [round(40 + (i * 17) % 55 + (i % 7) * 0.5, 1) for i in route]
    features = [
        {
            "type": "Feature",
            "geometry": {
                "type": "Point",
                "coordinates": [-180 + (i * 1.37) % 360, -60 + (i * 0.83) % 120],
            },
            "properties": {
                "name": f"Vehicle-{i:04}",
                "status": ("active", "idle", "maintenance")[i % 3],
            },
        }
        for i in range(1200)
    ]

    app.layout = html.Main([
        html.H1("Global logistics stress scenario"),
        FileUploader(id="logistics-uploader", maxFiles=20, maxFileSize=50 * 1024 * 1024),
        html.Div(id="logistics-upload-summary"),
        DashEChartsX(
            id="logistics-chart",
            option={
                "title": {"text": "Fleet utilization - 365 days"},
                "tooltip": {"trigger": "axis"},
                "dataZoom": [{"type": "inside"}, {"type": "slider"}],
                "xAxis": {"type": "category", "data": route},
                "yAxis": {"type": "value", "min": 0, "max": 100},
                "series": [{"type": "line", "name": "Utilization", "data": utilization, "large": True}],
            },
            style={"height": "420px"},
        ),
        html.Div(id="logistics-chart-summary"),
        dol.Map(
            id="logistics-map",
            center=[0, 20],
            zoom=2,
            children=[
                dol.TileLayer(source="OSM"),
                dol.VectorLayer(
                    id="fleet-features",
                    geojson={"type": "FeatureCollection", "features": features},
                ),
            ],
            style={"height": "480px"},
        ),
        html.Div(id="logistics-map-summary"),
        html.Button("Download fleet manifest", id="logistics-download-button"),
        Downloader(id="logistics-downloader", mode="stream"),
    ])

    @app.callback(Output("logistics-upload-summary", "children"), Input("logistics-uploader", "completedFiles"))
    def summarize_upload(files):
        return f"{len(files or [])} logistics files completed"

    @app.callback(Output("logistics-chart-summary", "children"), Input("logistics-chart", "click_data"))
    def summarize_chart(event):
        return str(event) if event else "No route point selected"

    @app.callback(Output("logistics-map-summary", "children"), Input("logistics-map", "clickData"))
    def summarize_map(event):
        if not event:
            return "No vehicle selected"
        return event.get("feature", {}).get("properties", {}).get("name", "Unknown vehicle")

    @app.callback(
        Output("logistics-downloader", "download"),
        Input("logistics-download-button", "n_clicks"),
        prevent_initial_call=True,
    )
    def download_manifest(_: int):
        return downloads.stream_file("fleet.csv", filename="fleet.csv")

    return app
