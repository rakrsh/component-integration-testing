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
    download_root = storage_root.parent / "telemetry-downloads"
    download_root.mkdir(parents=True, exist_ok=True)
    (download_root / "telemetry.bin").write_bytes(bytes(range(256)) * 4096)
    downloads = DownloadManager(
        DownloaderConfig(secret_key="telemetry-secret-key-must-be-at-least-32-bytes"),
        local_root=download_root,
    )
    app.server.register_blueprint(create_blueprint(downloads))

    sensor_values = [((i * 13) % 101) / 10 for i in range(5000)]
    sensors = [
        {
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [-180 + (i * 2.13) % 360, -85 + (i * 1.17) % 170]},
            "properties": {"name": f"Sensor-{i:05}", "reading": sensor_values[i], "online": i % 11 != 0},
        }
        for i in range(3000)
    ]

    app.layout = html.Main([
        html.H1("Large IoT telemetry scenario"),
        FileUploader(id="telemetry-uploader", maxFiles=100, maxFileSize=100 * 1024 * 1024),
        html.Div(id="telemetry-upload-summary"),
        DashEChartsX(
            id="telemetry-chart",
            option={
                "title": {"text": "Sensor time series"},
                "tooltip": {"trigger": "axis"},
                "xAxis": {"type": "category", "data": list(range(5000))},
                "yAxis": {"type": "value"},
                "series": [{"type": "line", "data": sensor_values, "large": True, "sampling": "lttb", "showSymbol": False}],
            },
            style={"height": "500px"},
        ),
        html.Div(id="telemetry-chart-summary"),
        dol.Map(
            id="telemetry-map",
            center=[0, 0],
            zoom=1,
            children=[dol.TileLayer(source="OSM"), dol.VectorLayer(id="sensor-features", geojson={"type": "FeatureCollection", "features": sensors})],
            style={"height": "500px"},
        ),
        html.Div(id="telemetry-map-summary"),
        html.Button("Download telemetry payload", id="telemetry-download-button"),
        Downloader(id="telemetry-downloader", mode="native"),
    ])

    @app.callback(Output("telemetry-upload-summary", "children"), Input("telemetry-uploader", "completedFiles"))
    def summarize(files):
        return f"{len(files or [])} telemetry batches"

    @app.callback(Output("telemetry-chart-summary", "children"), Input("telemetry-chart", "click_data"))
    def chart(event):
        return str(event) if event else "No telemetry sample"

    @app.callback(Output("telemetry-map-summary", "children"), Input("telemetry-map", "clickData"))
    def map(event):
        if not event:
            return "No sensor selected"
        props = event.get("feature", {}).get("properties", {})
        return f"{props.get('name', 'Unknown')}: {props.get('reading', 'N/A')}"

    @app.callback(
        Output("telemetry-downloader", "download"),
        Input("telemetry-download-button", "n_clicks"),
        prevent_initial_call=True,
    )
    def download(_: int):
        return downloads.stream_file("telemetry.bin", filename="telemetry.bin")

    return app
