"""Lab: a build-your-own scatter plot of any two indicators on the site.

Dot size and colour can show further indicators, or region / income group. Countries
picked in the country selector are ringed and named. The figure is built by
plotting.lab_scatter; assets/scatter_log.js adds the log-axis checkboxes under it.
"""
import dash
from dash import dcc, html, Input, Output, callback

from plotting import (section_tabs, lab_scatter, lab_indicator_options,
                      LAB_DEFAULTS, LAB_GROUPINGS)

dash.register_page(__name__, title="Lab", name="Lab")

INDICATOR_OPTIONS = lab_indicator_options()
SIZE_OPTIONS = [{"label": "Same size for all", "value": "none"}] + INDICATOR_OPTIONS
COLOUR_OPTIONS = ([{"label": "One colour", "value": "none"}]
                  + [{"label": label, "value": key} for key, label in LAB_GROUPINGS.items()]
                  + INDICATOR_OPTIONS)
YEAR_OPTIONS = ([{"label": "Over time (slider)", "value": "animate"}, {"label": "Latest available", "value": "latest"}]
                + [{"label": str(y), "value": y} for y in range(2025, 1989, -1)])

_LABEL = {"font-family": "Verdana, Arial", "font-size": "0.8rem", "color": "gray", "margin-bottom": "0.25rem", "display": "block"}


def _control(label, component):
    return html.Div([html.Label(label, htmlFor=component.id, style=_LABEL), component], className="fx-lab-control")


layout = html.Div([
    section_tabs("Lab"),
    html.Br(),
    html.Br(),
    html.H1("Lab", style={"font-family": "Verdana, Arial", "color": "navy"}),
    html.Div([
        html.Div([
            _control("X axis", dcc.Dropdown(id="lab_x", options=INDICATOR_OPTIONS, value=LAB_DEFAULTS["x"], clearable=False)),
            _control("Y axis", dcc.Dropdown(id="lab_y", options=INDICATOR_OPTIONS, value=LAB_DEFAULTS["y"], clearable=False)),
            _control("Dot size", dcc.Dropdown(id="lab_size", options=SIZE_OPTIONS, value=LAB_DEFAULTS["size"], clearable=False)),
            _control("Colour", dcc.Dropdown(id="lab_colour", options=COLOUR_OPTIONS, value=LAB_DEFAULTS["colour"], clearable=False)),
            _control("Year", dcc.Dropdown(id="lab_year", options=YEAR_OPTIONS, value="animate", clearable=False)),
        ], className="fx-lab-controls",
           style={"display": "grid", "grid-template-columns": "repeat(auto-fit, minmax(200px, 1fr))",
                  "gap": "0.75rem 1rem", "padding": "1rem"}),
        dcc.Loading(dcc.Graph(id="lab_graph"), type="cube"),
    ], style={"border": "1px solid black"}),
])


@callback(
    Output("lab_graph", "figure"),
    Input("lab_x", "value"),
    Input("lab_y", "value"),
    Input("lab_size", "value"),
    Input("lab_colour", "value"),
    Input("lab_year", "value"),
    Input("countries", "value"),
)
def update_lab(x, y, size, colour, year, countries):
    return lab_scatter(x, y, size_key=size, colour_key=colour, year=year, countries=countries)
