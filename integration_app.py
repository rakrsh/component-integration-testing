from pathlib import Path

import dash
import dash_openlayers as dol
from dash import Input, Output, html
from dash_echartsx import DashEChartsX
from dash_file_uploader import FileUploader, UploaderConfig, configure_uploader
from flask import Request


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
    configure_uploader(
        app,
        UploaderConfig(storage_root=storage_root, authorizer=_authorize_upload),
    )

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

    return app
