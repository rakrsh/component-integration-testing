from pathlib import Path

from dash import Dash, Input, Output, html
from dash_downloader import DownloadManager, Downloader, DownloaderConfig
from dash_downloader.adapters.flask import create_blueprint


app = Dash(__name__)
downloads = DownloadManager(
    DownloaderConfig(secret_key="example-downloader-secret-key-at-least-32-bytes"),
    local_root=Path("example_downloads"),
)
app.server.register_blueprint(create_blueprint(downloads))
app.layout = html.Div([
    html.H1("Downloader example"),
    html.Button("Download text", id="download-local"),
    html.Button("Generate CSV", id="download-generated"),
    Downloader(id="download"),
    html.Div(id="status"),
])


@app.callback(
    Output("download", "download"),
    Input("download-local", "n_clicks"),
    prevent_initial_call=True,
)
def download_local(_: int):
    return downloads.stream_file("report.txt", filename="report.txt")


@app.callback(
    Output("download", "download"),
    Input("download-generated", "n_clicks"),
    prevent_initial_call=True,
)
def download_generated(_: int):
    return downloads.stream_generator(
        lambda: iter([b"name,score\n", b"Dash,100\n"]),
        filename="scores.csv",
        size_bytes=20,
    )
