import dash
from dash import Dash, dcc, html, Input, Output, callback, dcc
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
import dash_bootstrap_components as dbc
from plotting import wb_scatter, hist, world_bank_plot, abs_change, abs_change_scatter, map, indicator_plot


dash.register_page(__name__, title = "About", name = "About")

layout = html.Div([

     html.Div(
        [
            html.Div([
            html.H2("About Factfulness Dashboard", className="display-3", style = {"margin-right" : "1.5%", "font-size" : "2.7rem"}),
            html.Hr(className="my-2"),
            html.P(["This website was inspired by the late ", html.A("Hans Rosling", href = "https://en.wikipedia.org/wiki/Hans_Rosling"), 
            ", a Swedish academic and author of the book ", html.I("Factfulness."), "In ", html.I("Factfulness"), 
            " Rosling shows us that the world is often doing much better than we think. In fact, people across the world are usually as bad at chimps when it comes to guessing data regarding development. Through his clever use of data, he posed the main lesson of the book, which is that the world far from perfect, in fact it is terrible in many places of the Earth, but we tremendous progress has been made.",
            html.Br(), html.Br(),
            "Factfulness Dashboard has a simple premise, much like Rosling's book. It is simply a display of data, which highlights how times series have changed in recent years in the various countries inside the World Bank database. Importantly, this is not a purely optimistic project. I have not manipulated the data to give a rosier view of the world (just look at the overweight metrics or the entire climate section for proof), but I can confidently say that my worldview has become more positive after testing and tinkering with the website, and I hope yours will too.",
            html.Br(), html.Br(),
            "The website is also incredibly basic. There are online archives with much wider and better access to data from across the world, so check them out as well! Here are some of the best options:",
            html.Br(),
            html.A("Our World in Data", href = "https://ourworldindata.org/"),
            html.Br(),
            html.A("Gapminder (a foundation made by Hans Rosling)", href = "https://www.gapminder.org/"),
            html.Br(),
            html.A("World Bank Data (special thanks to them for their easy and free data access)", href = "https://data.worldbank.org/"),
            html.Br(), 
            html.P("This website is in no way funded by Hans Rosling or his foundation, Gapminder."),]),
            
            html.A(
            html.Img(src = "https://m.media-amazon.com/images/I/818qWkHcICL._SL1500_.jpg", alt="Factfulness book", style = {"width" : "80%", "margin-left" : "1.5%"}),
            href= "https://www.amazon.nl/-/en/Hans-Rosling/dp/1250107814"),
            ], style = {"display" : "flex", "justify-content" : "space-between", "vertical-align" : "middle"}),

        ],
        className="h-100 p-5 bg-light border rounded-3",
    ),


    # html.H1("About the Facfulness Dashboard", style = {"color" : "orange"}),
    # html.Div([
    # html.P(["This website was inspired by the late ", html.A("Hans Rosling", href = "https://en.wikipedia.org/wiki/Hans_Rosling"), 
    #         " A Swedish academic and author of the book", html.I("Factfulness."), "In ", html.I("Factfulness"), 
    #         " Rosling shows us that the world is often doing much better than we think. In fact, people across the world are usually as bad at chimps when it comes to guessing data regarding development. Through his clever use of data, he posed the main lesson of the book, which is that the world far from perfect, in fact it is terrible in many places of the Earth, but we tremendous progress has been made.",
    #         html.Br(), html.Br(),
    #         "Factfulness Dashboard has a simple premise, much like Rosling's book. It is simply a display of data, which highlights how times series have changed in recent years in the various countries inside the World Bank database. Importantly, this is not a purely optimistic project. I have not manipulated the data to give a rosier view of the world (just look at the overweight metrics or the entire climate section for proof), but I can confidently say that my worldview has become more positive after testing and tinkering with the website, and I hope yours will too.",
    #         html.Br(), html.Br(),
    #         "The website is also incredibly basic. There are online archives with much wider and better access to data from across the world, so check them out as well! Here are some of the best options:",
    #         html.Br(),
    #         html.A("Our World in Data", href = "https://ourworldindata.org/"),
    #         html.Br(),
    #         html.A("Gapminder (a foundation made by Hans Rosling)", href = "https://www.gapminder.org/"),
    #         html.Br(),
    #         html.A("World Bank Data (special thanks to them for their easy and free data access)", href = "https://data.worldbank.org/")]),
])
