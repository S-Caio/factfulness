from flask import Flask, render_template, request, Response
import numpy as np
import pandas as pd
import seaborn as sns
import matplotlib.pyplot as plt
import wbgapi as wb
import plotly.express as px 
import plotly.graph_objects as go
import plotly
import json
import math
import random
from flask import Flask, render_template, request, url_for, redirect, session
from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_session import Session

# Configure app
app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///test.db'

# Configure flask session
app.config["SESSION_PERMANENT"] = False
app.config["SESSION_TYPE"] = "filesystem"
Session(app)


groups_income = ["WLD", "MIC", "LIC", "HIC"]
groups_region = ["MEA", "SSF", "EAS", "ECS", "SAS", "NAC", "LCN"]

df = pd.read_csv("static\Metadata_Country_API_NY.GDP.MKTP.PP.CD_DS2_en_csv_v2_5360999.csv")
countries = df["TableName"].tolist()

prob_death_child = wb.data.DataFrame("SH.DYN.MORT", ["WLD"], numericTimeKeys= True, labels = True) #Mortality rate, under 5 (per 1,000 live births)
life_exp = wb.data.DataFrame("SP.DYN.LE00.IN", ["WLD"], numericTimeKeys= True, labels = True) 

gdp = pd.read_csv("static/API_NY.GDP.PCAP.PP.CD_DS2_en_csv_v2_5358366.csv", skiprows=3)
gdp["rank_gdp"] = gdp["2021"].rank(ascending=False, na_option="bottom")

def mortality_plot(country_code):
    country_rank = float(gdp[gdp["Country Code"] == country_code]["rank_gdp"])
    country_name = df[df["Country Code"] == country_code].iloc[0, -2]
    if (country_rank == 1):
        country_higher = gdp[(gdp["rank_gdp"] == country_rank + 2) | (gdp["rank_gdp"] == country_rank+1)].iloc[0, 0:2]
        country_lower = gdp[(gdp["rank_gdp"] == country_rank + 2) | (gdp["rank_gdp"] == country_rank + 1)].iloc[1, 0:2]
        mortality = wb.data.DataFrame("SH.DYN.MORT", [country_code, country_higher[1], country_lower[1]], numericTimeKeys= True, labels = True).set_index("Country").transpose()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x = mortality.index, y = mortality[country_name].values.tolist(), line=dict(width = 5), name = country_name, text = country_name, hovertemplate = f"<b> {country_name} </b> <br>" + "<b>Year</b>: %{x} <br>" + "<b>Child mortality (per 1,000 births)</b>: %{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = mortality.index, y = mortality[country_higher[0]].values.tolist(), name = country_higher[0], visible= False, text = country_higher[0], hovertemplate = f"<b> {country_higher[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + "<b>Child mortality (per 1,000 births)</b>: %{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = mortality.index, y = mortality[country_lower[0]].values.tolist(), name = country_lower[0], text = country_lower[0], visible= False, hovertemplate = f"<b> {country_lower[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + "<b>Child mortality (per 1,000 births)</b>: %{y}" + "<extra></extra>"))
        fig.update_layout(hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
        fig.update_layout(xaxis_range=[1959, 2023], title = f"Child mortality rate in {country_name} and comparable countries")
        fig.update_layout(
            updatemenus=[
                dict(
                    type="buttons",
                    direction="left",
                    pad={"r": 10, "t": 10},
                    showactive=True,
                    x=0,
                    xanchor="left",
                    y= 1.18,
                    yanchor="top",
                    buttons=list([
                        dict(
                            args=[{"visible": [True, False, False]},
                                  {"title" :  f"Child mortality rate in {country_name}"}],
                            label= country_name,
                            method="restyle"
                        ),
                        dict(
                            args=[{"visible": [True, True, True]}, {"title" :  f"Child mortality rate in {country_name} and comparable countries"}],
                            label = "Comparison countries",
                            method="restyle"
                        ),
                    ]),
                ),
            ]
        )
    elif country_rank == 252.5:
        fig = go.Figure()
        fig.add_annotation(x = 2.5, y = 1.5, text=f"No information on {country_name}", showarrow=False, font=dict(size = 20))
        fig.update_layout(title = f"Child mortality rate in {country_name}")
    else:
        country_higher = gdp[(gdp["rank_gdp"] == country_rank + 1) | (gdp["rank_gdp"] == country_rank-1)].iloc[0, 0:2]
        country_lower = gdp[(gdp["rank_gdp"] == country_rank + 1) | (gdp["rank_gdp"] == country_rank-1)].iloc[1, 0:2]

        mortality = wb.data.DataFrame("SH.DYN.MORT", [country_code, country_higher[1], country_lower[1]], numericTimeKeys= True, labels = True).set_index("Country").transpose()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x = mortality.index, y = mortality[country_name].values.tolist(), line=dict(width = 5), name = country_name, text = country_name, hovertemplate = f"<b> {country_name} </b> <br>" + "<b>Year</b>: %{x} <br>" + "<b>Child mortality (per 1,000 births)</b>: %{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = mortality.index, y = mortality[country_higher[0]].values.tolist(), visible = False, name = country_higher[0], text = country_higher[0], hovertemplate = f"<b> {country_higher[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + "<b>Child mortality (per 1,000 births)</b>: %{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = mortality.index, y = mortality[country_lower[0]].values.tolist(), visible = False, name = country_lower[0], text = country_lower[0], hovertemplate = f"<b> {country_lower[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + "<b>Child mortality (per 1,000 births)</b>: %{y}" + "<extra></extra>"))
        fig.update_layout(hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
        fig.update_layout(xaxis_range=[1959, 2023], title = f"Child mortality rate in {country_name}")
        fig.update_layout(
            updatemenus=[
                dict(
                    type="buttons",
                    direction="left",
                    pad={"r": 10, "t": 10},
                    showactive=True,
                    x=0,
                    xanchor="left",
                    y= 1.18,
                    yanchor="top",
                    buttons=list([
                        dict(
                            args=[{"visible": [True, False, False]},
                                  {"title" :  f"Child mortality rate in {country_name}"}],
                            label= country_name,
                            method="restyle"
                        ),
                        dict(
                            args=[{"visible": [True, True, True]}, {"title" :  f"Child mortality rate in {country_name} and comparable countries"}],
                            label = "Comparison countries",
                            method="restyle"
                        ),
                    ]),
                ),
            ]
        )

    
    return fig


def comp_plot_2(series, countries, measure = "", title = "", sparklines = False):
    series_data = wb.data.DataFrame(series, countries, numericTimeKeys= True, labels = True).set_index("Country").transpose()
    fig = go.Figure()
    country_1 = countries[0]
    name = df[df["Country Code"] == country_1].iloc[0, -2]
    fig.add_trace(go.Scatter(x = series_data.index, y = series_data[name].values.tolist(), line=dict(width = 5), name = name, hovertemplate = f"<b> {name} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
    for i in countries[1:]:
        try:
            name = df[df["Country Code"] == i].iloc[0, -2]
            fig.add_trace(go.Scatter(x = series_data.index, y = series_data[name].values.tolist(), name = name, hovertemplate = f"<b> {name} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        except:
            pass
    fig.update_layout(hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
    if sparklines == False:
        fig.update_layout( title = title)
    else:
        fig.update_xaxes( fixedrange=True)
        fig.update_yaxes(fixedrange=True)
        fig.update_layout(annotations=[], overwrite=True)
        fig.update_layout(
        showlegend=False,
        margin=dict(t=10,l=10,b=10,r=10),
        height = 150,
        width = 400
        )
    return fig

def pct_change(data, country_code, diff = 20):
    last_year = data.T.reset_index().iloc[-1, 0]
    last_year_val_1 = data.T.loc[last_year, country_code]
    i = 1
    while math.isnan(last_year_val_1) == True:
        last_year = last_year - i
        last_year_val_1 = data.T.loc[last_year, country_code]
        i += 1
    first_year = last_year - diff
    last_year_val = data.loc[country_code, last_year]
    first_year_val = data.loc[country_code, first_year]
    pct_diff = round(((last_year_val - first_year_val) / first_year_val) * 100, 2)
    return pct_diff

def abs_change(data, country_code, diff = 20):
    last_year = data.T.reset_index().iloc[-1, 0]
    last_year_val_1 = data.T.loc[last_year, country_code]
    i = 1
    while math.isnan(last_year_val_1) == True:
        last_year = last_year - i
        last_year_val_1 = data.T.loc[last_year, country_code]
        i += 1
    first_year = last_year - diff
    last_year_val = data.loc[country_code, last_year]
    first_year_val = data.loc[country_code, first_year]
    abs_diff = round(last_year_val - first_year_val, 2)
    return abs_diff

def data_plot(data_series, country_code, title, measure):
    measure =  measure
    country_rank = float(gdp[gdp["Country Code"] == country_code]["rank_gdp"])
    country_name = df[df["Country Code"] == country_code].iloc[0, -2]
    if (country_rank == 1):
        country_higher = gdp[(gdp["rank_gdp"] == country_rank + 2) | (gdp["rank_gdp"] == country_rank+1)].iloc[0, 0:2]
        country_lower = gdp[(gdp["rank_gdp"] == country_rank + 2) | (gdp["rank_gdp"] == country_rank + 1)].iloc[1, 0:2]
        series = wb.data.DataFrame(data_series, [country_code, country_higher[1], country_lower[1]], numericTimeKeys= True, labels = True).set_index("Country").transpose()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x = series.index, y = series[country_name].values.tolist(), line=dict(width = 5), name = country_name, text = country_name, hovertemplate = f"<b> {country_name} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = series.index, y = series[country_higher[0]].values.tolist(), name = country_higher[0], visible= False, text = country_higher[0], hovertemplate = f"<b> {country_higher[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = series.index, y = series[country_lower[0]].values.tolist(), name = country_lower[0], text = country_lower[0], visible= False, hovertemplate = f"<b> {country_lower[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        fig.update_layout(hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
        fig.update_layout(xaxis_range=[1959, 2023], title = title)
        fig.update_layout(
            updatemenus=[
                dict(
                    type="buttons",
                    direction="left",
                    pad={"r": 10, "t": 10},
                    showactive=True,
                    x=0,
                    xanchor="left",
                    y= 1.18,
                    yanchor="top",
                    buttons=list([
                        dict(
                            args=[{"visible": [True, False, False]},
                                  {"title" :  f"Child mortality rate in {country_name}"}],
                            label= country_name,
                            method="restyle"
                        ),
                        dict(
                            args=[{"visible": [True, True, True]}, {"title" :  f"Child mortality rate in {country_name} and comparable countries"}],
                            label = "Comparison countries",
                            method="restyle"
                        ),
                    ]),
                ),
            ]
        )
    elif country_rank == 252.5:
        fig = go.Figure()
        fig.add_annotation(x = 2, y = 1.5, text=f"No information on {country_name}", showarrow=False, font=dict(size = 20))

    else:
        country_higher = gdp[(gdp["rank_gdp"] == country_rank + 1) | (gdp["rank_gdp"] == country_rank-1)].iloc[0, 0:2]
        country_lower = gdp[(gdp["rank_gdp"] == country_rank + 1) | (gdp["rank_gdp"] == country_rank-1)].iloc[1, 0:2]

        series = wb.data.DataFrame(data_series, [country_code, country_higher[1], country_lower[1]], numericTimeKeys= True, labels = True).set_index("Country").transpose()
        fig = go.Figure()
        fig.add_trace(go.Scatter(x = series.index, y = series[country_name].values.tolist(), line=dict(width = 5), name = country_name, text = country_name, hovertemplate = f"<b> {country_name} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = series.index, y = series[country_higher[0]].values.tolist(), visible = False, name = country_higher[0], text = country_higher[0], hovertemplate = f"<b> {country_higher[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        fig.add_trace(go.Scatter(x = series.index, y = series[country_lower[0]].values.tolist(), visible = False, name = country_lower[0], text = country_lower[0], hovertemplate = f"<b> {country_lower[0]} </b> <br>" + "<b>Year</b>: %{x} <br>" + f"<b>{measure}</b>:" + "%{y}" + "<extra></extra>"))
        fig.update_layout(hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
        fig.update_layout(xaxis_range=[1959, 2023], title = title)
        fig.update_layout(
            updatemenus=[
                dict(
                    type="buttons",
                    direction="left",
                    pad={"r": 10, "t": 10},
                    showactive=True,
                    x=0,
                    xanchor="left",
                    y= 1.18,
                    yanchor="top",
                    buttons=list([
                        dict(
                            args=[{"visible": [True, False, False]},
                                  {"title" :  f"Child mortality rate in {country_name}"}],
                            label= country_name,
                            method="restyle"
                        ),
                        dict(
                            args=[{"visible": [True, True, True]}, {"title" :  f"Child mortality rate in {country_name} and comparable countries"}],
                            label = "Comparison countries",
                            method="restyle"
                        ),
                    ]),
                ),
            ]
        )

    
    return fig


@app.route("/")
def index():
    fig = px.line(prob_death_child.set_index("Country").transpose(), title = "Mortality of children under 5 years of age (per 1,000 live births)", labels={"value" : "Child mortality <br>(per 1,000) live births", "index" : "Year"})
    fig.update_layout(xaxis_range=[1989, 2023], hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
    fig.update_traces(line= dict(width = 5))
    graphJSON = json.dumps(fig, cls=plotly.utils.PlotlyJSONEncoder)

    difference = pct_change(prob_death_child, "WLD")
    diff_10 = pct_change(prob_death_child, "WLD", diff = 10)
    diff_5 = pct_change(prob_death_child, "WLD", diff = 5)

    difference_exp = pct_change(life_exp, "WLD", diff = 20)
    diff_10_exp = pct_change(life_exp, "WLD", diff = 10)
    diff_5_exp = pct_change(life_exp, "WLD", diff = 5)

    fig2 = px.line(life_exp.set_index("Country").transpose(), 
    title = "Life expectancy over time", labels={"value" : "Life expectancy", "index" : "Year"})
    fig2.update_layout(hoverlabel = dict( bgcolor="white", font_size=16, font_family="Rockwell"))
    fig2.update_traces(line= dict(width = 5))
    graphJSON2 = json.dumps(fig2, cls=plotly.utils.PlotlyJSONEncoder)

    return render_template("index.html", graph1 = graphJSON, diff = difference, diff_10 = diff_10, diff_5 = diff_5, graph2 = graphJSON2,
                           diff_exp = difference_exp, diff_10_exp = diff_10_exp, diff_5_exp = diff_5_exp, countries = countries)

@app.route("/country", methods = ["GET"])
def country():

    country = request.args.get("country")
    country_code = df[df["TableName"] == country].iloc[0, 0]
    country_region = df[df["TableName"] == country].iloc[0, 1]

    country_2 = request.args.get("country_2")
    try:
        country_2_code = df[df["TableName"] == country_2].iloc[0, 0]
    except:
        country_2_code = ""

    country_3 = request.args.get("country_3")
    try:
        country_3_code = df[df["TableName"] == country_3].iloc[0, 0]
    except:
        country_3_code = ""



    child_mort = comp_plot_2(series= "SH.DYN.MORT", countries= [country_code, country_2_code, country_3_code], title="Child mortality rate (per 1,000 live births)", measure="Child mortality rate (per 1,000 live births)" )
    mort_JSON = json.dumps(child_mort, cls=plotly.utils.PlotlyJSONEncoder)
    diff_mort_20 = pct_change(wb.data.DataFrame("SH.DYN.MORT", [country_code], numericTimeKeys= True, labels = True), country_code=country_code, diff=20)
    diff_mort_10 = pct_change(wb.data.DataFrame("SH.DYN.MORT", [country_code], numericTimeKeys= True, labels = True), country_code=country_code, diff=10)
    diff_mort_5 = pct_change(wb.data.DataFrame("SH.DYN.MORT", [country_code], numericTimeKeys= True, labels = True), country_code=country_code, diff=5)

    life_exp = comp_plot_2(series= "SP.DYN.LE00.IN", countries= [country_code, country_2_code, country_3_code], title="Life expectancy in years", measure="Life expectancy in years" )
    life_exp_JSON = json.dumps(life_exp, cls=plotly.utils.PlotlyJSONEncoder)
    diff_life_20 = abs_change(wb.data.DataFrame("SP.DYN.LE00.IN", [country_code], numericTimeKeys= True, labels = True), country_code, diff=20)
    diff_life_10 = abs_change(wb.data.DataFrame("SP.DYN.LE00.IN", [country_code], numericTimeKeys= True, labels = True), country_code, diff=10)
    diff_life_5 = abs_change(wb.data.DataFrame("SP.DYN.LE00.IN", [country_code], numericTimeKeys= True, labels = True), country_code, diff=5)

    measles = comp_plot_2(series = "SH.IMM.MEAS", countries=[country_code, country_2_code, country_3_code], title="% of children with Measles vaccine", measure="% of children with measles vaccine", sparklines= True)
    measles_JSON = json.dumps(measles, cls=plotly.utils.PlotlyJSONEncoder)

    hepb = comp_plot_2(series = "SH.IMM.HEPB", countries=[country_code, country_2_code, country_3_code], title="% of one-year-old-children with hepatitis B vaccine", measure="% of one-year-old children with hepatitis B vaccine", sparklines= True)
    hepb_JSON = json.dumps(hepb, cls=plotly.utils.PlotlyJSONEncoder)

    wb.db = 14
    overweight = comp_plot_2("SH.STA.OWAD.ZS", [country_code, country_2_code, country_3_code], title= "Prevalence of overweight adults (%)", measure = "Prevalence of overweight adults (%)")
    overweight_JSON = json.dumps(overweight, cls=plotly.utils.PlotlyJSONEncoder)
    diff_overweight_19 = abs_change(wb.data.DataFrame("SH.STA.OWAD.ZS", [country_code], numericTimeKeys= True, labels = True), country_code, diff=19)
    diff_overweight_10 = abs_change(wb.data.DataFrame("SH.STA.OWAD.ZS", [country_code], numericTimeKeys= True, labels = True), country_code, diff=10)
    diff_overweight_5 = abs_change(wb.data.DataFrame("SH.STA.OWAD.ZS", [country_code], numericTimeKeys= True, labels = True), country_code, diff=5)

    wb.db = 2
    undernourished = comp_plot_2("SN.ITK.DEFC.ZS", [country_code, country_2_code, country_3_code], title= "Prevalence of undernourishment, total population (%)", measure = "Prevalence of undernourishment (%)")
    undernourished_JSON = json.dumps(undernourished, cls=plotly.utils.PlotlyJSONEncoder)
    diff_undernourished_19 = abs_change(wb.data.DataFrame("SN.ITK.DEFC.ZS", [country_code], numericTimeKeys= True, labels = True), country_code, diff=19)
    diff_undernourished_10 = abs_change(wb.data.DataFrame("SN.ITK.DEFC.ZS", [country_code], numericTimeKeys= True, labels = True), country_code, diff=10)
    diff_undernourished_5 = abs_change(wb.data.DataFrame("SN.ITK.DEFC.ZS", [country_code], numericTimeKeys= True, labels = True), country_code, diff=5)


    return render_template("country.html", country = country, country_code = country_code,
                            country_region = country_region, countries = countries, child_mort = child_mort,
                              mort_JSON = mort_JSON, diff_mort_20 = diff_mort_20, diff_mort_10 = diff_mort_10, 
                              diff_mort_5 = diff_mort_5, life_exp_JSON = life_exp_JSON, diff_life_20 = diff_life_20,
                              diff_life_10 = diff_life_10, diff_life_5 = diff_life_5, measles_JSON = measles_JSON,
                              hepb_JSON = hepb_JSON, country_2 = country_2, overweight_JSON = overweight_JSON,
                              undernourished_JSON = undernourished_JSON, diff_overweight_19 = diff_overweight_19, 
                              diff_overweight_10 = diff_overweight_10, diff_overweight_5 = diff_overweight_5,
                              diff_undernourished_19 = diff_undernourished_19, diff_undernourished_10 = diff_undernourished_10,
                              diff_undernourished_5 = diff_undernourished_5)

if __name__ == '__main__':
    app.run(debug=True)
