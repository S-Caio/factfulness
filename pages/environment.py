import dash
from dash import Dash, dcc, html, Input, Output, callback
import numpy as np
from scipy.stats import gmean
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import wbgapi as wb
import plotly.express as px 
import plotly.graph_objects as go
import pycountry
import math
import dash_daq as daq
from datetime import datetime
from plotly.subplots import make_subplots
from plotting import wb_scatter, hist, world_bank_plot, abs_change, abs_change_scatter, map, indicator_plot, indicator_header, indicator_extra, indicator_row, log_toggle, controls_row


dash.register_page(__name__, title = "Environment", name = "Environment")

if pycountry.countries.get(alpha_3="WLD") is None:
    pycountry.countries.add_entry(alpha_2="WD", alpha_3="WLD", name="World", numeric="926")
countries_list = [country.name for country in list(pycountry.countries)]
countries_list_no_wld = [country.name for country in list(pycountry.countries) if country.name != "World"]


layout = html.Div([
    html.Div([
        html.Div(dcc.Link("Health", href="/", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Economy", href = dash.page_registry['pages.economy']['path'], style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Social", href= "/social", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Environment", href="/environment", style={"text-decoration" : "none", "color": "white"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%", "background-color" : "orange"}),
    ], style = {"width" : "100%", "display" : "flex", "flex_direction" : "row", "height" : "25%"}),
    html.Br(),
    html.Br(),
    html.H1("Climate change", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    html.H3("Gross CO2 emissions", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='co2_gross'),
                  controls_row(dcc.RadioItems(id = "change_co2", options=['Trend','Histogram', "Map", "Scatterplot"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True), log_toggle("log_co2")),
                  indicator_header("co2"),
                  html.Div([
                        html.Div(dcc.Graph(id = "co2_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "co2_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "co2_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("co2")
        ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    html.H3("Per capita CO2 emissions", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='co2_per_capita_gross'),
                  controls_row(dcc.RadioItems(id = "change_co2_per_capita", options=['Trend','Histogram', "Map", "Scatterplot"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True), log_toggle("log_co2_pc")),
                  indicator_header("co2_per_capita"),
                  html.Div([
                        html.Div(dcc.Graph(id = "co2_per_capita_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "co2_per_capita_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "co2_per_capita_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("co2_per_capita")
        ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    html.H3("Other climate change metrics", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "methane_graphic"),
                      daq.ToggleSwitch(id = "change_methane", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}), log_toggle("log_methane"),
                    indicator_header("methane", group="methane+renewable"),
                    html.Div([
                        html.Div(dcc.Graph(id = "methane_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "methane_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("methane")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box', 'margin-right' : '1%'}),
            html.Div([dcc.Graph(id = "renewable_graphic"),
                       daq.ToggleSwitch(id = "change_renewable", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
                        indicator_header("renewable", group="methane+renewable"),
                        html.Div([
                        html.Div(dcc.Graph(id = "renewable_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "renewable_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("renewable")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'}
                ),]),
                    type = "cube"
    ),
    html.H1("Other environmental metrics", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='forest_area_graphic'),
                  dcc.RadioItems(id = "change_forest", options=['Trend', 'Map','Histogram'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                  indicator_header("forest"),
                  html.Div([
                        html.Div(dcc.Graph(id = "forest_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "forest_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "forest_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("forest")
        ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "air_pol_graphic"),
                        dcc.RadioItems(id = "change_air", options=['Trend', 'Map','Histogram'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                        indicator_header("air_pol", group="air_pol+protected"),
                        html.Div([
                        html.Div(dcc.Graph(id = "air_pol_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "air_pol_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("air_pol")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "protected_graphic"),
                      dcc.RadioItems(id = "change_protected", options=['Trend', 'Map','Histogram'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                    indicator_header("protected", group="air_pol+protected"),
                    html.Div([
                        html.Div(dcc.Graph(id = "protected_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "protected_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("protected")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                    type = "cube"
    ),
    # html.Br(),
    # html.H1("Demographics", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    # dcc.Loading(
    #     html.Div([dcc.Graph(id='population-graphic'),
    #               daq.ToggleSwitch(id = "change_pop_graphic", value = False, label = "Trend | Map", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
    #               html.Div([
    #                     html.Div(dcc.Graph(id = "pop_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "pop_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "pop_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})
    #     ],
    #             style = {'border' : '1px solid black'}),
    #             type= "cube"
    #     ),
    # html.Br(),
    # dcc.Loading(
    #     html.Div(
    #         [html.Div([dcc.Graph(id = "fertility-graphic"),
    #                    dcc.RadioItems(id = "change_fert", options=['Trend', 'Histogram','Scatterplot'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
    #                     html.Div([
    #                     html.Div(dcc.Graph(id = "fert_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "fert_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
    #             ),
    #         html.Div([dcc.Graph(id = "depend-graphic"),
    #                  dcc.RadioItems(id = "change_depend", options=['Trend', 'Histogram','Scatterplot'], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
    #                 html.Div([
    #                     html.Div(dcc.Graph(id = "depend_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "depend_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
    #                 type = "cube"
    # ),
    # html.Br(),
    # html.H1("Access to services", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    # dcc.Loading(
    #     html.Div(
    #         [html.Div([dcc.Graph(id = "sanitation-graphic"),
    #                    daq.ToggleSwitch(id = "change_sanitation", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
    #                     html.Div([
    #                     html.Div(dcc.Graph(id = "sanitation_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "sanitation_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
    #             ),
    #         html.Div([dcc.Graph(id = "electricity-graphic"),
    #                   daq.ToggleSwitch(id = "change_elec", value = False, label = "Trend | Scatterplot", labelPosition = "top", style = {"font-family" : "Verdana, Arial"}),
    #                 html.Div([
    #                     html.Div(dcc.Graph(id = "elec_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                     html.Div(dcc.Graph(id = "elec_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
    #                 ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"})], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
    #                 type = "cube"
    # ),
])

@callback(
    Output('co2_gross', 'figure'),
    Input('countries', 'value'),
    Input('change_co2', 'value'),
    Input('log_co2', 'value'),
)
def co2_gross_plot(countries, change_co2, log_co2):
    if change_co2 == "Trend":
        fig = world_bank_plot(countries, "EN.GHG.CO2.MT.CE.AR5", "CO2 emissions (Mt CO2e)", "Mt of CO2e emitted", log = bool(log_co2))
    elif change_co2 == "Histogram":
        fig = hist("EN.GHG.CO2.MT.CE.AR5", countries, "CO2 emissions (Mt CO2e)", series_name="CO2 emissions (Mt CO2e)", log_x = bool(log_co2))
    elif change_co2 == "Map":
        fig = map("EN.GHG.CO2.MT.CE.AR5", "CO2 emissions (Mt CO2e)", log = bool(log_co2))
    else:
        fig = wb_scatter("NY.GDP.MKTP.CD", "EN.GHG.CO2.MT.CE.AR5", countries, "CO2 emissions vs GDP (current US$)", "CO2 emissions (Mt CO2e) (log scale)", "GDP (current US$) (log scale)", log_x=True, log_y=True)
    return fig

@indicator_row("co2")
@callback(
    Output('co2_ind_20', 'figure'),
    Output('co2_ind_10', 'figure'),
    Output('co2_ind_05', 'figure'),
    Input('countries', 'value'),
)
def indicator_co2_gross(countries):
    fig_20 = indicator_plot(countries, "EN.GHG.CO2.MT.CE.AR5", diff = 20, title = "Change in last 20 years", suffix = "%", pct = True)
    fig_10 = indicator_plot(countries, "EN.GHG.CO2.MT.CE.AR5", diff = 10, title = "Change in last 10 years", suffix = "%", pct = True)
    fig_05 = indicator_plot(countries, "EN.GHG.CO2.MT.CE.AR5", diff = 5, title = "Change in last 5 years", suffix = "%", pct = True)

    return fig_20, fig_10, fig_05

@callback(
    Output('co2_per_capita_gross', 'figure'),
    Input('countries', 'value'),
    Input('change_co2_per_capita', 'value'),
    Input('log_co2_pc', 'value'),
)
def co2_pc(countries, change_co2, log_co2_pc):
    if change_co2 == "Trend":
        fig = world_bank_plot(countries, "EN.GHG.CO2.PC.CE.AR5", "CO2 emissions (metric tons CO2e per capita)", "Metric tons of CO2e emitted per capita", log = bool(log_co2_pc))
    elif change_co2 == "Histogram":
        fig = hist("EN.GHG.CO2.PC.CE.AR5", countries, "CO2 emissions (metric tons CO2e per capita)", series_name="CO2e per capita (t)", log_x = bool(log_co2_pc))
    elif change_co2 == "Map":
        fig = map("EN.GHG.CO2.PC.CE.AR5", "CO2 emissions (metric tons CO2e per capita)", log = bool(log_co2_pc))
    else:
        fig = wb_scatter("NY.GDP.PCAP.CD", "EN.GHG.CO2.PC.CE.AR5", countries, "CO2 emissions per capita vs GDP per capita (current US$)", "CO2 emissions (metric tons CO2e per capita)", "GDP per capita (current US$) (log scale)", log_x=True)
    return fig

@indicator_row("co2_per_capita")
@callback(
    Output('co2_per_capita_ind_20', 'figure'),
    Output('co2_per_capita_ind_10', 'figure'),
    Output('co2_per_capita_ind_05', 'figure'),
    Input('countries', 'value'),
)
def indicator_co2_pc(countries):
    fig_20 = indicator_plot(countries, "EN.GHG.CO2.PC.CE.AR5", diff = 20, title = "Change in last 20 years", suffix = "%", pct = True)
    fig_10 = indicator_plot(countries, "EN.GHG.CO2.PC.CE.AR5", diff = 10, title = "Change in last 10 years", suffix = "%", pct = True)
    fig_05 = indicator_plot(countries, "EN.GHG.CO2.PC.CE.AR5", diff = 5, title = "Change in last 5 years", suffix = "%", pct = True)

    return fig_20, fig_10, fig_05

@callback(
    Output('renewable_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_renewable', 'value'),
)
def renewable_energy(countries, change_renewable):
    if change_renewable == False:
        fig = world_bank_plot(countries, "EG.ELC.RNEW.ZS", "Renewable energy output (% of total electricity output)", "% of electricity from renewable sources")
    else:
        fig = wb_scatter("NY.GDP.MKTP.CD", "EG.ELC.RNEW.ZS", countries, "Renewable energy output (% of total electricity output) vs GDP (current US$)", "% of electricity", "GDP (current US$) (log scale)", log_x=True)
    return fig

@indicator_row("renewable")
@callback(
    Output('renewable_ind_20', 'figure'),
    Output('renewable_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_renewable(countries):
    fig_20 = indicator_plot(countries, "EG.ELC.RNEW.ZS", diff = 20, title = "Change in last 20 years", suffix = "%", pct = True)
    fig_10 = indicator_plot(countries, "EG.ELC.RNEW.ZS", diff = 10, title = "Change in last 10 years", suffix = "%", pct = True)

    return fig_20, fig_10

@callback(
    Output('methane_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_methane', 'value'),
    Input('log_methane', 'value'),
)
def methane(countries, change_methane, log_methane):
    if change_methane == False:
        fig = world_bank_plot(countries, "EN.GHG.CH4.MT.CE.AR5", "Methane emissions (Mt CO2e)", "Mt of CO2e", log = bool(log_methane))
    else:
        fig = wb_scatter("NY.GDP.MKTP.CD", "EN.GHG.CH4.MT.CE.AR5", countries, "Methane emissions (Mt CO2e) vs GDP (current US$)", "Methane (Mt CO2e)", "GDP (current US$) (log scale)", log_x=True)
    return fig

@indicator_row("methane")
@callback(
    Output('methane_ind_20', 'figure'),
    Output('methane_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_methane(countries):
    fig_20 = indicator_plot(countries, "EN.GHG.CH4.MT.CE.AR5", diff = 20, title = "Change in last 20 years", suffix = "%", pct = True)
    fig_10 = indicator_plot(countries, "EN.GHG.CH4.MT.CE.AR5", diff = 10, title = "Change in last 10 years", suffix = "%", pct = True)

    return fig_20, fig_10

@callback(
    Output('forest_area_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_forest', 'value'),
)
def forest_area(countries, change_forest):
    if change_forest == "Trend":
        fig = world_bank_plot(countries, "AG.LND.FRST.ZS", "Forest area (% of land area)", "% of land area")
    elif change_forest == "Histogram":
        fig = hist("AG.LND.FRST.ZS", countries, "Forest area (% of land area)")
    else:
        fig = map("AG.LND.FRST.ZS", "Forest area (% of land area)")
    return fig

@indicator_row("forest")
@callback(
    Output('forest_ind_20', 'figure'),
    Output('forest_ind_10', 'figure'),
    Output('forest_ind_05', 'figure'),
    Input('countries', 'value'),
)
def indicator_forest_pc(countries):
    fig_20 = indicator_plot(countries, "AG.LND.FRST.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "AG.LND.FRST.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")
    fig_05 = indicator_plot(countries, "AG.LND.FRST.ZS", diff = 5, title = "Change in last 5 years", suffix = "% pts")

    return fig_20, fig_10, fig_05

@callback(
    Output('air_pol_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_air', 'value'),
)
def air_pollution(countries, change_air):
    if change_air == "Trend":
        fig = world_bank_plot(countries, "EN.ATM.PM25.MC.ZS", "% of population exposed to air pollution above WHO guidelines", "% of population")
    elif change_air == "Histogram":
        fig = hist("EN.ATM.PM25.MC.ZS", countries, "% of population exposed to air pollution above WHO guidelines")
    else:
        fig = map("EN.ATM.PM25.MC.ZS",  "% of population exposed to air pollution above WHO guidelines")
    return fig

@indicator_row("air_pol")
@callback(
    Output('air_pol_ind_20', 'figure'),
    Output('air_pol_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_air_pollution(countries):
    fig_20 = indicator_plot(countries, "EN.ATM.PM25.MC.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries, "EN.ATM.PM25.MC.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")

    return fig_20, fig_10

@callback(
    Output('protected_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_protected', 'value'),
)
def protected_areas(countries, change_protected):
    if change_protected == "Trend":
        fig = world_bank_plot(countries, "ER.PTD.TOTL.ZS", "Protected land and water areas (% of total territorial area)", "% of total territorial area")
    elif change_protected == "Histogram":
        fig = hist("ER.PTD.TOTL.ZS", countries, "Protected land and water areas (% of total territorial area)")
    else:
        fig = map("ER.PTD.TOTL.ZS",  "Protected land and water areas (% of total territorial area)")
    return fig

@indicator_row("protected")
@callback(
    Output('protected_ind_20', 'figure'),
    Output('protected_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_protected_areas(countries):
    fig_20 = indicator_plot(countries, "ER.PTD.TOTL.ZS", diff = 20, title = "Change in last 20 years", suffix = "% pts")
    fig_10 = indicator_plot(countries,"ER.PTD.TOTL.ZS", diff = 10, title = "Change in last 10 years", suffix = "% pts")

    return fig_20, fig_10
