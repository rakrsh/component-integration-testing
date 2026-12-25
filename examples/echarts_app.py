from dash import Dash, Input, Output, html
from dash_echartsx import DashEChartsX


app = Dash(__name__)
app.layout = html.Div([
    html.H1("ECharts example"),
    DashEChartsX(
        id="chart",
        option={
            "title": {"text": "Quarterly results"},
            "xAxis": {"type": "category", "data": ["Q1", "Q2", "Q3", "Q4"]},
            "yAxis": {"type": "value"},
            "series": [{"type": "bar", "data": [3, 7, 5, 9]}],
        },
        style={"height": "400px"},
    ),
    html.Div(id="chart-click"),
])


@app.callback(Output("chart-click", "children"), Input("chart", "click_data"))
def show_click(event):
    return str(event) if event else "Click a bar"
