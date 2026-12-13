import dash
from dash import Dash, dcc, html, Input, Output, callback, State, no_update, ALL, MATCH
import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import wbgapi as wb
import plotly.express as px 
import plotly.graph_objects as go
import pycountry
import math
import dash_daq as daq
import dash_bootstrap_components as dbc
import logging
import data_cache
import flask
from urllib.parse import urlparse
import theme
from plotting import wb_scatter, hist, world_bank_plot, abs_change, abs_change_scatter, map, indicator_plot, INDICATOR_HEADER_TYPE, INDICATOR_TOGGLE_TYPE, INDICATOR_EXTRA_TYPE, indicator_header_text, indicator_group_state

# Configure app
app = Dash(__name__, use_pages = True)
server = app.server  # Flask instance, used by gunicorn (app:server)

# Refresh stale World Bank data (older than WB_CACHE_MAX_AGE_DAYS, default 7) in the background
_cache_log = logging.getLogger("data_cache")
if not _cache_log.handlers:
    _handler = logging.StreamHandler()
    _handler.setFormatter(logging.Formatter("%(asctime)s [data_cache] %(message)s"))
    _cache_log.addHandler(_handler)
    _cache_log.setLevel(logging.INFO)
    _cache_log.propagate = False
data_cache.start_background_refresh()

if pycountry.countries.get(alpha_3="WLD") is None:
    pycountry.countries.add_entry(alpha_2="WD", alpha_3="WLD", name="World", numeric="926")
countries_list = [country.name for country in list(pycountry.countries)]

def classic_layout():
    """The original site layout, kept as it was (reachable via the 'Classic look' switch)."""
    return html.Div([
    dbc.NavbarSimple(
    children=[
        dbc.NavItem(html.A("✨ New look", href="/theme/modern", className="nav-link")),
        dbc.NavItem(dbc.NavLink("About", href="/about")),
        dbc.DropdownMenu(
            children=[
                dbc.DropdownMenuItem("Sections", header=True),
                dbc.DropdownMenuItem("Health", href="/"),
                dbc.DropdownMenuItem("Economy", href="/economy"),
                dbc.DropdownMenuItem("Social", href="/social"),
                dbc.DropdownMenuItem("Environment", href="/environment"),
                dbc.DropdownMenuItem("Lab", href="/lab"),
            ],
            nav=True,
            in_navbar=True,
            label="Country Explorer",
        ),
    ],
    brand="Factfulness Dashboard",
    brand_href="/",
    color="light",
    dark=False,
    fluid = True,
    sticky = True,
),
    html.Div([
        html.H1(["Country Explorer"], style={'font-family' : 'Cambria, Cochin, Georgia, Times, Times New Roman, serif', 'color' : 'orange', "text-align" : "center"}),
        html.Br(), html.Br(), html.Br(),
        html.Div([
            html.Div([
                # html.Span(html.B("Country explorer"), style={'font-family' : 'Verdana, Arial', 'color' : 'orange', "font-size" : "1.2rem"}),
                dbc.Button(
                "How to use",
                id="simple-toast-toggle",
                # id = "popover-target",
                color="info",
                className="mb-3",
                n_clicks=0,
                style={'background-color' : 'orange', 'color' : 'white', "margin-left" : "0.5%", "border" : "1px white"}
                ),
                #  dbc.Popover(
                #     dbc.PopoverBody(["Use the bar below to select countries and compare them.", html.Br(), "Change indicators will reflect trends from the first country in the search box."]),
                #     target="popover-target",
                #     trigger="legacy",
                # ),
            ], style={"display" : "flex", "justify-content" : "space-between"}),
            html.Center(
            dbc.Toast(
                html.P(["Use the bar below to select countries and compare them.", html.Br(), "Change indicators will reflect the change of the times series of the first country in the search bar."]),
                id="simple-toast",
                header="How-to guide",
                is_open=False,
                dismissable=True,
                className = "mt-3",
                # top: 66 positions the toast below the navbar
                style={"width": 350, "background-color" : "white", "margin-bottom" : '1%'},
                ),),
            dcc.Dropdown(
                countries_list,
                value=["World"],
                id='countries',
                multi= True, 
                placeholder = "Select one or more countries",
                style = {'width' : '100%'}
            ),], style={'width': '100%', 'font-family': 'Verdana, Arial', "margin-bottom" : "1%"}),

        # dcc.Upload(html.Button('Subir archivo', style = {'font-family' : 'Verdana, Arial', 'color' : '#ec607b'}), id = "upload-data")
    ]),
    html.Br(),
    dash.page_container,
    html.Br(),
    html.Footer([
        html.Center([
        html.P("Data comes from the World Bank, the IMF, the OECD and Brazil's Tesouro Nacional",style={"color" : "white", "font-family" : 'Verdana, Arial', "text-align" : "center"}),
        html.P(f"Made by Caio Simon", style={"color" : "white", "font-family" : 'Verdana, Arial',"text-align" : "center"}),
        html.P([html.A("Email", href="mailto:cs67685@student.uni-lj.si"),"      ", html.A("LinkedIn", href = "https://www.linkedin.com/in/caio-simon-109732231/")], style={"color" : "white", "font-family" : 'Verdana, Arial', "text-align" : "center"}),
    ])
    ], style={"background-color" : "navy", "width" : "99%", "padding" : "0.5%"})
])


def modern_layout():
    """The redesigned shell. Same component ids as classic_layout, so the callbacks serve both."""
    return html.Div([
        html.Header(html.Div([
            dcc.Link([html.Span(className="fx-brand-dot"), "Factfulness"], href="/", className="fx-brand"),
            html.Nav([
                dcc.Link("About", href="/about", className="fx-nav-link"),
                html.A("Classic look", href="/theme/classic", className="fx-theme-switch",
                       title="Switch back to the original design"),
            ], className="fx-nav"),
        ], className="fx-container fx-header-inner"), className="fx-header"),

        html.Div(html.Div([
            dcc.Dropdown(
                countries_list,
                value=["World"],
                id='countries',
                multi=True,
                placeholder="Select countries to compare",
                className="fx-country-select",
            ),
            dbc.Button("?", id="simple-toast-toggle", n_clicks=0, className="fx-help",
                       title="How to use"),
            dbc.Toast(
                "Pick countries to compare. Change indicators follow the first country.",
                id="simple-toast",
                header="How to use",
                is_open=False,
                dismissable=True,
                className="fx-toast",
            ),
        ], className="fx-container fx-picker"), className="fx-picker-bar"),

        html.Main(dash.page_container, className="fx-container fx-main"),

        html.Footer(html.Div([
            html.Span("Data: World Bank, IMF, OECD, Tesouro Nacional"),
            html.Span("Made by Caio Simon"),
            html.A("Email", href="mailto:cs67685@student.uni-lj.si"),
            html.A("LinkedIn", href="https://www.linkedin.com/in/caio-simon-109732231/"),
        ], className="fx-container fx-footer-inner"), className="fx-footer"),
    ], className="fx-modern")


def serve_layout():
    return modern_layout() if theme.is_modern() else classic_layout()


app.layout = serve_layout
app.title = "Factfulness Dashboard"

# Phones only lay the page out at device width with a viewport tag. The modern theme is built
# for that; the classic one is served as it always was (zoomed-out desktop page).
_VIEWPORT = '<meta name="viewport" content="width=device-width, initial-scale=1">'
_interpolate_index = app.interpolate_index


def _themed_index(**kwargs):
    if theme.is_modern():
        kwargs["metas"] = _VIEWPORT + kwargs.get("metas", "")
    return _interpolate_index(**kwargs)


app.interpolate_index = _themed_index

# Every page is written in the classic style; visitors on the modern theme get a converted copy
for _page in dash.page_registry.values():
    _page["layout"] = theme.themed_page(_page["layout"])


@app.server.route("/theme/<name>")
def set_theme(name):
    """Remember the visitor's theme in a cookie and send them back to the page they were on."""
    referrer = urlparse(flask.request.referrer or "")
    same_site = referrer.netloc == flask.request.host
    back = (referrer.path or "/") if same_site else "/"
    if same_site and referrer.query:
        back += "?" + referrer.query
    response = flask.redirect(back)
    if name in theme.THEMES:
        response.set_cookie(theme.COOKIE, name, max_age=365 * 24 * 3600, samesite="Lax")
    return response

@app.callback(
    Output("simple-toast", "is_open"),
    [Input("simple-toast-toggle", "n_clicks")],
)
def open_toast(n):
    if n == 0:
        return no_update
    return True

# One callback fills every indicator header on whichever page is shown
@app.callback(
    Output({"type": INDICATOR_HEADER_TYPE, "index": ALL}, "children"),
    Input("countries", "value"),
    State({"type": INDICATOR_HEADER_TYPE, "index": ALL}, "id"),
)
def update_indicator_headers(countries, header_ids):
    text = indicator_header_text(countries)
    return [text for _ in header_ids]

# Expand/collapse indicator rows to show the indicators of every selected country.
# Rows sharing a group (side-by-side boxes) open and close together.
_toggle = {"type": INDICATOR_TOGGLE_TYPE, "group": MATCH, "name": ALL}
_extra = {"type": INDICATOR_EXTRA_TYPE, "group": MATCH, "name": ALL}

@app.callback(
    Output(_extra, "children"),
    Output(_toggle, "children"),
    Output(_toggle, "style"),
    Output(_toggle, "n_clicks"),
    Input(_toggle, "n_clicks"),
    Input("countries", "value"),
    State(_extra, "id"),
)
def toggle_indicator_group(n_clicks, countries, extra_ids):
    return indicator_group_state([i["name"] for i in extra_ids], n_clicks, countries)

# groups_income = ["WLD", "MIC", "LIC", "HIC"]
# groups_region = ["MEA", "SSF", "EAS", "ECS", "SAS", "NAC", "LCN"]

# df = pd.read_csv("static\Metadata_Country_API_NY.GDP.MKTP.PP.CD_DS2_en_csv_v2_5360999.csv")
# countries = df["TableName"].tolist()

if __name__ == '__main__':
    app.run(debug=True)
