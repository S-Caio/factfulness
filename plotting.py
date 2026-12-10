from functools import lru_cache
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pycountry
import requests
from dash import dcc, html

import data_cache

if pycountry.countries.get(alpha_3="WLD") is None:
    pycountry.countries.add_entry(alpha_2="WD", alpha_3="WLD", name="World", numeric="926")


# Hover label used by every chart: small, and see-through enough to keep nearby points visible
HOVERLABEL = dict(bgcolor="rgba(255, 255, 255, 0.6)", font_size=12, font_family="Rockwell")


@lru_cache(maxsize=1024)
def _country_to_alpha3(country_name):
    """Resolve a pycountry country name to its ISO alpha-3 code."""
    if not country_name:
        return None
    entry = pycountry.countries.get(name=country_name)
    if entry is not None:
        return entry.alpha_3
    try:
        matches = pycountry.countries.search_fuzzy(country_name)
        return matches[0].alpha_3 if matches else None
    except LookupError:
        return None


def _normalize_countries(countries):
    """Normalize Dash dropdown country value (None, str, or list) to a list."""
    if not countries:
        return []
    if isinstance(countries, str):
        return [countries]
    return [c for c in countries if c]


def _fetch_df(
    series,
    economy="all",
    numeric_time_keys=False,
    labels=False,
    mrv=None,
    mrnev=None,
    skip_aggs=False,
    index=None,
    columns=None,
    db=2,
):
    """Build a wbgapi-shaped DataFrame from the local cache (see data_cache.py).

    Mirrors the subset of wb.data.DataFrame used by this app:
      - columns="time":   economy x year table (years as ints if numeric_time_keys)
      - columns="series": economy x [Country, <series>] table (latest value per economy)
    """
    data = data_cache.get_series(series, db)

    if economy != "all":
        codes = [economy] if isinstance(economy, str) else list(economy)
        data = data[data["economy"].isin(codes)]
    if skip_aggs:
        eco = data_cache.get_economies()
        data = data[~data["economy"].isin(eco.index[eco["aggregate"]])]

    if mrnev:
        # Most recent N non-empty values per economy
        data = data.dropna(subset=["value"]).sort_values("year").groupby("economy").tail(mrnev)
    elif mrv:
        # Most recent N periods that have any data (World Bank API semantics)
        years = sorted(data.dropna(subset=["value"])["year"].unique())[-mrv:]
        data = data[data["year"].isin(years)]

    if columns == "series":
        wide = (
            data.dropna(subset=["value"])
            .sort_values("year")
            .groupby("economy")["value"]
            .last()
            .to_frame(series)
        )
    else:
        wide = data.pivot(index="economy", columns="year", values="value")
        wide.columns = [int(y) if numeric_time_keys else f"YR{int(y)}" for y in wide.columns]

    if labels:
        names = data_cache.get_economies()["name"]
        wide.insert(0, "Country", names.reindex(wide.index).values)
    wide.index.name = "economy"
    return wide.copy()


def _empty_figure(title=None, message="No data available", height=None):
    """Return a clean placeholder figure with an explanatory annotation."""
    fig = go.Figure()
    fig.add_annotation(
        x=0.5,
        y=0.5,
        xref="paper",
        yref="paper",
        text=message,
        showarrow=False,
        font=dict(size=14, color="gray"),
    )
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    layout_kwargs = {}
    if title:
        layout_kwargs["title"] = title
    if height:
        layout_kwargs["height"] = height
    if layout_kwargs:
        fig.update_layout(**layout_kwargs)
    return fig


def abs_change(countries, data_series, diff=20, pct=False, db=2):
    """Compute absolute or percentage change over `diff` years for the first selected country."""
    countries = _normalize_countries(countries)
    if not countries:
        return np.nan
    country_code = _country_to_alpha3(countries[0])
    if not country_code:
        return np.nan

    try:
        data = _fetch_df(
            data_series,
            economy=(country_code,),
            numeric_time_keys=True,
            index="economy",
            columns="time",
            db=db,
        )
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return np.nan

    if country_code not in data.index:
        return np.nan

    series_vals = pd.to_numeric(data.loc[country_code], errors="coerce").dropna()
    series_vals = series_vals.sort_index()
    if series_vals.empty:
        return np.nan

    last_year = series_vals.index[-1]
    last_year_val = float(series_vals.loc[last_year])
    target_year = last_year - diff

    if target_year in series_vals.index:
        first_year_val = float(series_vals.loc[target_year])
    else:
        prior_years = series_vals.index[series_vals.index < last_year]
        if len(prior_years) == 0:
            return np.nan
        tolerance = 1 if diff <= 5 else 2
        nearest_year = min(prior_years, key=lambda y: abs(y - target_year))
        if abs(nearest_year - target_year) > tolerance:
            return np.nan
        first_year_val = float(series_vals.loc[nearest_year])

    if not pct:
        return round(last_year_val - first_year_val, 2)
    if first_year_val == 0:
        return np.nan
    return round(((last_year_val - first_year_val) / abs(first_year_val)) * 100, 2)


def mean(countries, series, diff=20, db=2, geometric=False):
    """Average over the most recent `diff` years for the first selected country.

    geometric=True treats the values as yearly % growth rates (e.g. inflation) and returns
    the compounded average rate, ((1+r1)(1+r2)...(1+rn))^(1/n) - 1, instead of the
    arithmetic mean, which overstates the average rate when rates swing from year to year.

    Returns (value, years): `years` are the years with data that went into the average,
    which can be fewer than `diff` when the series has gaps or starts late.
    """
    countries = _normalize_countries(countries)
    if not countries:
        return np.nan, []
    country_code = _country_to_alpha3(countries[0])
    if not country_code:
        return np.nan, []

    try:
        data = _fetch_df(
            series,
            economy=(country_code,),
            numeric_time_keys=True,
            index="economy",
            columns="time",
            db=db,
        )
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return np.nan, []

    if country_code not in data.index:
        return np.nan, []

    series_vals = pd.to_numeric(data.loc[country_code], errors="coerce").dropna()
    series_vals = series_vals.sort_index()
    if series_vals.empty:
        return np.nan, []

    cutoff = series_vals.index.max() - diff
    recent = series_vals[series_vals.index > cutoff]
    if recent.empty:
        return np.nan, []
    years = [int(y) for y in recent.index]
    if geometric:
        # a yearly rate of -100% or below isn't a valid growth rate (prices can't fall to zero)
        if (recent <= -100).any():
            return np.nan, years
        value = (np.prod(1 + recent / 100) ** (1 / len(recent)) - 1) * 100
    else:
        value = recent.mean()
    return round(float(value), 2), years


def world_bank_plot(
    countries,
    times_series,
    times_series_title,
    measurement,
    height=450,
    rangeslider_visible=True,
    h_line=None,
    db=2,
    log=False,
):
    """Line chart of a World Bank time series for one or more countries.

    log=True puts y on a log scale. If any plotted value is zero or negative (e.g. a
    current account deficit), a plain log axis would drop those points, so a symmetric
    log scale is used instead (see _symlog_axis).
    """
    countries = _normalize_countries(countries)
    if not countries:
        return _empty_figure(
            title=times_series_title,
            message="Select one or more countries above to view trends",
            height=height,
        )

    country_pairs = [(c, _country_to_alpha3(c)) for c in countries]
    country_pairs = [(c, code) for c, code in country_pairs if code]
    if not country_pairs:
        return _empty_figure(
            title=times_series_title,
            message="No matching country codes found",
            height=height,
        )

    codes = tuple(code for _, code in country_pairs)
    try:
        data = _fetch_df(
            times_series,
            economy=codes,
            numeric_time_keys=True,
            index="economy",
            columns="time",
            db=db,
        )
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return _empty_figure(
            title=f"{times_series_title} in {', '.join(countries)}",
            message="Unable to load data right now",
            height=height,
        )

    fig = go.Figure()
    all_valid_years = []
    missing_countries = []
    plotted = []

    for country_name, code in country_pairs:
        if code not in data.index:
            missing_countries.append(country_name)
            continue
        series_vals = pd.to_numeric(data.loc[code], errors="coerce").dropna().sort_index()
        if series_vals.empty:
            missing_countries.append(country_name)
            continue
        all_valid_years.extend(series_vals.index.tolist())
        plotted.append((country_name, series_vals))

    symlog = None
    if log and plotted:
        all_vals = np.concatenate([s.values for _, s in plotted])
        if (all_vals <= 0).any() and np.abs(all_vals).max() > 0:
            symlog = _symlog_axis(all_vals)

    for country_name, series_vals in plotted:
        y = symlog["transform"](series_vals.values) if symlog else series_vals.values
        fig.add_trace(
            go.Scatter(
                x=series_vals.index,
                y=y,
                # real values, compactly formatted (also correct under the symlog transform)
                customdata=[_short_number(v) for v in series_vals.values],
                name=country_name,
                # the chart title already names the metric
                hovertemplate=f"<b>{country_name}</b>, %{{x}}: %{{customdata}}<extra></extra>",
                mode="lines+markers",
            )
        )

    if not all_valid_years:
        return _empty_figure(
            title=f"{times_series_title} in {', '.join(countries)}",
            message=f"No information on {', '.join(countries)}",
            height=height,
        )

    if missing_countries:
        fig.add_annotation(
            x=0.01,
            y=0.99,
            xref="paper",
            yref="paper",
            text=f"No data for: {', '.join(missing_countries)}",
            showarrow=False,
            font=dict(size=11, color="gray"),
            xanchor="left",
            yanchor="top",
        )

    min_yr = min(all_valid_years)
    max_yr = max(all_valid_years)
    if min_yr == max_yr:
        fig.update_layout(xaxis_range=[min_yr - 1, max_yr + 1])
    else:
        fig.update_layout(xaxis_range=[min_yr - 1, max_yr + 1])

    if symlog:
        fig.update_yaxes(tickvals=symlog["tickvals"], ticktext=symlog["ticktext"])
        measurement = f"{measurement} (symmetric log scale)"
        if h_line is not None:
            h_line = float(symlog["transform"](np.array([h_line]))[0])
    elif log:
        fig.update_yaxes(type="log")
        measurement = f"{measurement} (log scale)"
        if h_line is not None and h_line <= 0:
            h_line = None  # can't be drawn on a log axis (only happens when every value is positive)

    if h_line is not None:
        fig.add_hline(h_line, line_width=3, line_color="red", line_dash="dot")

    fig.update_layout(
        title=f"{times_series_title} in {', '.join(countries)}",
        xaxis_title="Year",
        yaxis_title=measurement,
        hoverlabel=HOVERLABEL,
        height=height,
        # Picked up by assets/autoscale_y.js: rescale y to the visible years on x zoom/slide
        meta={"autoscale_y": True},
    )
    # Keep the range slider's mini-chart showing the full history while the main y axis rescales
    fig.update_xaxes(rangeslider=dict(visible=rangeslider_visible, yaxis=dict(rangemode="auto")))
    return fig


# Symmetric log covers this many powers of ten below the largest absolute value;
# anything smaller is shown on a near-linear stretch around zero.
_SYMLOG_DECADES = 3


def _symlog_axis(values):
    """Symmetric log scale for data with zero/negative values: y -> sign(y)*log10(1 + |y|/c).

    Returns the transform and tick positions/labels in real units (e.g. -10B, 0, 10B).
    Ticks are only drawn on the side(s) of zero where there is data.
    """
    values = np.asarray(values, dtype=float)
    values = values[np.isfinite(values)]
    max_abs = np.abs(values).max()
    c = max_abs / 10 ** _SYMLOG_DECADES

    def transform(y):
        y = np.asarray(y, dtype=float)
        return np.sign(y) * np.log10(1 + np.abs(y) / c)

    # Start one power above c so the smallest tick doesn't crowd the 0 label
    powers = [10.0 ** k for k in range(int(np.ceil(np.log10(c))) + 1, int(np.floor(np.log10(max_abs))) + 1)]
    ticks = [0.0]
    if (values < 0).any():
        ticks += [-p for p in powers]
    if (values > 0).any():
        ticks += powers
    ticks.sort()
    return {
        "transform": transform,
        "tickvals": transform(ticks).tolist(),
        "ticktext": [_short_number(t) for t in ticks],
    }


def _log_scale(values):
    """Log scale for a set of values, for charts that transform the data themselves
    (map colours, histogram bins). Returns None if there is nothing to scale.

    All positive -> log10 with ticks at powers of ten; any zero/negative -> symmetric log.
    Either way the dict has transform, tickvals, ticktext (in real units) and label.
    """
    vals = np.asarray(values, dtype=float)
    vals = vals[np.isfinite(vals)]
    if vals.size == 0 or np.abs(vals).max() == 0:
        return None
    if (vals <= 0).any():
        return {**_symlog_axis(vals), "label": "symmetric log scale"}
    lo, hi = int(np.floor(np.log10(vals.min()))), int(np.ceil(np.log10(vals.max())))
    return {
        "transform": lambda y: np.log10(np.asarray(y, dtype=float)),
        "tickvals": list(range(lo, hi + 1)),
        "ticktext": [_short_number(10.0 ** k) for k in range(lo, hi + 1)],
        "label": "log scale",
    }


def _short_number(v):
    """Compact human-readable number: 1234567 -> '1.23M', -2.5e10 -> '-25B'."""
    a = abs(v)
    for div, unit in ((1e12, "T"), (1e9, "B"), (1e6, "M"), (1e3, "k")):
        if a >= div:
            return f"{v / div:.3g}{unit}"
    return f"{v:.3g}"


def log_toggle(id):
    """'Log scale' checkbox for a trend chart; pass `bool(value)` as world_bank_plot(log=...)."""
    return dcc.Checklist(
        id=id,
        options=[{"label": " Log scale", "value": "log"}],
        value=[],
        inline=True,
        style={"font-family": "Verdana, Arial"},
    )


def controls_row(*children):
    """Lay a chart's controls out on one line, e.g. the Trend/Histogram/Map choice and a log_toggle."""
    return html.Div(
        list(children),
        style={"display": "flex", "justify-content": "space-between", "align-items": "center", "padding-right": "0.5rem"},
    )


INDICATOR_HEADER_TYPE = "indicator-header"
INDICATOR_TOGGLE_TYPE = "indicator-toggle"
INDICATOR_EXTRA_TYPE = "indicator-extra"

# name -> the page callback that builds that indicator row's figures for a list of countries
_INDICATOR_ROWS = {}
# name -> group; rows in the same group (e.g. side-by-side boxes) expand and collapse together
_INDICATOR_GROUPS = {}

_HEADER_STYLE = {
    "font-family": "Verdana, Arial",
    "font-size": "0.9rem",
    "color": "navy",
}
_TOGGLE_STYLE = {
    "font-family": "Verdana, Arial",
    "font-size": "0.8rem",
    "color": "orange",
    "background": "none",
    "border": "1px solid orange",
    "border-radius": "4px",
    "padding": "0.1rem 0.5rem",
    "cursor": "pointer",
}


def indicator_row(name):
    """Register an indicator callback so its row can be repeated for every selected country.

    The decorated function must take the countries value and return the row's figures.
    `name` must match the indicator_header/indicator_extra pair placed around that row.
    """
    def register(func):
        if name in _INDICATOR_ROWS:
            raise ValueError(f"Indicator row {name!r} registered twice")
        _INDICATOR_ROWS[name] = func
        return func
    return register


def indicator_header(name, group=None):
    """Header placed above a row of indicators: names the country shown and holds the
    button that expands the row to all selected countries.

    The text and button are driven by pattern-matching callbacks in app.py, so `name`
    only has to be unique across the app. Rows given the same `group` (use this for
    boxes shown side by side) expand and collapse together.
    """
    group = group or name
    _INDICATOR_GROUPS[name] = group
    return html.Div(
        [
            html.Span(id={"type": INDICATOR_HEADER_TYPE, "index": name}),
            html.Button(
                id={"type": INDICATOR_TOGGLE_TYPE, "group": group, "name": name},
                n_clicks=0,
                style={**_TOGGLE_STYLE, "display": "none"},
            ),
        ],
        style={
            **_HEADER_STYLE,
            "display": "flex",
            "justify-content": "space-between",
            "align-items": "center",
            "margin": "0.5rem 0.5rem 0 0.5rem",
        },
    )


def indicator_extra(name):
    """Container placed below a row of indicators; filled with the other countries' rows when expanded.

    Must come after the row's indicator_header, which sets its group.
    """
    if name not in _INDICATOR_GROUPS:
        raise ValueError(f"indicator_extra({name!r}) needs an indicator_header({name!r}) before it")
    return html.Div(id={"type": INDICATOR_EXTRA_TYPE, "group": _INDICATOR_GROUPS[name], "name": name})


def indicator_header_text(countries):
    """Text for indicator headers: the main row always describes the first selected country."""
    countries = _normalize_countries(countries)
    if not countries:
        return "Select a country to see indicators"
    return ["Indicators for: ", html.B(countries[0])]


def indicator_group_state(names, n_clicks, countries):
    """State of one group of linked indicator rows. A click on any button in the group
    toggles them all, so the group is open when the total click count is odd.

    `names` and `n_clicks` are per row, in layout order. Returns per-row lists of
    (extra_children, button label, button style, n_clicks).
    """
    countries = _normalize_countries(countries)
    k = len(names)
    if len(countries) < 2:
        # Nothing to expand: hide the buttons and reset them so the group starts collapsed next time
        return [[]] * k, [None] * k, [{**_TOGGLE_STYLE, "display": "none"}] * k, [0] * k

    if sum(n or 0 for n in n_clicks) % 2 == 0:
        return [[]] * k, [f"▼ Show all {len(countries)} countries"] * k, [_TOGGLE_STYLE] * k, n_clicks

    extras = [_other_country_rows(name, countries[1:]) for name in names]
    return extras, ["▲ Hide other countries"] * k, [_TOGGLE_STYLE] * k, n_clicks


def _other_country_rows(name, others):
    """One labelled row of indicator figures per country in `others`."""
    build_row = _INDICATOR_ROWS[name]
    rows = []
    for country in others:
        figures = build_row([country])
        if isinstance(figures, go.Figure):
            figures = [figures]
        width = f"{100 / len(figures)}%"
        rows.append(
            html.Div(
                [
                    html.Div(["Indicators for: ", html.B(country)], style={**_HEADER_STYLE, "margin": "0.5rem 0.5rem 0 0.5rem"}),
                    html.Div(
                        [html.Div(dcc.Graph(figure=fig), style={"width": width, "box-sizing": "border-box"}) for fig in figures],
                        style={"display": "flex", "width": "99%", "flex-direction": "row"},
                    ),
                ],
                style={"border-top": "1px dashed lightgrey"},
            )
        )
    return rows


def _average_title(title, years, diff):
    """Keep `title` if the average covers `diff` years of data; otherwise name the real span,
    e.g. 'Average 2018–2024', plus the count of years if there are gaps inside it."""
    if not years or len(years) >= diff:
        return title
    first, last = min(years), max(years)
    span = f"Average {first}–{last}" if first != last else f"Average {first}"
    if len(years) < last - first + 1:
        span += f" ({len(years)} yrs)"
    return span


def indicator_plot(
    countries,
    measure,
    suffix=None,
    diff=20,
    pct=False,
    avg=False,
    title="Change in last 20 years",
    db=2,
    scale=None,
    geometric=False,
):
    """KPI indicator figure showing recent change or average for the first selected country.

    `suffix` is the unit shown after the number; keep it short, the number shrinks to fit.
    `scale` divides the value first, e.g. scale=1e9 with suffix=" bn US$".
    With avg=True, `geometric=True` gives the compounded average (for yearly growth rates,
    e.g. inflation), and the title names the actual years if fewer than `diff` had data.
    """
    countries = _normalize_countries(countries)
    if not countries:
        return _empty_figure(title=title, message="Select a country", height=200)

    if not avg:
        difference = abs_change(countries, measure, diff=diff, pct=pct, db=db)
    else:
        difference, years = mean(countries, measure, diff=diff, db=db, geometric=geometric)
        title = _average_title(title, years, diff)

    if difference is None or pd.isna(difference):
        return _empty_figure(title=title, message="No data available", height=200)

    if scale:
        difference = round(difference / scale, 2)

    number_cfg = {}
    if difference > 0 and not avg:
        # "+" marks a change; an average is a level, not a change
        number_cfg["prefix"] = "+"
    if suffix is not None:
        number_cfg["suffix"] = suffix

    fig = go.Figure(
        go.Indicator(
            mode="number",
            value=difference,
            number=number_cfg,
            title={"text": title},
        )
    )
    fig.update_layout(height=200)
    return fig


def abs_change_scatter(data_series, diff=20, pct=False, db=2):
    """Compute per-economy change over ~`diff` years for scatter plots."""
    data = _fetch_df(
        data_series,
        economy="all",
        numeric_time_keys=True,
        skip_aggs=True,
        mrv=diff,
        index="economy",
        columns="time",
        db=db,
    )
    if data.empty:
        return pd.Series(dtype=float, name="Difference")

    data = data.apply(pd.to_numeric, errors="coerce")
    # Ensure columns are sorted chronologically oldest -> newest
    data = data.reindex(sorted(data.columns), axis=1)
    if data.shape[1] < 2:
        return pd.Series(dtype=float, name="Difference")

    first = data.iloc[:, 0]
    last = data.iloc[:, -1]
    if not pct:
        change = last - first
    else:
        change = ((last - first) / first.replace(0, np.nan)) * 100
        change = change.round(2)
    change.name = "Difference"
    return change


def wb_scatter(
    x_series,
    y_series,
    countries=None,
    title=None,
    y_name=None,
    x_name=None,
    change_graph=False,
    pct=False,
    mrv=1,
    log_x=False,
    log_y=False,
    db=2,
    x_db=None,
    y_db=None,
):
    """Cross-country scatter plot comparing two World Bank indicators."""
    x_db = db if x_db is None else x_db
    y_db = db if y_db is None else y_db
    countries = _normalize_countries(countries)
    selected_codes = {code for c in countries if (code := _country_to_alpha3(c))}

    try:
        x_data = _fetch_df(
            x_series,
            economy="all",
            mrnev=1 if mrv in (None, 1) else None,
            mrv=None if mrv in (None, 1) else mrv,
            labels=True,
            skip_aggs=True,
            index="economy",
            columns="series",
            db=x_db,
        ).reset_index()

        if not change_graph:
            y_data = _fetch_df(
                y_series,
                economy="all",
                mrnev=1 if mrv in (None, 1) else None,
                mrv=None if mrv in (None, 1) else mrv,
                labels=True,
                skip_aggs=True,
                index="economy",
                columns="series",
                db=y_db,
            ).reset_index()
            y_col = y_series
            merged_data = x_data.merge(y_data[["economy", y_col]], on="economy", how="inner")
        else:
            y_diff = abs_change_scatter(y_series, pct=pct, diff=20, db=y_db).reset_index()
            y_col = "Difference"
            merged_data = x_data.merge(y_diff, on="economy", how="inner")
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError, KeyError):
        return _empty_figure(title=title, message="Unable to load scatter data")

    if merged_data.empty or x_series not in merged_data.columns or y_col not in merged_data.columns:
        return _empty_figure(title=title, message="No overlapping data available")

    merged_data[x_series] = pd.to_numeric(merged_data[x_series], errors="coerce")
    merged_data[y_col] = pd.to_numeric(merged_data[y_col], errors="coerce")
    merged_data = merged_data.dropna(subset=[x_series, y_col])

    if log_x:
        merged_data = merged_data[merged_data[x_series] > 0]
    if log_y:
        merged_data = merged_data[merged_data[y_col] > 0]

    if merged_data.empty:
        return _empty_figure(title=title, message="No valid data points to display")

    is_selected = merged_data["economy"].isin(selected_codes)
    not_selected = merged_data[~is_selected]
    selected = merged_data[is_selected]

    # Compact hover: the country, then x and y values; the axis titles name the metrics
    def hover_data(df):
        return np.column_stack([
            [_short_number(v) for v in df[x_series]],
            [_short_number(v) for v in df[y_col]],
        ])

    hovertemplate = "<b>%{text}</b><br>x: %{customdata[0]}<br>y: %{customdata[1]}<extra></extra>"

    fig = go.Figure()
    if not not_selected.empty:
        fig.add_trace(
            go.Scatter(
                x=not_selected[x_series],
                y=not_selected[y_col],
                mode="markers",
                name="Other countries",
                text=not_selected["Country"],
                customdata=hover_data(not_selected),
                marker=dict(color="navy", size=10, opacity=0.5),
                hovertemplate=hovertemplate,
            )
        )
    if not selected.empty:
        fig.add_trace(
            go.Scatter(
                x=selected[x_series],
                y=selected[y_col],
                mode="markers",
                name="Selected",
                text=selected["Country"],
                customdata=hover_data(selected),
                marker=dict(color="orange", size=16, opacity=0.95, line=dict(width=1.5, color="black")),
                hovertemplate=hovertemplate,
            )
        )

    if log_x:
        fig.update_xaxes(type="log")
    if log_y:
        fig.update_yaxes(type="log")

    fig.update_layout(
        title=title or "",
        yaxis_title=y_name,
        xaxis_title=x_name,
        hoverlabel=HOVERLABEL,
    )
    return fig


def map(series, title=None, log=False, db=2, mrv=1):
    """Choropleth world map for the most recent available values of a series.

    log=True colours countries on a log scale (symmetric log if any value is <= 0);
    the colour bar and hover keep showing real values.
    """
    try:
        data = _fetch_df(
            series,
            economy="all",
            mrnev=1,
            labels=True,
            skip_aggs=True,
            index="economy",
            columns="series",
            db=db,
        ).reset_index()
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return _empty_figure(title=title, message="Unable to load map data")

    if data.empty or series not in data.columns:
        return _empty_figure(title=title, message="No map data available")

    data[series] = pd.to_numeric(data[series], errors="coerce")
    data = data.dropna(subset=[series])

    if data.empty:
        return _empty_figure(title=title, message="No map data available")

    scale = _log_scale(data[series]) if log else None
    choropleth = dict(
        locations=data["economy"],
        z=data[series],
        text=data["Country"],
        colorscale="Greens",
        customdata=[_short_number(v) for v in data[series]],
        hovertemplate="<b>%{text}</b>: %{customdata}<extra></extra>",
    )
    if scale:
        choropleth.update(
            z=scale["transform"](data[series]),
            colorbar=dict(tickvals=scale["tickvals"], ticktext=scale["ticktext"], title=scale["label"]),
        )
    fig = go.Figure(data=go.Choropleth(**choropleth))
    fig.update_layout(
        hoverlabel=HOVERLABEL,
        title_text=title or "",
        margin=dict(l=60, r=60, t=50, b=50, autoexpand=True),
    )
    fig.update_geos(fitbounds="locations", visible=True, projection_type="natural earth")
    return fig


def hist(series, countries=None, title=None, series_name=None, log_x=False, db=2, mrv=1, bins=None):
    """Cross-country distribution histogram highlighting selected countries' percentiles."""
    countries = _normalize_countries(countries)
    try:
        data = _fetch_df(
            series,
            economy="all",
            mrnev=1,
            labels=True,
            skip_aggs=True,
            index="economy",
            columns="series",
            db=db,
        ).reset_index()
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return _empty_figure(title=title, message="Unable to load distribution data")

    if data.empty or series not in data.columns:
        return _empty_figure(title=title, message="No distribution data available")

    data[series] = pd.to_numeric(data[series], errors="coerce")
    data = data.dropna(subset=[series])

    if data.empty:
        return _empty_figure(title=title, message="No distribution data available")

    # log_x bins countries on a log scale (symmetric log if any value is <= 0); ticks stay in real units
    scale = _log_scale(data[series]) if log_x else None
    data["plot_val"] = scale["transform"](data[series]) if scale else data[series]

    data["rank"] = data[series].rank(pct=True) * 100

    hist_kwargs = {"x": data["plot_val"]}
    if bins:
        hist_kwargs["nbinsx"] = bins
    if scale:
        # bin edges are in log units, so show just the count on hover
        hist_kwargs["hovertemplate"] = "%{y} countries<extra></extra>"

    fig = go.Figure(data=[go.Histogram(**hist_kwargs)])

    for country_name in countries:
        code = _country_to_alpha3(country_name)
        if not code:
            continue
        match = data[data["economy"] == code]
        if match.empty:
            continue
        row = match.iloc[0]
        pct_rank = round(float(row["rank"]))
        fig.add_vline(
            x=row["plot_val"],
            annotation_text=f"{country_name}, {pct_rank}th percentile",
            annotation_position="top left",
            annotation_textangle=-90,
        )

    fig.update_layout(
        title=title or "",
        hoverlabel=HOVERLABEL,
    )
    x_label = series_name or series
    if scale:
        x_label = f"{x_label} ({scale['label']})"
        fig.update_xaxes(tickvals=scale["tickvals"], ticktext=scale["ticktext"])
    fig.update_xaxes(title=x_label)
    return fig


# ---------------------------------------------------------------------------
# Worldwide Governance Indicators (World Bank database 3)
# ---------------------------------------------------------------------------
WGI_DB = 3
# The six dimensions in the World Bank's own order, each with a fixed categorical colour
# (validated palette: never re-ordered, so a dimension keeps its colour whatever is shown)
WGI_DIMENSIONS = [
    ("VA", "Voice and Accountability", "#257de0"),
    ("PV", "Political Stability", "#f47230"),
    ("GE", "Government Effectiveness", "#00b894"),
    ("RQ", "Regulatory Quality", "#f2a600"),
    ("RL", "Rule of Law", "#ee7fac"),
    ("CC", "Control of Corruption", "#008a17"),
]
WGI_MAX_YEARS = 4   # facets; more than this makes each panel too short to read


def wgi_years():
    """Years with WGI scores, oldest first (biennial 1996-2002, yearly since)."""
    try:
        data = data_cache.get_series(f"GOV_WGI_{WGI_DIMENSIONS[0][0]}.SC", WGI_DB)
        return sorted(int(y) for y in data.dropna(subset=["value"])["year"].unique())
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError, OSError):
        return []


def _wgi_frame(codes, years):
    """Long frame: economy, year, dim, score, lb, ub, sources for the given economies and years."""
    parts = []
    for dim, _, _ in WGI_DIMENSIONS:
        stats = {}
        for stat, col in (("SC", "score"), ("SC_LB", "lb"), ("SC_UB", "ub"), ("SR", "sources")):
            s = data_cache.get_series(f"GOV_WGI_{dim}.{stat}", WGI_DB)
            s = s[s["economy"].isin(codes) & s["year"].isin(years)]
            stats[col] = s.set_index(["economy", "year"])["value"]
        df = pd.DataFrame(stats).dropna(subset=["score"]).reset_index()
        df["dim"] = dim
        parts.append(df)
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()


def _wgi_selection(countries, years):
    countries = _normalize_countries(countries)
    pairs = [(c, _country_to_alpha3(c)) for c in countries]
    pairs = [(c, code) for c, code in pairs if code]
    years = sorted({int(y) for y in (years or [])})[-WGI_MAX_YEARS:]
    return pairs, years


def wgi_bars(countries, years, show_ci=True):
    """Grouped bars of the six WGI governance scores (0-100): one group per country,
    one bar per dimension, one panel (facet) per selected year."""
    title = "Worldwide Governance Indicators: governance score (0-100, higher is better)"
    pairs, years = _wgi_selection(countries, years)
    if not pairs:
        return _empty_figure(title=title, message="Select one or more countries above", height=450)
    if not years:
        return _empty_figure(title=title, message="Select at least one year", height=450)
    try:
        data = _wgi_frame([code for _, code in pairs], years)
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return _empty_figure(title=title, message="Unable to load governance data right now", height=450)

    names = {code: name for name, code in pairs}
    x_order = [name for name, _ in pairs]
    subtitles = []
    for year in years:
        have = set(data.loc[data["year"] == year, "economy"])
        missing = [name for name, code in pairs if code not in have]
        subtitles.append(f"<b>{year}</b>" + (f"  ·  no data for {', '.join(missing)}" if missing else ""))

    fig = make_subplots(rows=len(years), cols=1, shared_xaxes=True, subplot_titles=subtitles,
                        vertical_spacing=0.12 / len(years))
    for row, year in enumerate(years, start=1):
        for dim, label, color in WGI_DIMENSIONS:
            d = data[(data["year"] == year) & (data["dim"] == dim)].copy()
            d["country"] = d["economy"].map(names)
            error_y = None
            if show_ci:
                error_y = dict(type="data", symmetric=False, array=d["ub"] - d["score"],
                               arrayminus=d["score"] - d["lb"], color="#6b6b6b", thickness=1, width=2)
            fig.add_trace(
                go.Bar(
                    x=d["country"], y=d["score"], name=label, legendgroup=dim, showlegend=row == 1,
                    marker=dict(color=color, line=dict(color="white", width=1)),
                    error_y=error_y,
                    customdata=np.column_stack([d["lb"], d["ub"], d["sources"].fillna(0)]) if len(d) else None,
                    hovertemplate=(f"<b>%{{x}}</b>, {year}<br>{label}: <b>%{{y:.1f}}</b> / 100"
                                   "<br>90% confidence interval: %{customdata[0]:.1f}–%{customdata[1]:.1f}"
                                   "<br>Combines %{customdata[2]:.0f} data sources<extra></extra>"),
                ),
                row=row, col=1,
            )
        fig.update_yaxes(range=[0, 100], dtick=25, gridcolor="#ececec", zeroline=False,
                         title_text="Score" if len(years) == 1 else None, row=row, col=1)
        fig.update_xaxes(categoryorder="array", categoryarray=x_order, row=row, col=1)

    fig.update_layout(
        title=title,
        barmode="group", bargap=0.25, bargroupgap=0.05, barcornerradius=4,
        plot_bgcolor="white", hoverlabel=HOVERLABEL,
        # legend at a fixed distance below the title, clear of the first panel's year label
        legend=dict(orientation="h", yref="container", y=1 - 84 / (200 + 300 * len(years)), yanchor="top",
                    xanchor="left", x=0, title_text=None),
        height=200 + 300 * len(years),
        margin=dict(t=145),
    )
    fig.update_annotations(font_size=13, xanchor="left", x=0)   # facet titles: left-aligned year
    return fig


def wgi_table(countries, years):
    """Plain table of the scores behind wgi_bars (the accessible, exact-value view)."""
    pairs, years = _wgi_selection(countries, years)
    if not pairs or not years:
        return html.P("Select countries and years to see the table.")
    try:
        data = _wgi_frame([code for _, code in pairs], years)
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return html.P("Unable to load governance data right now.")
    if data.empty:
        return html.P("No governance data for this selection.")
    wide = data.pivot_table(index=["economy", "year"], columns="dim", values="score")
    cell = {"padding": "0.2rem 0.6rem", "border-bottom": "1px solid #ececec", "text-align": "right"}
    header = [html.Th(h, style={**cell, "text-align": "left"}) for h in ("Country", "Year")]
    header += [html.Th(label, style=cell) for _, label, _ in WGI_DIMENSIONS]
    rows = []
    for name, code in pairs:
        for year in years:
            if (code, year) not in wide.index:
                continue
            vals = wide.loc[(code, year)]
            rows.append(html.Tr(
                [html.Td(name, style={**cell, "text-align": "left"}), html.Td(year, style={**cell, "text-align": "left"})]
                + [html.Td("–" if pd.isna(vals.get(dim)) else f"{vals[dim]:.1f}", style=cell) for dim, _, _ in WGI_DIMENSIONS]
            ))
    return html.Table([html.Thead(html.Tr(header)), html.Tbody(rows)],
                      style={"font-family": "Verdana, Arial", "font-size": "0.8rem", "border-collapse": "collapse"})


# ---------------------------------------------------------------------------
# Women, Business and the Law (single year so far: bars, not trends)
# ---------------------------------------------------------------------------
# The three pillars (overall index in WDI) with fixed categorical colours (first three
# validated slots); the ten topic scores behind each pillar are in database 14.
WBL_PILLARS = [
    ("LAW", "Legal Framework", "#257de0"),
    ("SFR", "Supportive Framework", "#f47230"),
    ("ENF", "Enforcement Perceptions", "#00b894"),
]
WBL_TOPICS = [
    ("SAF", "Safety"), ("MOB", "Mobility"), ("WRK", "Work"), ("PAY", "Pay"), ("MAR", "Marriage"),
    ("PAR", "Parenthood"), ("CHC", "Childcare"), ("ENT", "Entrepreneurship"), ("AST", "Assets"), ("PEN", "Pension"),
]


def _latest_values(series, db, codes):
    """economy -> (year, value) of the most recent non-empty value."""
    s = data_cache.get_series(series, db)
    s = s[s["economy"].isin(codes)].dropna(subset=["value"]).sort_values("year").groupby("economy").last()
    return s


def _wbl_frame(codes):
    """Rows: economy, pillar, year, score, then one column per topic (latest values)."""
    rows = []
    for pillar, _, _ in WBL_PILLARS:
        overall = _latest_values(f"GD_WBL_OVL_{pillar}", 2, codes)
        topics = {t: _latest_values(f"GD_WBL_{t}_{pillar}_T", 14, codes)["value"] for t, _ in WBL_TOPICS}
        for code in overall.index:
            row = {"economy": code, "pillar": pillar, "year": int(overall.at[code, "year"]),
                   "score": overall.at[code, "value"]}
            row.update({t: topics[t].get(code, np.nan) for t, _ in WBL_TOPICS})
            rows.append(row)
    return pd.DataFrame(rows)


def wbl_bars(countries):
    """Grouped bars: one group per country, one bar per WBL pillar (0-100); hover lists the ten topics."""
    title = "Women, Business and the Law (0-100, higher is better)"
    pairs, _ = _wgi_selection(countries, [])
    if not pairs:
        return _empty_figure(title=title, message="Select one or more countries above", height=450)
    try:
        data = _wbl_frame([code for _, code in pairs])
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return _empty_figure(title=title, message="Unable to load data right now", height=450)
    if data.empty:
        return _empty_figure(title=title, message=f"No information on {', '.join(c for c, _ in pairs)}", height=450)

    names = {code: name for name, code in pairs}
    years = sorted(data["year"].unique())
    title = f"{title}, {years[-1] if len(years) == 1 else f'{years[0]}–{years[-1]}'}"
    fig = go.Figure()
    for pillar, label, color in WBL_PILLARS:
        d = data[data["pillar"] == pillar]
        topic_lines = d.apply(lambda r: "<br>".join(
            f"   {name}: {'–' if pd.isna(r[t]) else f'{r[t]:.0f}'}" for t, name in WBL_TOPICS), axis=1)
        fig.add_trace(go.Bar(
            x=d["economy"].map(names), y=d["score"], name=label,
            marker=dict(color=color, line=dict(color="white", width=1)),
            customdata=np.column_stack([topic_lines]) if len(d) else None,
            hovertemplate=(f"<b>%{{x}}</b><br>{label} index: <b>%{{y:.1f}}</b> / 100"
                           "<br>Average of ten topic scores:<br>%{customdata[0]}<extra></extra>"),
        ))
    missing = [name for name, code in pairs if code not in set(data["economy"])]
    if missing:
        fig.add_annotation(x=0.01, y=1.0, xref="paper", yref="paper", xanchor="left", yanchor="bottom",
                           text=f"No data for: {', '.join(missing)}", showarrow=False, font=dict(size=11, color="gray"))
    fig.update_xaxes(categoryorder="array", categoryarray=[name for name, _ in pairs])
    fig.update_yaxes(range=[0, 100], dtick=25, gridcolor="#ececec", zeroline=False, title_text="Score")
    fig.update_layout(
        title=title, barmode="group", bargap=0.3, bargroupgap=0.05, barcornerradius=4,
        plot_bgcolor="white", hoverlabel=HOVERLABEL, height=480,
        legend=dict(orientation="h", yref="container", y=1 - 84 / 480, yanchor="top", xanchor="left", x=0),
        margin=dict(t=125),
    )
    return fig


def wbl_table(countries):
    """The pillar indices and their ten topic scores as a table (exact values behind wbl_bars)."""
    pairs, _ = _wgi_selection(countries, [])
    if not pairs:
        return html.P("Select countries to see the table.")
    try:
        data = _wbl_frame([code for _, code in pairs])
    except (data_cache.WorldBankAPIError, requests.RequestException, ValueError):
        return html.P("Unable to load data right now.")
    if data.empty:
        return html.P("No data for this selection.")
    cell = {"padding": "0.2rem 0.5rem", "border-bottom": "1px solid #ececec", "text-align": "right"}
    left = {**cell, "text-align": "left"}
    fmt = lambda v: "–" if pd.isna(v) else f"{v:.0f}"
    header = [html.Th("Country", style=left), html.Th("Pillar", style=left), html.Th("Index", style=cell)]
    header += [html.Th(name, style=cell) for _, name in WBL_TOPICS]
    rows = []
    for name, code in pairs:
        for pillar, label, _ in WBL_PILLARS:
            r = data[(data["economy"] == code) & (data["pillar"] == pillar)]
            if r.empty:
                continue
            r = r.iloc[0]
            rows.append(html.Tr([html.Td(name, style=left), html.Td(label, style=left),
                                 html.Td(html.B(f"{r['score']:.1f}"), style=cell)]
                                + [html.Td(fmt(r[t]), style=cell) for t, _ in WBL_TOPICS]))
    return html.Table([html.Thead(html.Tr(header)), html.Tbody(rows)],
                      style={"font-family": "Verdana, Arial", "font-size": "0.8rem", "border-collapse": "collapse"})
