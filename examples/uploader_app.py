from pathlib import Path

from dash import Dash, html
from dash_file_uploader import FileUploader, UploaderConfig, configure_uploader
from flask import Request


def authorize(request: Request, operation: str, owner: str | None) -> str | None:
    del operation
    principal = request.headers.get("X-Example-User")
    if principal is None or (owner is not None and principal != owner):
        return None
    return principal


app = Dash(__name__)
configure_uploader(
    app,
    UploaderConfig(storage_root=Path("example_uploads"), authorizer=authorize),
)
app.layout = html.Div([
    html.H1("Uploader example"),
    FileUploader(id="uploader", maxFiles=5, acceptedFileTypes=[".txt", ".csv"]),
])
