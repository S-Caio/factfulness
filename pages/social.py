import dash
from dash import Dash, dcc, html, Input, Output, callback
import numpy as np
from scipy.stats import gmean
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import wbgapi as wb
import world_bank_data as wbd
import plotly.express as px 
import plotly.graph_objects as go
import pycountry
import math
import dash_daq as daq
from datetime import datetime
from plotly.subplots import make_subplots
import world_trade_data as wits
from plotting import wb_scatter, hist, world_bank_plot, abs_change, abs_change_scatter, map, indicator_plot, indicator_header, indicator_extra, indicator_row, log_toggle, controls_row
from plotting import wgi_years, wgi_bars, wgi_table, WGI_DIMENSIONS, wbl_bars, wbl_table


dash.register_page(__name__, title = "Social", name = "Social")

if pycountry.countries.get(alpha_3="WLD") is None:
    pycountry.countries.add_entry(alpha_2="WD", alpha_3="WLD", name="World", numeric="926")
countries_list = [country.name for country in list(pycountry.countries)]
countries_list_no_wld = [country.name for country in list(pycountry.countries) if country.name != "World"]

# Women, Business and the Law
WBL_HOME = "https://wbl.worldbank.org/"
WBL_METHOD_PDF = "https://wbl.worldbank.org/content/dam/sites/wbl/documents/2026/WBL-Methodology-Handbook-2026-FINAL.pdf"

# Worldwide Governance Indicators: links and the World Bank's definitions (2025 revision)
WGI_HOME = "https://www.worldbank.org/en/publication/worldwide-governance-indicators"
WGI_METHOD_SUMMARY = "https://www.worldbank.org/en/publication/worldwide-governance-indicators/documentation#3"
WGI_METHOD_PDF = "https://www.worldbank.org/content/dam/sites/govindicators/doc/The%20Worldwide%20Governance%20Indicators%202025%20Methodology%20Revision.pdf"
WGI_DEFINITIONS = {
    "VA": "perceptions of the extent to which citizens can participate in selecting their government, including electoral integrity, and of accountability "
          "mechanisms: access to information, government oversight bodies, and a robust traditional and digital media landscape.",
    "PV": "perceptions of how secure political power and governance are from destabilisation, and of the likelihood that authority will be challenged "
          "or changed through violent, coercive or unconstitutional means.",
    "GE": "perceptions of the quality of public services and the civil service, of policy formulation and implementation, and of the credibility of the government's decisions.",
    "RQ": "perceptions of the government's ability to design and implement policies and regulations that promote private sector development.",
    "RL": "perceptions of the extent to which people respect and follow the rules of society, including contract enforcement, property rights, "
          "the police, the courts, and the likelihood of crime and violence.",
    "CC": "perceptions of the extent to which public power is used for private gain, including petty and grand corruption, and capture of the state by elites and private interests.",
}
WGI_YEARS = wgi_years()[::-1]   # newest first in the dropdown
WGI_DEFAULT_YEARS = [y for y in (WGI_YEARS[0] - 10, WGI_YEARS[0]) if y in WGI_YEARS] if WGI_YEARS else []


layout = html.Div([
    html.Div([
        html.Div(dcc.Link("Health", href="/", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Economy", href = dash.page_registry['pages.economy']['path'], style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Social", href= "/social", style={"text-decoration" : "none", "color" : "white"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%",  "background-color" : "orange"}),
        html.Div(dcc.Link("Environment", href="/environment", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
    ], style = {"width" : "100%", "display" : "flex", "flex_direction" : "row", "height" : "25%"}),
    html.Br(),
    html.Br(),
    html.H1("Education", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='ed_map'),
                  daq.ToggleSwitch(id = "change_map", value = False, label = "Map | Histogram", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
        ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "secondary-graphic"),
                       daq.ToggleSwitch(id = "change_secondary", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                        indicator_header("secondary", group="secondary+ed_spend"),
                        html.Div([
                        html.Div(dcc.Graph(id = "secondary_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "secondary_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("secondary")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "ed_spend_graphic"),
                      daq.ToggleSwitch(id = "change_spend", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                    indicator_header("ed_spend", group="secondary+ed_spend"),
                    html.Div([
                        html.Div(dcc.Graph(id = "ed_spend_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "ed_spend_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("ed_spend")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                    type = "cube"
    ),
    html.Br(),
    dcc.Loading(
        html.Div(dcc.Graph(id='ed_scatter'),
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    html.H1("Gender parity", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='wmn_index_map'),
                  dcc.RadioItems(id = "change_wmn_index", options=['Bar chart', 'Map','Histogram'], value = 'Bar chart', style = {"font-family" : "Verdana, Arial"}, inline = True),
                  html.Div([
                      html.P(["The World Bank's ", html.A("Women, Business and the Law", href = WBL_HOME), " index scores how well each economy supports women's economic "
                              "opportunities across ten topics: Safety, Mobility, Work, Pay, Marriage, Parenthood, Childcare, Entrepreneurship, Assets and Pension. "
                              "Each score is the unweighted average of the ten topic scores, from 0 (worst) to 100 (best). There are three pillars: the ",
                              html.B("Legal Framework"), " (what the law says), the ", html.B("Supportive Framework"),
                              " (whether policies and institutions back those laws up), and ", html.B("Enforcement Perceptions"),
                              " (whether experts see the laws applied in practice). The map and histogram show the Legal Framework index. "
                              "The World Bank publishes this index for a single year so far (2025), so there is no trend to show yet. Hover over a bar to see its ten topic scores. ",
                              html.A("Methodology handbook (PDF)", href = WBL_METHOD_PDF), "."]),
                      html.Details([html.Summary("Show the topic scores as a table", style = {"cursor" : "pointer", "color" : "navy"}),
                                    html.Div(id = "wbl_table", style = {"overflow-x" : "auto", "padding" : "0.5rem 0"})]),
                  ], style = {"font-family" : "Verdana, Arial", "font-size" : "0.85rem", "padding" : "0.5rem 1rem 0.75rem 1rem"}),
        ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "govt_women-graphic"),
                       daq.ToggleSwitch(id = "change_govt", value = False, label = "Trend | Histogram", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                        indicator_header("gvt_wmn", group="gvt_wmn+wmn_salary"),
                        html.Div([
                        html.Div(dcc.Graph(id = "gvt_wmn_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "gvt_wmn_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("gvt_wmn")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "wmn_salary-graphic"),
                      daq.ToggleSwitch(id = "change_wmn_salary", value = False, label = "Trend | Histogram", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                    indicator_header("wmn_salary", group="gvt_wmn+wmn_salary"),
                    html.Div([
                        html.Div(dcc.Graph(id = "wmn_salary_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "wmn_salary_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("wmn_salary")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                    type = "cube"
    ),
    html.Br(),
    html.H1("Demographics", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='population-graphic'),
                  daq.ToggleSwitch(id = "change_pop_graphic", value = False, label = "Trend | Map", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}), log_toggle("log_pop"),
                  indicator_header("pop"),
                  html.Div([
                        html.Div(dcc.Graph(id = "pop_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "pop_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "pop_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("pop")
        ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "fertility-graphic"),
                       dcc.RadioItems(id = "change_fert", options=['Trend', 'Histogram','Scatterplot'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                        indicator_header("fert", group="fert+depend"),
                        html.Div([
                        html.Div(dcc.Graph(id = "fert_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "fert_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("fert")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "depend-graphic"),
                     dcc.RadioItems(id = "change_depend", options=['Trend', 'Histogram','Scatterplot'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                    indicator_header("depend", group="fert+depend"),
                    html.Div([
                        html.Div(dcc.Graph(id = "depend_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "depend_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("depend")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                    type = "cube"
    ),
    html.Br(),
    html.H1("Access to services", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "sanitation-graphic"),
                       daq.ToggleSwitch(id = "change_sanitation", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                        indicator_header("sanitation", group="sanitation+elec"),
                        html.Div([
                        html.Div(dcc.Graph(id = "sanitation_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "sanitation_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("sanitation")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "electricity-graphic"),
                      daq.ToggleSwitch(id = "change_elec", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                    indicator_header("elec", group="sanitation+elec"),
                    html.Div([
                        html.Div(dcc.Graph(id = "elec_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "elec_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("elec")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                    type = "cube"
    ),
    html.Br(),
    html.H1("Governance", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    html.Div([
        html.Div([
            html.P(["The World Bank's ", html.A("Worldwide Governance Indicators", href = WGI_HOME), " (WGI) rate six dimensions of governance. ",
                    "None of them is a single statistic: each score is a ", html.B("composite"), " that combines many existing data sources - surveys of households and firms, "
                    "and assessments by think tanks, NGOs, international organisations and commercial risk-rating agencies. "
                    "The scores therefore measure ", html.I("perceptions"), " of governance, as reported by these sources."]),
            html.P("They are built in four steps:"),
            html.Ol([
                html.Li("Each question or variable in the underlying sources is assigned to up to two of the six dimensions."),
                html.Li("Every one of those variables is rescaled to run from 0 to 1, higher meaning better governance."),
                html.Li(["An ", html.B("Unobserved Components Model"), " combines them into one estimate per country, year and dimension. It is essentially a weighted "
                         "average that gives more weight to sources that agree more with each other."]),
                html.Li("That estimate (roughly -2.5 to +2.5) is converted into an absolute score from 0 to 100, where 100 is the best possible governance."),
            ]),
            html.P(["Because every score is a statistical estimate, it has a margin of error: the thin black lines on each bar show the ", html.B("90% confidence interval"),
                    ". When two intervals overlap, the difference between them is not clear-cut. How many sources feed a score varies by country and dimension "
                    "(from 1 to 17 in 2024); hover over a bar to see it. Fewer sources means a wider interval."]),
            html.Details([
                html.Summary("What the six dimensions measure", style = {"cursor" : "pointer", "color" : "navy"}),
                html.Ul([html.Li([html.B(label + ": "), WGI_DEFINITIONS[dim]]) for dim, label, _ in WGI_DIMENSIONS]),
            ]),
            html.P(["Methodology: ", html.A("summary", href = WGI_METHOD_SUMMARY), " · ",
                    html.A("full 2025 methodology revision (PDF)", href = WGI_METHOD_PDF), " · ",
                    html.A("underlying source data", href = WGI_HOME), "."],
                   style = {"margin-top" : "0.75rem"}),
        ], style = {"font-family" : "Verdana, Arial", "font-size" : "0.85rem", "padding" : "0.75rem 1rem"}),
        dcc.Loading(html.Div([
            controls_row(
                html.Div([html.Span("Years (one panel each, up to 4): ", style = {"margin-right" : "0.5rem"}),
                          dcc.Dropdown(id = "wgi_years", options = WGI_YEARS, value = WGI_DEFAULT_YEARS, multi = True, clearable = False,
                                       style = {"min-width" : "18rem"})],
                         style = {"display" : "flex", "align-items" : "center", "font-family" : "Verdana, Arial"}),
                dcc.Checklist(id = "wgi_ci", options = [{"label" : " Show 90% confidence intervals", "value" : "ci"}], value = ["ci"],
                              inline = True, style = {"font-family" : "Verdana, Arial"}),
            ),
            dcc.Graph(id = "wgi_graphic"),
            html.Details([html.Summary("Show the scores as a table", style = {"cursor" : "pointer", "font-family" : "Verdana, Arial", "color" : "navy"}),
                          html.Div(id = "wgi_table", style = {"overflow-x" : "auto", "padding" : "0.5rem 0"})],
                         style = {"padding" : "0 1rem 0.75rem 1rem"}),
        ], style = {"padding" : "0 0.5rem"}), type = "cube"),
    ], style = {'border' : '1px solid black'}),
    # html.Br(),
    # dcc.Loading(
    #     html.Div(
    #         [html.Div([dcc.Graph(id = "debt-graphic"),
    #                     html.Div([
    #                     html.Div(dcc.Graph(id = "debt_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "debt_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
    #             ),
    #         html.Div([dcc.Graph(id = "bop-graphic"),
    #                 html.Div([
    #                     html.Div(dcc.Graph(id = "bop_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "bop_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
    #         type = "cube"),
    # html.Br(),
    # dcc.Loading(
    #     html.Div([dcc.Graph(id='import_export_graphic'),
    #             ],
    #             style = {'border' : '1px solid black'}),
    #             type= "cube"
    #     ),
    # html.Br(),
    # dcc.Loading(
    #     html.Div(
    #         [html.Div([dcc.Graph(id = "gini-graphic"),
    #                     html.Div([
    #                     html.Div(dcc.Graph(id = "gini_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "gini_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
    #             ),
    #         html.Div([dcc.Graph(id = "pov-graphic"),
    #                 html.Div([
    #                     html.Div(dcc.Graph(id = "pov_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "pov_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
    #         type = "cube"),
#     html.Div([
#             html.Div(
#                 html.Div(dcc.Graph(id = "measles-graphic")), style= {'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box', "grid-row" : "1 / 2"}
#                     ),
#             html.Div(
#                 html.Div(dcc.Graph(id = "dpt-graphic")), style= {'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box', "grid-row" : "2 / 3"}
#                     ),
#             html.Div([dcc.Graph(id='mortality_graphic'),
#               html.Div([
#                 html.Div(dcc.Graph(id = "mort_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
#                 html.Div(dcc.Graph(id = "mort_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
#                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})
#                 ],
#                 style = {'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box', "grid-row" : "1 / 3"}, )
#             ], style = {"display" : "grid", "grid-template-columns": "repeat(2, 1fr)", "grid-template-rows": "repeat(2, 1fr)", "grid-column-gap": "1%", "grid-row-gap": "2%"}),

#     html.Br(),

#     html.Div([dcc.Graph(id='life_GDP_graphic'), 
#               daq.ToggleSwitch(id = "change_life", value = True, label = "Life expectancy | Change in life expectancy", labelPosition = "top", style = {"font-family" : "Verdana, Arial"})], 
#               style = {'border' : '1px solid black'})
])

@callback(
    Output('ed_spend_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_spend', 'value'),
)
def literacy(countries, change_spend):
    if change_spend == False:
        fig = world_bank_plot(countries, "SE.XPD.TOTL.GD.ZS", "Government expenditure in education (% of GDP)", "% of GDP")
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SE.XPD.TOTL.GD.ZS", countries, "Government expenditure on education vs GDP per capita", "Gov't education expenditure (% of GDP)", "GDP per Capita")
    return fig

@indicator_row("ed_spend")
@callback(
    Output('ed_spend_ind_20', 'figure'),
    Output('ed_spend_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_ed_spend(countries):
    fig_20 = indicator_plot(countries, "SE.XPD.TOTL.GD.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "SE.XPD.TOTL.GD.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")
    return fig_20, fig_10

@callback(
    Output('secondary-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_secondary', 'value')
)
def upper_secondary(countries, change_secondary):
    if change_secondary == False:
        fig = world_bank_plot(countries, "SE.SEC.CUAT.UP.ZS", "Upper secondary education completion rate (% of 25+ population)", "% of population (25+)")
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SE.SEC.CUAT.UP.ZS", countries, "Upper secondary completion rate vs GDP per capita", "% of population (25+)", "GDP per Capita")
    return fig

@indicator_row("secondary")
@callback(
    Output('secondary_ind_20', 'figure'),
    Output('secondary_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_secondary(countries):
    fig_20 = indicator_plot(countries, "SE.SEC.CUAT.UP.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "SE.SEC.CUAT.UP.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")
    return fig_20, fig_10

@callback(
    Output('ed_map', 'figure'),
    Input('countries', 'value'),
    Input('change_map', 'value'),
)
def ed_lays_map(countries, change_map):
    if change_map == False:
        fig = map("HD.HCI.LAYS", "Learning-adjusted years of schooling", db = 63)
    else:
        fig = hist("HD.HCI.LAYS", countries, "Learning-adjusted years of schooling", db = 63)
    return fig

@callback(
    Output('ed_scatter', 'figure'),
    Input('countries', 'value'),
)
def ed_lays_scatter(countries):
    fig = wb_scatter("SE.XPD.TOTL.GD.ZS", "HD.HCI.LAYS", countries, "Learning-adjusted education years vs Gov't expenditure in education", "Learning-adjusted education years", "Gov't expenditure in education (% of GDP)", mrv = 1, x_db = 2, y_db = 63)
    return fig

@callback(
    Output('sanitation-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_sanitation', 'value'),
)
def sanitation(countries, change_sanitation):
    if change_sanitation == False:
        fig = world_bank_plot(countries, "SH.STA.SMSS.ZS", "Access to safely-managed sanitation services (% of population)<br>", "% of population")
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SH.STA.SMSS.ZS", countries, "Access to safely managed sanitation services vs GDP per capita", "% of population with access to sanitation", "GDP per capita, PPP")
    return fig

@indicator_row("sanitation")
@callback(
    Output('sanitation_ind_20', 'figure'),
    Output('sanitation_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_sanitation(countries):
    fig_20 = indicator_plot(countries, "SH.STA.SMSS.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "SH.STA.SMSS.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")
    return fig_20, fig_10

@callback(
    Output('electricity-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_elec', 'value'),
)
def electricity(countries, change_elec):
    if change_elec == False:
        fig = world_bank_plot(countries, "EG.ELC.ACCS.ZS", "Access to electricity (% of population)", "% of population")
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "EG.ELC.ACCS.ZS", countries, "Access to electricity vs GDP per capita", "% of population with access to electricity", "GDP per capita, PPP")
    return fig

@indicator_row("elec")
@callback(
    Output('elec_ind_20', 'figure'),
    Output('elec_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_electricity(countries):
    fig_20 = indicator_plot(countries, "EG.ELC.ACCS.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "EG.ELC.ACCS.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")
    return fig_20, fig_10

@callback(
    Output('population-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_pop_graphic', 'value'),
    Input('log_pop', 'value'),
)
def pop(countries, change_pop_graphic, log_pop):
    if change_pop_graphic == True:
        fig = map("SP.POP.TOTL", "Population, total", log = bool(log_pop))
    else:
        fig = world_bank_plot(countries, "SP.POP.TOTL", "Population, total", "Population, total", log = bool(log_pop))
    return fig

@indicator_row("pop")
@callback(
    Output('pop_ind_20', 'figure'),
    Output('pop_ind_10', 'figure'),
    Output('pop_ind_05', 'figure'),
    Input('countries', 'value'),
)
def indicator_population(countries):
    fig_20 = indicator_plot(countries, "SP.POP.TOTL", diff = 20, title = "Change in last 20 years", pct = True, suffix="%")
    fig_10 = indicator_plot(countries, "SP.POP.TOTL", diff = 10, title = "Change in last 10 years", pct = True, suffix="%")
    fig_05 = indicator_plot(countries, "SP.POP.TOTL", diff = 5, title = "Change in last 5 years", pct = True, suffix="%")
    return fig_20, fig_10, fig_05

@callback(
    Output('fertility-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_fert', 'value'),
)
def fertility(countries, change_fert):
    if change_fert == "Trend":
        fig = world_bank_plot(countries, "SP.DYN.TFRT.IN", "Fertility rate (births per woman)", "Fertility rate")
    elif change_fert == "Histogram":
        fig = hist("SP.DYN.TFRT.IN", countries, "Fertility rate (births per woman)")
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SP.DYN.TFRT.IN", countries, "Fertility rate (births per woman) vs GDP per capita", "Fertility rate", "GDP per capita, PPP")
    return fig

@indicator_row("fert")
@callback(
    Output('fert_ind_20', 'figure'),
    Output('fert_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_fertility(countries):
    fig_20 = indicator_plot(countries, "SP.DYN.TFRT.IN", diff = 20, title = "Change in last 20 years", suffix = " births/woman")
    fig_10 = indicator_plot(countries, "SP.DYN.TFRT.IN", diff = 10, title = "Change in last 10 years", suffix = " births/woman")
    return fig_20, fig_10

@callback(
    Output('depend-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_depend', 'value'),
)
def dependency(countries, change_depend):
    if change_depend == "Trend":
        fig = world_bank_plot(countries, "SP.POP.DPND.OL", "Old dependents (64+) per 100 working people", "Dependency ratio, old")
    elif change_depend == "Histogram":
        fig = hist("SP.POP.DPND.OL", countries, "Old dependents (64+) per 100 working people")
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SP.POP.DPND.OL", countries, "Dependency ratio (old) vs GDP per capita", "Dependency ratio per 100 working-age people", "GDP per capita, PPP")
    return fig

@indicator_row("depend")
@callback(
    Output('depend_ind_20', 'figure'),
    Output('depend_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_dependency(countries):
    fig_20 = indicator_plot(countries, "SP.POP.DPND.OL", diff = 20, title = "Change in last 20 years", suffix = " per 100 workers")
    fig_10 = indicator_plot(countries, "SP.POP.DPND.OL", diff = 10, title = "Change in last 10 years", suffix = " per 100 workers")
    return fig_20, fig_10

@callback(
    Output('wmn_index_map', 'figure'),
    Input('countries', 'value'),
    Input('change_wmn_index', 'value'),
)
def wmn_index(countries, change_wmn_index):
    if change_wmn_index == "Map":
        fig = map("GD_WBL_OVL_LAW", "Women Business and the Law Legal Framework Index Score (0-100)")
    elif change_wmn_index == "Histogram":
        fig = hist("GD_WBL_OVL_LAW", countries, "Women Business and the Law Legal Framework Index Score (0-100)")
    else:
        fig = wbl_bars(countries)
    return fig

@callback(
    Output('wbl_table', 'children'),
    Input('countries', 'value'),
)
def wmn_index_table(countries):
    return wbl_table(countries)

@callback(
    Output('govt_women-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_govt', 'value'),
)
def women_gvt(countries, change_govt):
    if change_govt == False:
        fig = world_bank_plot(countries, "SG.GEN.PARL.ZS", "% of women in national parliament", "% of women in national parliament")
    else:
        fig = hist("SG.GEN.PARL.ZS", countries, "% of women in national parliament")
    return fig

@indicator_row("gvt_wmn")
@callback(
    Output('gvt_wmn_ind_20', 'figure'),
    Output('gvt_wmn_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_women_gvt(countries):
    fig_20 = indicator_plot(countries, "SG.GEN.PARL.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "SG.GEN.PARL.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")
    return fig_20, fig_10

@callback(
    Output('wmn_salary-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_wmn_salary', 'value'),
)
def women_salary(countries, change_wmn_salary):
    if change_wmn_salary == False:
        fig = world_bank_plot(countries, "SL.EMP.WORK.FE.ZS", "% of female employment that earns salary/wage (ILO estimate)", "% of female employment", db = 14)
    else:
        fig = hist("SL.EMP.WORK.FE.ZS", countries, "% of female employment earning salary/wage (ILO estimate)", db = 14)
    return fig

@indicator_row("wmn_salary")
@callback(
    Output('wmn_salary_ind_20', 'figure'),
    Output('wmn_salary_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_women_salary(countries):
    fig_20 = indicator_plot(countries, "SL.EMP.WORK.FE.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts", db = 14)
    fig_10 = indicator_plot(countries, "SL.EMP.WORK.FE.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts", db = 14)
    return fig_20, fig_10
@callback(
    Output('wgi_graphic', 'figure'),
    Output('wgi_table', 'children'),
    Input('countries', 'value'),
    Input('wgi_years', 'value'),
    Input('wgi_ci', 'value'),
)
def governance(countries, years, show_ci):
    return wgi_bars(countries, years, show_ci = bool(show_ci)), wgi_table(countries, years)
