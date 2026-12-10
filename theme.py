"""Site themes: the redesigned "modern" look (default) and the original "classic" look.

The visitor's choice lives in a `theme` cookie, set by the /theme/<name> route in app.py.
Because Dash builds layouts and runs callbacks inside a Flask request, both can read it.

The page files in pages/ still describe the classic layout, with inline styles. For the
modern theme, `modernize()` walks a copy of that layout and swaps the recurring inline
styles for CSS classes (styled in assets/modern.css, scoped under `.fx-modern`).
Styles it does not recognise are left alone, so new pages keep working in both themes;
to get the modern look for a new pattern, add a rule to `_classify()`.
"""
import copy
import re
import textwrap

import flask
from dash import dcc, html

COOKIE = "theme"
MODERN, CLASSIC = "modern", "classic"
THEMES = (MODERN, CLASSIC)

# ---- palette (kept in step with the CSS variables in assets/modern.css) ----
ORANGE = "#e8590c"
NAVY = "#14213d"
INK = "#1d2433"
MUTED = "#6b7280"
GRID = "#ece7e0"
FONT = "Neue Montreal, Inter, system-ui, -apple-system, Segoe UI, Roboto, sans-serif"
# Categorical order for lines: brand orange first. Validated with the dataviz palette
# checker (colour-blind and normal-vision separation of neighbouring series).
COLORWAY = ["#e8590c", "#1f5fbf", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# Sequential single-hue scale for maps (light = low, dark = high)
SEQUENTIAL = [[0, "#fff4e6"], [0.2, "#ffd8a8"], [0.45, "#ffa94d"], [0.7, "#f76707"], [0.88, "#c2410c"], [1, "#7c2d12"]]


def current():
    """Theme of the visitor behind the current request (modern outside a request)."""
    if not flask.has_request_context():
        return MODERN
    value = flask.request.cookies.get(COOKIE)
    return value if value in THEMES else MODERN


def is_modern():
    return current() == MODERN


def _is_touch_device():
    if not flask.has_request_context():
        return False
    ua = flask.request.headers.get("User-Agent", "")
    return bool(re.search(r"Mobi|Android|iPhone|iPad", ua))


# ---------------------------------------------------------------------------
# Figures
# ---------------------------------------------------------------------------

_TITLE_WIDTH = 48  # characters per line before a long chart title wraps (keeps titles on screen on phones)


def _wrap_title(text):
    if not text or "<br>" in text or len(text) <= _TITLE_WIDTH:
        return text
    return "<br>".join(textwrap.wrap(text, _TITLE_WIDTH))


def style_figure(fig):
    """Apply the modern look to a plotly figure. Values set explicitly by the chart win."""
    if not is_modern():
        return fig
    layout = fig.layout
    has_title = bool(layout.title and layout.title.text)
    fig.update_layout(
        colorway=COLORWAY,
        font=dict(family=FONT, color=INK, size=13),
        title=dict(x=0.5, xanchor="center", font=dict(size=17, color=INK)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, size=12, color=INK)),
    )
    # Charts that place their own legend (governance, gender law bars) also space their own title
    own_legend = layout.legend.y is not None
    if not own_legend:
        fig.update_layout(legend=dict(orientation="h", x=0.5, xanchor="center", y=1.0, yanchor="bottom",
                                      bgcolor="rgba(0,0,0,0)", font=dict(size=12)))
    title_lines = 0
    if has_title:
        if not own_legend:
            fig.update_layout(title_text=_wrap_title(layout.title.text))
        title_lines = layout.title.text.count("<br>") + 1
    if has_title and layout.height and layout.height <= 200:  # small tiles (e.g. an indicator with no data)
        fig.update_layout(title_font=dict(size=14, color=MUTED))
    trace_types = {t.type for t in fig.data}
    cartesian = not trace_types or bool(trace_types - {"indicator", "choropleth", "pie"})
    if layout.margin.t is None and cartesian:
        legend_rows = 1 if sum(t.showlegend is not False for t in fig.data) >= 2 else 0
        fig.update_layout(margin=dict(l=50, r=24, b=40, t=30 + 24 * title_lines + 28 * legend_rows))
    if cartesian:
        axis = dict(gridcolor=GRID, linecolor=GRID, zeroline=False, tickfont=dict(color=MUTED),
                    title_font=dict(color=MUTED, size=12))
        fig.update_xaxes(**axis)
        fig.update_yaxes(**axis)
    fig.update_traces(line=dict(width=2.5), marker=dict(size=6), selector=dict(type="scatter", mode="lines+markers"))
    fig.update_traces(marker=dict(color=ORANGE, line=dict(color="white", width=1)), selector=dict(type="histogram"))
    for trace in fig.data:
        if trace.type == "indicator":
            _style_indicator(trace)
    if trace_types == {"indicator"} and layout.margin.t is None:
        fig.update_layout(margin=dict(l=8, r=8, t=56, b=24))
    # Horizontal colour bar under the map, so the map gets the full width (matters on phones)
    fig.update_traces(colorscale=SEQUENTIAL, marker_line_color="white", marker_line_width=0.5,
                      colorbar=dict(orientation="h", x=0.5, xanchor="center", y=-0.02, yanchor="top",
                                    thickness=12, len=0.7, outlinewidth=0, title_side="top"),
                      selector=dict(type="choropleth"))
    if "choropleth" in trace_types:
        fig.update_layout(margin=dict(l=8, r=8, t=30 + 24 * title_lines, b=60))
    fig.update_geos(bgcolor="rgba(0,0,0,0)", showframe=False, landcolor="#f1ede7",
                    coastlinecolor="#d6cfc4", showocean=False, lakecolor="white")
    for shape in fig.layout.shapes or ():  # histogram percentile lines
        if shape.type == "line" and shape.line.color is None:
            shape.line.color = NAVY
            shape.line.dash = "dot"
    if _is_touch_device():
        # A one-finger drag on a chart would zoom instead of scrolling the page
        fig.update_layout(dragmode=False)
    return fig


_INDICATOR_NUMBER_SIZE = 34
_INDICATOR_TEXT_WIDTH = 165   # px the number may take: fits the narrowest tiles (two per row on a phone)
_UNIT_IN_TITLE = 6            # units longer than this ("per 100 workers") go under the title instead


def _style_indicator(trace):
    """Big number, with long units moved to a small line under the title so the tile never overflows."""
    number = trace.number
    suffix = number.suffix or ""
    if len(suffix.strip()) > _UNIT_IN_TITLE:
        unit = suffix.strip()
        trace.title.text = f"{trace.title.text or ''}<br><span style='font-size:12px'>{unit}</span>"
        suffix = ""
        number.suffix = None
    # Rough width of the rendered number: about 0.56 em per character in this font
    value = "" if trace.value is None else f"{abs(trace.value):.4g}"
    chars = len(number.prefix or "") + len(value) + len(suffix) + (1 if (trace.value or 0) < 0 else 0)
    size = min(_INDICATOR_NUMBER_SIZE, int(_INDICATOR_TEXT_WIDTH / (0.56 * max(chars, 1))))
    trace.update(number_font=dict(color=INK, family=FONT, size=max(size, 16)),
                 title_font=dict(color=MUTED, size=14))


def themed(func):
    """Decorator for figure-building functions: style the returned figure for the visitor's theme."""
    from functools import wraps

    @wraps(func)
    def wrapper(*args, **kwargs):
        return style_figure(func(*args, **kwargs))
    return wrapper


def scatter_colors():
    """(other countries, selected countries) marker styles for cross-country scatter plots."""
    if is_modern():
        return (dict(color="#9aa7bd", size=9, opacity=0.55, line=dict(width=0)),
                dict(color=ORANGE, size=15, opacity=1, line=dict(width=2, color="white")))
    return (dict(color="navy", size=10, opacity=0.5),
            dict(color="orange", size=16, opacity=0.95, line=dict(width=1.5, color="black")))


# ---------------------------------------------------------------------------
# Layouts
# ---------------------------------------------------------------------------

_GRAPH_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"]}
_GRID_ROWS = {"1 / 2": "fx-grid-top", "2 / 3": "fx-grid-bottom", "1 / 3": "fx-grid-tall"}


def _add_class(component, *classes):
    classes = [c for c in classes if c]
    if not classes:
        return
    existing = (getattr(component, "className", None) or "").split()
    component.className = " ".join(dict.fromkeys(existing + classes))


def _classify(component, style):
    """Return (classes, remaining_style) for one component, from its classic inline style."""
    s = {k: str(v).replace(" ", "").lower() for k, v in style.items()}
    rest = {k: v for k, v in style.items() if k not in ("font-family", "color") or s.get(k) not in ("verdana,arial", "navy", "gray")}

    if "flex_direction" in s:                                  # page tab bar
        return ["fx-tabs"], {}
    if s.get("text-align") == "center" and s.get("border") == "1pxsolidblack":   # one tab (plotting.section_tabs)
        return ["fx-tab", "fx-tab-active" if s.get("background-color") == "orange" else ""], {}
    if s.get("border") == "1pxsolidblack":                     # chart card
        if "grid-row" in s:
            return ["fx-card", _GRID_ROWS.get(style["grid-row"], "")], {}
        if s.get("width") == "49.5%":
            return ["fx-card", "fx-card-half"], {}
        return ["fx-card"], {}
    if s.get("display") == "grid":
        return ["fx-grid"], {}
    if s.get("display") == "flex" and s.get("flex-direction") == "row":   # row of indicators
        return ["fx-ind-row"], {}
    if s.get("display") == "inline-block" and s.get("width") in ("33.3%", "49.5%"):
        return ["fx-ind-cell"], {}
    if s.get("justify-content") == "space-between" and "padding-right" in s:   # plotting.controls_row
        return ["fx-controls"], {}
    if s.get("font-size") == "0.75rem":                        # data source line
        return ["fx-source"], {}
    if s.get("text-decoration") == "none":
        return [], {}
    return [], rest


def _is_note(component, style):
    """Explanatory text block (several paragraphs above or below a chart)."""
    return isinstance(component, html.Div) and style.get("font-size") == "0.85rem" and "padding" in style


def _transform(component):
    if isinstance(component, (list, tuple)):
        # Spacer <br>s between blocks go (CSS spaces them); line breaks inside running text stay
        in_text = any(isinstance(c, str) for c in component)
        out = []
        for child in component:
            if isinstance(child, html.Br) and not in_text:
                continue
            out.append(_transform(child))
        return out
    if not hasattr(component, "to_plotly_json"):
        return component  # str / number

    style = getattr(component, "style", None) or {}
    if _is_note(component, style):
        body = html.Div(_transform(component.children), className="fx-note-body")
        return html.Details([html.Summary("About this data"), body], className="fx-note")

    classes, rest = _classify(component, style)
    if hasattr(component, "style") and style:
        component.style = rest or None
    _add_class(component, *classes)

    if isinstance(component, html.H1) or isinstance(component, html.H3):
        _add_class(component, "fx-section-title" if isinstance(component, html.H1) else "fx-subsection-title")
    if isinstance(component, html.Div) and "p-5" in (getattr(component, "className", None) or ""):   # about page
        component.className = "fx-card fx-prose"
    if isinstance(component, dcc.Graph):
        component.config = {**_GRAPH_CONFIG, **(getattr(component, "config", None) or {})}
    if isinstance(component, dcc.RadioItems):
        _add_class(component, "fx-segmented")
    if isinstance(component, dcc.Checklist):
        _add_class(component, "fx-check")
    if isinstance(component, dcc.Loading):
        component.color = ORANGE
    if type(component).__name__ == "ToggleSwitch":
        component.color = ORANGE
        _add_class(component, "fx-switch")

    children = getattr(component, "children", None)
    if children is not None:
        component.children = _transform(children)
        kids = component.children if isinstance(component.children, list) else [component.children]
        if any("fx-card-half" in (getattr(k, "className", "") or "") for k in kids):
            _add_class(component, "fx-pair")   # wrapper of two side-by-side cards
    return component


def modernize(layout):
    """Modern-theme copy of a classic page layout (the original is left untouched)."""
    page = _transform(copy.deepcopy(layout))
    _add_class(page, "fx-page")
    return page


def themed_page(classic_layout):
    """Page layout function serving the classic layout or its modern conversion per visitor.

    The conversion is cached: layouts are static, only callbacks fill them with data.
    """
    cache = {}

    def layout(**_):
        if not is_modern():
            return classic_layout() if callable(classic_layout) else classic_layout
        if callable(classic_layout):
            return modernize(classic_layout())
        if "page" not in cache:
            cache["page"] = modernize(classic_layout)
        return cache["page"]
    return layout
