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
import world_trade_data as wits
import data_cache
from plotting import wb_scatter, hist, world_bank_plot, abs_change, abs_change_scatter, map, indicator_plot, indicator_header, indicator_extra, indicator_row, log_toggle, controls_row


dash.register_page(__name__, title = "Economy", name = "Economy")

if pycountry.countries.get(alpha_3="WLD") is None:
    pycountry.countries.add_entry(alpha_2="WD", alpha_3="WLD", name="World", numeric="926")
countries_list = [country.name for country in list(pycountry.countries)]
countries_list_no_wld = [country.name for country in list(pycountry.countries) if country.name != "World"]

layout = html.Div([
    html.Div([
        html.Div(dcc.Link("Health", href="/", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Economy", href = dash.page_registry['pages.economy']['path'], style={"text-decoration" : "none", "color" : "white"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%", "background-color" : "orange"}),
        html.Div(dcc.Link("Social", href= "/social", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Environment", href="/environment", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
    ], style = {"width" : "100%", "display" : "flex", "flex_direction" : "row", "height" : "25%"}),
    html.Br(),
    html.Br(),
    html.H1("GDP, productivity, inflation, and unemployment", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='gdp_per_capita_graphic'),
                controls_row(dcc.RadioItems(id = "change_gdp", options=['Trend','Histogram', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True), log_toggle("log_gdp")),
              indicator_header("gdp"),
              html.Div([
                html.Div(dcc.Graph(id = "gdp_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "gdp_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "gdp_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("gdp")
                ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div([dcc.Graph(id='productivity_graphic'),
                controls_row(dcc.RadioItems(id = "change_prod", options=['Trend', 'Histogram', "Map", "Scatterplot"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True), log_toggle("log_prod")),
              indicator_header("prod"),
              html.Div([
                html.Div(dcc.Graph(id = "prod_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "prod_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "prod_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("prod")
                ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "inflation-graphic"),
                        indicator_header("inf", group="inf+unp"),
                        html.Div([
                        html.Div(dcc.Graph(id = "inf_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "inf_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("inf")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "unemployment-graphic"),
                    indicator_header("unp", group="inf+unp"),
                    html.Div([
                        html.Div(dcc.Graph(id = "unp_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "unp_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("unp")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                    type = "cube"
    ),
    html.Br(),
    html.H1("Finance and Trade", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='real_interest_graphic'), log_toggle("log_real"),
              indicator_header("real"),
              html.Div([
                html.Div(dcc.Graph(id = "real_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "real_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "real_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("real")
                ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div([dcc.Graph(id='bond_graphic'),
              dcc.RadioItems(id = "change_bond", options=['Trend', 'Histogram', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
              html.Div(["Source: ", html.A("OECD", href = "https://www.oecd.org/en/data/indicators/long-term-interest-rates.html"),
                        " long-term interest rates (10-year government bonds); economies outside the OECD dataset from the ",
                        html.A("IMF", href = "https://data.imf.org/"), " (Monetary and Financial Statistics, government bond yield). Brazil: ",
                        html.A("Tesouro Nacional", href = "https://www.tesourotransparente.gov.br/ckan/dataset/taxas-dos-titulos-ofertados-pelo-tesouro-direto"),
                        " (fixed-rate NTN-F closest to 10 years), as the OECD series for Brazil is an administered lending rate."],
                       style = {"font-family" : "Verdana, Arial", "font-size" : "0.75rem", "color" : "gray", "margin" : "0.25rem 0.5rem"}),
              indicator_header("bond"),
              html.Div([
                html.Div(dcc.Graph(id = "bond_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "bond_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "bond_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("bond")
                ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div([dcc.Graph(id='gov_exp_graphic'),
              dcc.RadioItems(id = "change_gov_exp", options=['Trend', 'Histogram', "Map", "Scatterplot"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
              html.Div(["Source: ", html.A("IMF World Economic Outlook", href = "https://data.imf.org/en/datasets/IMF.RES:WEO"),
                        " (general government total expenditure: central, state and local government and social security funds). "
                        "IMF projections are left out: each country's series ends at its latest year of actual data."],
                       style = {"font-family" : "Verdana, Arial", "font-size" : "0.75rem", "color" : "gray", "margin" : "0.25rem 0.5rem"}),
              indicator_header("gov_exp"),
              html.Div([
                html.Div(dcc.Graph(id = "gov_exp_ind_10a"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "gov_exp_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "gov_exp_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("gov_exp")
                ],
                style = {'border' : '1px solid black'}),
                type= "cube"
        ),
    html.Br(),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "debt-graphic"),
                        dcc.RadioItems(id = "change_debt", options=['Trend', "Map", "Histogram"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                        indicator_header("debt", group="debt+bop"),
                        html.Div([
                        html.Div(dcc.Graph(id = "debt_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "debt_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("debt")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "bop-graphic"),
                      controls_row(dcc.RadioItems(id = "change_bop", options=['Trend', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True), log_toggle("log_bop")),
                    indicator_header("bop", group="debt+bop"),
                    html.Div([
                        html.Div(dcc.Graph(id = "bop_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "bop_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("bop")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
            type = "cube"),
    html.Br(),
    html.H1("Socioeconomic indicators", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div(
            [html.Div([dcc.Graph(id = "gini-graphic"),
                       dcc.RadioItems(id = "change_gini", options=['Trend', "Map", "Histogram", "Scatterplot"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                        indicator_header("gini", group="gini+pov"),
                        html.Div([
                        html.Div(dcc.Graph(id = "gini_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "gini_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("gini")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
                ),
            html.Div([dcc.Graph(id = "pov-graphic"),
                      dcc.RadioItems(id = "change_pov", options=['Trend', "Histogram", "Scatterplot"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                    indicator_header("pov", group="gini+pov"),
                    html.Div([
                        html.Div(dcc.Graph(id = "pov_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                        html.Div(dcc.Graph(id = "pov_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("pov")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
            type = "cube"),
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
    Output('gdp_per_capita_graphic', 'figure'),
    Input('countries', 'value'),
    Input("change_gdp", "value"),
    Input('log_gdp', 'value'),
)
def gdp_per_capita(countries, change_gdp, log_gdp):
    if change_gdp == "Trend":
        fig = world_bank_plot(countries, "NY.GDP.PCAP.PP.KD", "GDP per capita, PPP adjusted, in 2021 international $", "GDP per capita", log = bool(log_gdp))
    elif change_gdp == "Histogram":
        fig = hist("NY.GDP.PCAP.PP.KD", countries, "Distribution of GDP per capita", series_name="GDP per capita (2021 int. $)", log_x = bool(log_gdp))
    elif change_gdp == "Map":
        fig = map("NY.GDP.PCAP.PP.KD", "GDP per capita, PPP adjusted across the world (2021 international $)", log = bool(log_gdp))
    return fig

@indicator_row("gdp")
@callback(
    Output('gdp_ind_20', 'figure'),
    Output('gdp_ind_10', 'figure'),
    Output("gdp_ind_05", 'figure'),
    Input('countries', 'value'),
)
def indicator_gdp(countries):
    fig_20 = indicator_plot(countries, "NY.GDP.PCAP.PP.KD", diff = 20, title = "Change in last 20 years", pct = True, suffix = "%")
    fig_10 = indicator_plot(countries, "NY.GDP.PCAP.PP.KD", diff = 10, title = "Change in last 10 years", pct = True, suffix = "%")
    fig_05 = indicator_plot(countries, "NY.GDP.PCAP.PP.KD", diff = 5, title = "Change in last 5 years", pct = True, suffix = "%")
    return fig_20, fig_10, fig_05


PRODUCTIVITY = "SL.GDP.PCAP.EM.KD"

@callback(
    Output('productivity_graphic', 'figure'),
    Input('countries', 'value'),
    Input("change_prod", "value"),
    Input('log_prod', 'value'),
)
def productivity(countries, change_prod, log_prod):
    if change_prod == "Trend":
        fig = world_bank_plot(countries, PRODUCTIVITY, "Labour productivity: GDP per person employed (2021 PPP $)", "GDP per person employed", log = bool(log_prod))
    elif change_prod == "Histogram":
        fig = hist(PRODUCTIVITY, countries, "Distribution of GDP per person employed", series_name="GDP per person employed (2021 PPP $)", log_x = bool(log_prod))
    elif change_prod == "Map":
        fig = map(PRODUCTIVITY, "GDP per person employed across the world (2021 PPP $)", log = bool(log_prod))
    elif change_prod == "Scatterplot":
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", PRODUCTIVITY, countries, "GDP per capita vs GDP per person employed", "GDP per person employed (2021 PPP $)", "GDP per capita, PPP adjusted")
    return fig

@indicator_row("prod")
@callback(
    Output('prod_ind_20', 'figure'),
    Output('prod_ind_10', 'figure'),
    Output("prod_ind_05", 'figure'),
    Input('countries', 'value'),
)
def indicator_productivity(countries):
    fig_20 = indicator_plot(countries, PRODUCTIVITY, diff = 20, title = "Change in last 20 years", pct = True, suffix = "%")
    fig_10 = indicator_plot(countries, PRODUCTIVITY, diff = 10, title = "Change in last 10 years", pct = True, suffix = "%")
    fig_05 = indicator_plot(countries, PRODUCTIVITY, diff = 5, title = "Change in last 5 years", pct = True, suffix = "%")
    return fig_20, fig_10, fig_05


@callback(
    Output('inflation-graphic', 'figure'),
    Input('countries', 'value'),
)
def inflation(countries):
    fig = world_bank_plot(countries, "FP.CPI.TOTL.ZG", "Inflation (CPI)", "Annual inflation (%)")
    return fig

@indicator_row("inf")
@callback(
    Output('inf_ind_20', 'figure'),
    Output('inf_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_inflation(countries):
    fig_20 = indicator_plot(countries, "FP.CPI.TOTL.ZG", diff = 20 , title = "Average 20 years", avg= True, suffix = "%/yr", geometric = True)
    fig_10 = indicator_plot(countries, "FP.CPI.TOTL.ZG", diff = 10, title = "Average 10 years", avg = True, suffix = "%/yr", geometric = True)
    return fig_20, fig_10

@callback(
    Output('unemployment-graphic', 'figure'),
    Input('countries', 'value'),
)
def unemployment(countries):
    fig = world_bank_plot(countries, "SL.UEM.TOTL.ZS", "Unemployment (% of labour force)", "Unemployment (%)")
    return fig

@indicator_row("unp")
@callback(
    Output('unp_ind_20', 'figure'),
    Output('unp_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_unemployment(countries):
    fig_20 = indicator_plot(countries, "SL.UEM.TOTL.ZS", diff = 20, title = "Average last 20 years", avg=True, suffix = "%")
    fig_10 = indicator_plot(countries, "SL.UEM.TOTL.ZS", diff = 10, title = "Average last 10 years", avg=True, suffix = "%")
    return fig_20, fig_10

@callback(
    Output('real_interest_graphic', 'figure'),
    Input('countries', 'value'),
    Input('log_real', 'value'),
)
def exchange_rate(countries, log_real):
    fig = world_bank_plot(countries, "PA.NUS.FCRF", "Official exchange rate (LCU per US$, period average)", "Local currency per US$, yearly average", log = bool(log_real))
    return fig

@indicator_row("real")
@callback(
    Output('real_ind_20', 'figure'),
    Output('real_ind_10', 'figure'),
    Output("real_ind_05", 'figure'),
    Input('countries', 'value'),
)
def indicator_exchange_rate(countries):
    fig_20 = indicator_plot(countries, "PA.NUS.FCRF", diff = 20, title = "Change in last 20 years", pct = True, suffix = "%")
    fig_10 = indicator_plot(countries, "PA.NUS.FCRF", diff = 10, title = "Change in last 10 years", pct = True, suffix = "%")
    fig_05 = indicator_plot(countries, "PA.NUS.FCRF", diff = 5, title = "Change in last 5 years", pct = True, suffix = "%")
    return fig_20, fig_10, fig_05

# Not published by the World Bank: OECD + IMF, assembled in data_cache.py
EXT_DB = data_cache.EXTERNAL_DB   # series not published by the World Bank (see data_cache.EXTERNAL_SERIES)
BOND_YIELD = "GOV.BOND.YLD.LT"

@callback(
    Output('bond_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_bond', 'value'),
)
def bond_yield(countries, change_bond):
    if change_bond == "Trend":
        fig = world_bank_plot(countries, BOND_YIELD, "Long-term government bond yield (%, yearly average)", "Yield (% per year)", db = EXT_DB)
    elif change_bond == "Histogram":
        fig = hist(BOND_YIELD, countries, "Distribution of long-term government bond yields", series_name="Bond yield (%)", db = EXT_DB)
    elif change_bond == "Map":
        fig = map(BOND_YIELD, "Long-term government bond yields across the world (%)", db = EXT_DB)
    return fig

@indicator_row("bond")
@callback(
    Output('bond_ind_20', 'figure'),
    Output('bond_ind_10', 'figure'),
    Output("bond_ind_05", 'figure'),
    Input('countries', 'value'),
)
def indicator_bond_yield(countries):
    fig_20 = indicator_plot(countries, BOND_YIELD, diff = 20, title = "Average last 20 years", avg = True, suffix = "%", db = EXT_DB)
    fig_10 = indicator_plot(countries, BOND_YIELD, diff = 10, title = "Average last 10 years", avg = True, suffix = "%", db = EXT_DB)
    fig_05 = indicator_plot(countries, BOND_YIELD, diff = 5, title = "Change in last 5 years", suffix = " % pts", db = EXT_DB)
    return fig_20, fig_10, fig_05

# IMF World Economic Outlook, assembled in data_cache.py (projections removed)
GOV_EXP = "GOV.EXP.GDP"

@callback(
    Output('gov_exp_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_gov_exp', 'value'),
)
def government_expenditure(countries, change_gov_exp):
    if change_gov_exp == "Trend":
        fig = world_bank_plot(countries, GOV_EXP, "Government expenditure (% of GDP)", "% of GDP", db = EXT_DB)
    elif change_gov_exp == "Histogram":
        fig = hist(GOV_EXP, countries, "Distribution of government expenditure (% of GDP)", series_name="Government expenditure (% of GDP)", db = EXT_DB)
    elif change_gov_exp == "Map":
        fig = map(GOV_EXP, "Government expenditure across the world (% of GDP)", db = EXT_DB)
    elif change_gov_exp == "Scatterplot":
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", GOV_EXP, countries, "GDP per capita vs government expenditure", "Government expenditure (% of GDP)", "GDP per capita, PPP adjusted", y_db = EXT_DB)
    return fig

@indicator_row("gov_exp")
@callback(
    Output('gov_exp_ind_10a', 'figure'),
    Output('gov_exp_ind_20', 'figure'),
    Output('gov_exp_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_government_expenditure(countries):
    fig_avg = indicator_plot(countries, GOV_EXP, diff = 10, title = "Average last 10 years", avg = True, suffix = "% of GDP", db = EXT_DB)
    fig_20 = indicator_plot(countries, GOV_EXP, diff = 20, title = "Change in last 20 years", suffix = " % pts", db = EXT_DB)
    fig_10 = indicator_plot(countries, GOV_EXP, diff = 10, title = "Change in last 10 years", suffix = " % pts", db = EXT_DB)
    return fig_avg, fig_20, fig_10

@callback(
    Output('debt-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_debt', 'value'),
)
def debt(countries, change_debt):
    if change_debt == "Trend":
        fig = world_bank_plot(countries, "GC.DOD.TOTL.GD.ZS", "Government debt (as % of GDP)", "% of GDP")
    elif change_debt == "Histogram":
        fig = hist("GC.DOD.TOTL.GD.ZS", countries, "Government debt (as % of GDP)")
    elif change_debt == "Map":
        fig = map("GC.DOD.TOTL.GD.ZS", "Government debt (as % of GDP) across the world")
    return fig

@indicator_row("debt")
@callback(
    Output('debt_ind_20', 'figure'),
    Output('debt_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_debt(countries):
    fig_20 = indicator_plot(countries, "GC.DOD.TOTL.GD.ZS", suffix = "% pts", diff = 20, title = "Change in last 20 years")
    fig_10 = indicator_plot(countries, "GC.DOD.TOTL.GD.ZS", suffix = "% pts", diff = 10, title = "Change in last 10 years")
    return fig_20, fig_10

@callback(
    Output('bop-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_bop', 'value'),
    Input('log_bop', 'value'),
)
def bop(countries, change_bop, log_bop):
    if change_bop == "Trend":
        fig = world_bank_plot(countries, "BN.CAB.XOKA.CD", "Current account balance (BoP, current US$)", "$", h_line=0, log = bool(log_bop))
    elif change_bop == "Map":
        fig = map("BN.CAB.XOKA.CD", "Current account balance (BoP, current US$) across the world", log = bool(log_bop))
    return fig

@indicator_row("bop")
@callback(
    Output('bop_ind_20', 'figure'),
    Output('bop_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_bop(countries):
    fig_20 = indicator_plot(countries, "BN.CAB.XOKA.CD", suffix = " bn US$", scale = 1e9, diff = 20, title = "Change in last 20 years")
    fig_10 = indicator_plot(countries, "BN.CAB.XOKA.CD", suffix = " bn US$", scale = 1e9, diff = 10, title = "Change in last 10 years")
    return fig_20, fig_10


@callback(
    Output('gini-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_gini', 'value'),
)
def gini(countries, change_gini):
    if change_gini == "Trend":
        fig = world_bank_plot(countries, "SI.POV.GINI", "Income inequality (Gini index)", "Gini coefficient")
    elif change_gini == "Histogram":
        fig = hist("SI.POV.GINI", countries, "Distribution of income inequality (Gini index)", mrv = 2, bins = 10)
    elif change_gini == "Map":
        fig = map("SI.POV.GINI", "Gini index across the world", mrv = 2)
    elif change_gini == "Scatterplot":
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SI.POV.GINI", countries, "GDP per capita vs Gini index", "Gini index", "GDP per capita, PPP adjusted")
    return fig

@indicator_row("gini")
@callback(
    Output('gini_ind_20', 'figure'),
    Output('gini_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_gini(countries):
    fig_20 = indicator_plot(countries, "SI.POV.GINI", diff = 20, suffix = "%", title = "Change in last 20 years", pct = True)
    fig_10 = indicator_plot(countries, "SI.POV.GINI", diff = 10, suffix = "%", title = "Change in last 10 years", pct = True)
    return fig_20, fig_10

@callback(
    Output('pov-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_pov', 'value'),
)
def pov_headcount(countries, change_pov):
    if change_pov == "Trend":
        fig = world_bank_plot(countries, "SI.POV.UMIC", "Poverty headcount ratio at $8.30 a day (2021 PPP) (% of population)", "% of population")
    elif change_pov == "Histogram":
        fig = hist("SI.POV.UMIC", countries, "Poverty headcount ratio at $8.30 a day (2021 PPP) (% of population)", mrv = 2, bins = 15)
    elif change_pov == "Scatterplot":
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SI.POV.UMIC", countries, "GDP per capita vs poverty headcount ratio (% of population)", "% of population on less than $8.30 a day (2021 PPP)", "GDP per capita, PPP adjusted")
    return fig

@indicator_row("pov")
@callback(
    Output('pov_ind_20', 'figure'),
    Output('pov_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_pov(countries):
    fig_20 = indicator_plot(countries, "SI.POV.UMIC", diff = 20, suffix = "%", title = "Change in last 20 years", pct = True)
    fig_10 = indicator_plot(countries, "SI.POV.UMIC", diff = 10, suffix = "%", title = "Change in last 10 years", pct = True)
    return fig_20, fig_10
