import dash_openlayers as dol
from dash import Dash, Input, Output, html


app = Dash(__name__)
app.layout = html.Div([
    html.H1("OpenLayers example"),
    dol.Map(
        id="map",
        center=[77.5946, 12.9716],
        zoom=10,
        children=[
            dol.TileLayer(source="OSM"),
            dol.VectorLayer(
                id="features",
                geojson={
                    "type": "FeatureCollection",
                    "features": [{
                        "type": "Feature",
                        "geometry": {"type": "Point", "coordinates": [77.5946, 12.9716]},
                        "properties": {"name": "Bengaluru"},
                    }],
                },
            ),
        ],
        style={"height": "400px"},
    ),
    html.Div(id="map-click"),
])


@app.callback(Output("map-click", "children"), Input("map", "clickData"))
def show_click(event):
    if not event:
        return "Click the map"
    return event.get("feature", {}).get("properties", {}).get("name", "Map location")
