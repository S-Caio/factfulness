import dash
from dash import Dash, dcc, html, Input, Output, callback
import numpy as np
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
import dash_bootstrap_components as dbc
from plotting import wb_scatter, hist, world_bank_plot, abs_change, abs_change_scatter, map, indicator_plot, indicator_header, indicator_extra, indicator_row


dash.register_page(__name__, path = "/", title = "Health", name = "Health")

countries_list_no_wld = [country.name for country in list(pycountry.countries) if country.name != "World"]


layout = html.Div([
    html.Div([
        html.Div(dcc.Link("Health", href="/", style={"text-decoration" : "none", "color" : "white"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%", "background-color" : "orange"}),
        html.Div(dcc.Link("Economy", href = dash.page_registry['pages.economy']['path'], style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Social", href= "/social", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
        html.Div(dcc.Link("Environment", href="/environment", style={"text-decoration" : "none"}), style={"font-family" : "Verdana, Arial", "border" : "1px solid black", "width" : "25%", "text-align" : "center", "padding" : "1%"}),
    ], style = {"width" : "100%", "display" : "flex", "flex_direction" : "row", "height" : "25%"}),
    html.Br(),
    html.Br(),
    html.H1("Life expectancy", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
        html.Div([dcc.Graph(id='life-exp-graphic'),
                  dcc.RadioItems(id = "change_life_exp", options=['Trend','Histogram', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                indicator_header("life_exp"),
                html.Div([
                    html.Div(dcc.Graph(id = "life_exp_ind_20"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    html.Div(dcc.Graph(id = "life_exp_ind_10"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    html.Div(dcc.Graph(id = "life_exp_ind_05"), style= {'width' : '33.3%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                    ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("life_exp")
                    ],
                    style = {'border' : '1px solid black'}, ),
                    type = "cube"
    ),
    html.Br(),
    html.H1("Diet", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
    html.Div(
        [html.Div([dcc.Graph(id = "undernourishment-graphic"),
                    dcc.RadioItems(id = "change_under", options=['Trend','Histogram', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                    indicator_header("und_nour", group="und_nour+fat"),
                    html.Div([
                    html.Div(dcc.Graph(id = "und_nour_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    html.Div(dcc.Graph(id = "und_nour_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("und_nour")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}
            ),
        html.Div([dcc.Graph(id = "overweight-graphic"),
                  dcc.RadioItems(id = "change_overweight", options=['Trend','Histogram', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
                  indicator_header("fat", group="und_nour+fat"),
                  html.Div([
                    html.Div(dcc.Graph(id = "fat_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                    html.Div(dcc.Graph(id = "fat_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'})
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("fat")], style= {'width' : '49.5%', 'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box'})]),
                type = "cube"),
    html.Br(),
    html.H1("Other public health metrics", style = {"font-family" : "Verdana, Arial", "color" : "navy"}),
    dcc.Loading(
    html.Div([
            html.Div(
                html.Div(dcc.Graph(id = "measles-graphic")), style= {'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box', "grid-row" : "1 / 2"}
                    ),
            html.Div(
                html.Div(dcc.Graph(id = "dpt-graphic")), style= {'border' : '1px solid black', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box', "grid-row" : "2 / 3"}
                    ),
            html.Div([dcc.Graph(id='mortality_graphic'),
                      dcc.RadioItems(id = "change_mortality", options=['Trend','Histogram', "Map"], value = 'Trend', style = {"font-family" : "Verdana, Arial"}, inline = True),
              indicator_header("mort"),
              html.Div([
                html.Div(dcc.Graph(id = "mort_ind_20"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                html.Div(dcc.Graph(id = "mort_ind_10"), style= {'width' : '49.5%', 'display' : 'inline-block', 'margin-right' : '1%', 'box-sizing' : 'border-box'}),
                ], style= {"display" : "flex", "width" : "99%", "flex-direction" : "row"}), indicator_extra("mort")
                ],
                style = {'border' : '1px solid black', 'display' : 'inline-block', 'box-sizing' : 'border-box', "grid-row" : "1 / 3"}, )
            ], style = {"display" : "grid", "grid-template-columns": "repeat(2, 1fr)", "grid-template-rows": "repeat(2, 1fr)", "grid-column-gap": "1%", "grid-row-gap": "2%"}),
            type = "cube"),

    html.Br(),
    dcc.Loading(
    html.Div([dcc.Graph(id='life_GDP_graphic'), 
              daq.ToggleSwitch(id = "change_life", value = True, label = "Life expectancy | Change in life expectancy", labelPosition = "top", style = {"font-family" : "Verdana, Arial"})], 
              style = {'border' : '1px solid black'}),
              type = "cube")
])

@callback(
    Output('life-exp-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_life_exp', 'value'),
)
def life_expectancy_plot(countries, change_life_exp):
    # data = wb.data.DataFrame("SP.DYN.LE00.IN", countries)
    if change_life_exp == "Trend":
        fig = world_bank_plot(countries, "SP.DYN.LE00.IN", "Life expectancy", "Years")
    elif change_life_exp == "Histogram":
        fig = hist("SP.DYN.LE00.IN", countries, title="Distribution of life expectancy across the world")
    elif change_life_exp == "Map":
        fig = map("SP.DYN.LE00.IN", "Life expectancy across the world")
    return fig

@indicator_row("life_exp")
@callback(
    Output('life_exp_ind_20', 'figure'),
    Output('life_exp_ind_10', 'figure'),
    Output("life_exp_ind_05", 'figure'),
    Input('countries', 'value'),
)
def indicator(countries):
    fig_20 = indicator_plot(countries, "SP.DYN.LE00.IN", diff = 20, suffix = " yrs")
    fig_10 = indicator_plot(countries, "SP.DYN.LE00.IN", diff = 10, title = "Change in last 10 years", suffix = " yrs")
    fig_05 = indicator_plot(countries, "SP.DYN.LE00.IN", diff = 5, title = "Change in last 5 years", suffix = " yrs")
    return fig_20, fig_10, fig_05


@callback(
    Output('undernourishment-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_under', 'value'),
)
def undernourished(countries, change_under):
    if change_under == "Trend":
        fig = world_bank_plot(countries, "SN.ITK.DEFC.ZS", "Prevalence of undernourishment", "% of population")
    elif change_under == "Histogram":
        fig = hist("SN.ITK.DEFC.ZS", countries, "Distribution of undernourishment (% of population)")
    elif change_under == "Map":
        fig = map("SN.ITK.DEFC.ZS", "Prevalence of undernourishment across the world")
    return fig

@indicator_row("und_nour")
@callback(
    Output('und_nour_ind_20', 'figure'),
    Output('und_nour_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_undernourished(countries):
    fig_20 = indicator_plot(countries, "SN.ITK.DEFC.ZS", suffix = "% pts")
    fig_10 = indicator_plot(countries, "SN.ITK.DEFC.ZS", suffix = "% pts", diff=10, title = "Change in last 10 years")
    return fig_20, fig_10

@callback(
    Output('mortality_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_mortality', 'value'),
)
def mortality_plot(countries, change_mortality):
    if change_mortality == "Trend":
        fig = world_bank_plot(countries, "SH.DYN.MORT", "Mortality rate, under-5s (per 1,000 live births)", "Mortality rate")
    elif change_mortality == "Histogram":
        fig = hist("SH.DYN.MORT", countries, "Distribution of child mortality rate (per 1,000 births)")
    elif change_mortality == "Map":
        fig = map("SH.DYN.MORT", "Child mortality rate (deaths per 1,000 live births) across the world")
    return fig

@indicator_row("mort")
@callback(
    Output('mort_ind_20', 'figure'),
    Output('mort_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_mortality(countries):
    fig_20 = indicator_plot(countries, "SH.DYN.MORT", diff = 20, suffix = " per 1k births")
    fig_10 = indicator_plot(countries, "SH.DYN.MORT", diff = 10, title = "Change in last 10 years", suffix = " per 1k births")
    return fig_20, fig_10

@callback(
    Output('measles-graphic', 'figure'),
    Input('countries', 'value'),
)
def measles_plot(countries):
    fig = world_bank_plot(countries,"SH.IMM.MEAS", "Measles immunisation (% of children ages 12-23 months)", "% of children", height = 300, rangeslider_visible = False)
    return fig

@callback(
    Output('dpt-graphic', 'figure'),
    Input('countries', 'value'),
)
def dpt_plot(countries):
    fig = world_bank_plot(countries, "SH.IMM.IDPT", "Immunisation, DPT (% of children ages 12-23 months)", "% of children", height=300, rangeslider_visible=False)
    return fig

@callback(
    Output('overweight-graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_overweight', 'value'),
)
def overweight_plot(countries, change_overweight):
    if change_overweight == "Trend":
        fig = world_bank_plot(countries, "SH.STA.OWAD.ZS", "Prevalence of overweight adults", "% of population", db = 14)
    elif change_overweight == "Histogram":
        fig = hist("SH.STA.OWAD.ZS", countries, "Distribution of countries by % of overweight people", db = 14)
    elif change_overweight == "Map":
        fig = map("SH.STA.OWAD.ZS", "Overweight populations across the world", db = 14)
    return fig

@indicator_row("fat")
@callback(
    Output('fat_ind_20', 'figure'),
    Output('fat_ind_10', 'figure'),
    Input('countries', 'value'),
)
def indicator_overweight(countries):
    fig_20 = indicator_plot(countries, "SH.STA.OWAD.ZS", diff = 20, db = 14, suffix = "% pts")
    fig_10 = indicator_plot(countries, "SH.STA.OWAD.ZS", diff = 10, title= "Change in last 10 years", db = 14, suffix = "% pts")
    return fig_20, fig_10

@callback(
    Output('life_GDP_graphic', 'figure'),
    Input('countries', 'value'),
    Input('change_life', 'value'),
)
def life_GDP_plot(countries, change_life):
    if change_life == True:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SP.DYN.LE00.IN", countries, 
            "Change in life expectancy in last 20 years vs GDP per capita (PPP adjusted)", y_name = "Change in life expectancy (20 years)", 
            x_name = "GDP per capita, PPP adjusted", change_graph = True)
    else:
        fig = wb_scatter("NY.GDP.PCAP.PP.KD", "SP.DYN.LE00.IN", countries, 
            "Life expectancy vs GDP per capita (PPP adjusted)", y_name = "Life expectancy", 
            x_name = "GDP per capita, PPP adjusted")
    return fig
