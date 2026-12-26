from dash import Dash, Input, Output, html
from dash_streams import LogStream, SseEvent, format_sse
from flask import Response


app = Dash(__name__)


@app.server.get("/stream/events")
def stream_events() -> Response:
    def generate():
        for index in range(5):
            yield format_sse(
                SseEvent(
                    id=str(index + 1),
                    event="log",
                    data={
                        "severity": "INFO" if index % 2 == 0 else "WARN",
                        "message": f"Example stream event {index + 1}",
                    },
                )
            )

    return Response(generate(), mimetype="text/event-stream")


app.layout = html.Main(
    [
        html.H1("dash-streams example"),
        LogStream(
            id="event-stream",
            url="/stream/events",
            format="ndjson",
            max_items=500,
            throttle_ms=250,
            height="360px",
        ),
        html.Div(id="stream-status"),
    ]
)


@app.callback(
    Output("stream-status", "children"),
    Input("event-stream", "status"),
    Input("event-stream", "stats"),
)
def show_stream_status(status: str | None, stats: dict | None) -> str:
    received = (stats or {}).get("received", 0)
    return f"{status or 'idle'}: {received} events received"


if __name__ == "__main__":
    app.run(debug=True)
