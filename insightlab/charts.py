"""Plotly figure builders for InsightLab.

Each function takes tidy data and returns a styled, self-contained Figure.
The Streamlit app renders them with Plotly's own theme disabled so the fonts,
grid lines and spacing stay consistent across pages.
"""

from __future__ import annotations

import html
import math
from typing import Any

import numpy as np
import pandas as pd
import plotly.graph_objects as go

from .theme import COLORS, FONT_STACK, format_compact, format_full

PRIMARY = "#2563EB"
TEAL = "#0D9488"
ROSE = "#E11D48"
AMBER = "#D97706"
TEXT_DARK = "#334155"
TEXT_MUTED = "#7C8BA1"


# ---------------------------------------------------------------------------
# Layout helpers
# ---------------------------------------------------------------------------


def _safe(text: Any) -> str:
    """Make a label safe inside a Plotly hovertemplate string."""
    return html.escape(str(text)).replace("{", "(").replace("}", ")")


def _tick_text(value: float, step: float, suffix: str = "") -> str:
    text = format_compact(value, suffix)
    if step > 0 and step < 1 and abs(value) < 10_000:
        decimals = min(5, max(0, int(math.ceil(-math.log10(step))) + 1))
        text = f"{value:,.{decimals}f}".rstrip("0").rstrip(".") + suffix
    return text


def _nice_step(raw: float) -> float:
    if not math.isfinite(raw) or raw <= 0:
        return 1.0
    exponent = math.floor(math.log10(raw))
    fraction = raw / (10**exponent)
    for candidate in (1.0, 2.0, 2.5, 5.0, 10.0):
        if fraction <= candidate + 1e-12:
            return candidate * (10**exponent)
    return 10 ** (exponent + 1)


def _tick_axis(values: Any, *, suffix: str = "", include_zero: bool = False, target: int = 5) -> tuple[list[float], list[str], float, float]:
    """Nice numeric ticks and a compact range, with Chinese 万/亿 tick labels."""
    numbers = pd.to_numeric(pd.Series(list(values)), errors="coerce").dropna().astype(float)
    if numbers.empty:
        numbers = pd.Series([0.0, 1.0])
    vmin, vmax = float(numbers.min()), float(numbers.max())
    if include_zero:
        vmin, vmax = min(0.0, vmin), max(0.0, vmax)
    if vmax == vmin:
        pad = abs(vmax) * 0.25 if vmax != 0 else 1.0
        vmin, vmax = vmin - pad, vmax + pad
    step = _nice_step((vmax - vmin) / max(2, target - 1))
    low = math.floor((vmin + step * 1e-9) / step) * step
    high = math.ceil((vmax - step * 1e-9) / step) * step
    if high <= low:
        high = low + step
    count = int(round((high - low) / step))
    if count > 12:
        step = _nice_step((vmax - vmin) / max(2, target - 1) * 1.15)
        low = math.floor((vmin + step * 1e-9) / step) * step
        high = math.ceil((vmax - step * 1e-9) / step) * step
        count = int(round((high - low) / step))
    ticks = [float(low + i * step) for i in range(count + 1)]
    labels = [_tick_text(value, step, suffix) for value in ticks]
    if len(set(labels)) < len(labels):
        # Compact labels collide when a huge baseline has tiny changes.
        if step >= 1:
            labels = [f"{value:,.0f}{suffix}" for value in ticks]
        else:
            decimals = min(8, max(1, int(math.ceil(-math.log10(step)))))
            labels = [f"{value:,.{decimals}f}{suffix}" for value in ticks]
    return ticks, labels, float(low), float(high)


def _axis(
    *,
    title: str | None = None,
    show_grid: bool = False,
    category: bool = False,
    tickvals: list[float] | None = None,
    ticktext: list[str] | None = None,
    axis_range: list[float] | None = None,
) -> dict[str, Any]:
    axis: dict[str, Any] = {
        "showgrid": show_grid,
        "gridcolor": "#EAF0F6",
        "gridwidth": 1,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "tickfont": {"size": 11, "color": TEXT_MUTED},
        "automargin": True,
        "title": {"text": title or "", "font": {"size": 11, "color": "#8A9AAE"}, "standoff": 8},
        "separatethousands": True,
    }
    if category:
        axis.update({"type": "category", "showgrid": False})
    if tickvals is not None:
        axis.update({"tickmode": "array", "tickvals": tickvals, "ticktext": ticktext or [str(v) for v in tickvals]})
    if axis_range is not None:
        axis["range"] = axis_range
    return axis


def _base_figure(height: int, margin: dict[str, int] | None = None) -> go.Figure:
    fig = go.Figure()
    fig.update_layout(
        height=height,
        margin=margin or {"l": 12, "r": 16, "t": 14, "b": 14},
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"family": FONT_STACK, "size": 12, "color": "#475569"},
        showlegend=False,
        hoverlabel={"bgcolor": "#0F172A", "font": {"family": FONT_STACK, "size": 12, "color": "#FFFFFF"}, "bordercolor": "rgba(0,0,0,0)"},
        modebar={"orientation": "h"},
        dragmode="pan",
    )
    return fig


def _shorten(label: Any, limit: int) -> str:
    text = str(label)
    return text if len(text) <= limit else text[: max(1, limit - 1)] + "…"


def _group_label(value: Any, time_grain: str | None = None) -> str:
    if isinstance(value, pd.Timestamp):
        if time_grain == "month":
            return value.strftime("%Y-%m")
        if time_grain == "quarter":
            return f"{value.year} Q{value.quarter}"
        return value.strftime("%Y-%m-%d")
    return str(value)


def _empty_figure(message: str, height: int = 260) -> go.Figure:
    fig = _base_figure(height)
    fig.update_layout(
        xaxis={"visible": False},
        yaxis={"visible": False},
        annotations=[
            {
                "text": html.escape(message),
                "xref": "paper",
                "yref": "paper",
                "x": 0.5,
                "y": 0.5,
                "showarrow": False,
                "font": {"family": FONT_STACK, "size": 13, "color": "#8A9AAE"},
            }
        ],
    )
    return fig


# ---------------------------------------------------------------------------
# Bar charts
# ---------------------------------------------------------------------------


def bar_figure(
    data: pd.DataFrame,
    *,
    value_label: str,
    category_label: str | None = None,
    horizontal: bool = False,
    unit: str = "",
    time_grain: str | None = None,
    height: int = 320,
) -> go.Figure:
    """Single-hue ranked bars; use horizontal=True for long category labels."""
    if data is None or data.empty:
        return _empty_figure("当前条件下没有可展示的数据", height)
    work = data[["group", "value"]].dropna(subset=["group", "value"]).copy()
    if work.empty:
        return _empty_figure("当前条件下没有可展示的数据", height)
    work["value"] = pd.to_numeric(work["value"], errors="coerce")
    work = work.dropna(subset=["value"])
    if work.empty:
        return _empty_figure("当前条件下没有可展示的数据", height)
    full_labels = [_group_label(value, time_grain) for value in work["group"]]
    values = work["value"].astype(float).to_list()
    max_chars = 19 if horizontal else 11
    display_labels = [_shorten(label, max_chars) for label in full_labels]
    colors = [
        ROSE if value < 0 else (PRIMARY if index == 0 else "#91B7F6")
        for index, value in enumerate(values)
    ]
    text_labels = [format_compact(value, unit) for value in values]
    custom = [[label, format_full(value) + unit] for label, value in zip(full_labels, values)]
    tickvals, ticktext, low, high = _tick_axis(values, suffix=unit, include_zero=True)
    pad = max(high - low, 1e-9)
    extended_high = high + 0.14 * pad if high > 0 else high
    extended_low = low - 0.08 * pad if low < 0 else low
    hover = f"%{{customdata[0]}}<br>{_safe(value_label)}: %{{customdata[1]}}<extra></extra>"

    fig = _base_figure(
        height,
        {"l": 12, "r": 22, "t": 16, "b": 42} if not horizontal else {"l": 12, "r": 24, "t": 10, "b": 42},
    )
    if horizontal:
        fig.add_trace(
            go.Bar(
                x=values,
                y=display_labels,
                orientation="h",
                marker={"color": colors, "line": {"width": 0}},
                text=text_labels,
                textposition="outside",
                cliponaxis=False,
                textfont={"size": 11, "color": "#475569"},
                customdata=custom,
                hovertemplate=hover,
            )
        )
        fig.update_layout(
            xaxis=_axis(title=value_label, show_grid=True, tickvals=tickvals, ticktext=ticktext, axis_range=[extended_low, extended_high]),
            yaxis=_axis(category=True),
            bargap=0.36,
        )
        fig.update_yaxes(autorange="reversed", categoryorder="array", categoryarray=display_labels)
    else:
        fig.add_trace(
            go.Bar(
                x=display_labels,
                y=values,
                marker={"color": colors, "line": {"width": 0}},
                text=text_labels,
                textposition="outside",
                cliponaxis=False,
                textfont={"size": 11, "color": "#475569"},
                customdata=custom,
                hovertemplate=hover,
            )
        )
        fig.update_layout(
            xaxis=_axis(title=category_label, category=True),
            yaxis=_axis(title=value_label, show_grid=True, tickvals=tickvals, ticktext=ticktext, axis_range=[extended_low, extended_high]),
            bargap=0.4,
        )
    fig.update_xaxes(tickfont={"size": 10.5, "color": TEXT_MUTED})
    fig.update_yaxes(tickfont={"size": 11, "color": TEXT_MUTED})
    return fig


# ---------------------------------------------------------------------------
# Line charts
# ---------------------------------------------------------------------------


def line_figure(
    data: pd.DataFrame,
    *,
    value_label: str,
    date_label: str | None = None,
    unit: str = "",
    date_tickformat: str | None = None,
    height: int = 330,
) -> go.Figure:
    """Time trend with a soft area fill and markers for small series."""
    if data is None or data.empty:
        return _empty_figure("当前条件下没有时间序列数据", height)
    work = data[["group", "value"]].dropna().copy()
    if work.empty:
        return _empty_figure("当前条件下没有时间序列数据", height)
    work["value"] = pd.to_numeric(work["value"], errors="coerce")
    work = work.dropna(subset=["value"])
    if work.empty:
        return _empty_figure("当前条件下没有时间序列数据", height)
    x = [pd.Timestamp(value) if not isinstance(value, (int, float)) else value for value in work["group"]]
    values = work["value"].astype(float).to_list()
    custom = [[format_full(value) + unit, f"{pd.Timestamp(value):%Y-%m-%d}"] for value, value_raw in zip(values, work["group"])]
    tickvals, ticktext, low, high = _tick_axis(values, suffix=unit)
    if high == low:
        high = low + 1
    pad = (high - low) * 0.08
    hover = f"%{{x|%Y-%m-%d}}<br>{_safe(value_label)}: %{{customdata[0]}}<extra></extra>"
    fig = _base_figure(height, {"l": 12, "r": 20, "t": 20, "b": 34})
    fig.add_trace(
        go.Scatter(
            x=x,
            y=values,
            mode="lines+markers",
            line={"color": PRIMARY, "width": 2.8, "shape": "linear"},
            marker={"size": 6.5, "color": "#FFFFFF", "line": {"color": PRIMARY, "width": 2.2}},
            fill="tozeroy",
            fillcolor="rgba(37, 99, 235, 0.075)",
            customdata=custom,
            hovertemplate=hover,
            name=str(value_label),
        )
    )
    if len(values) == 1:
        fig.update_xaxes(nticks=1)
    xaxis = {
        "showgrid": False,
        "zeroline": False,
        "showline": False,
        "ticks": "",
        "tickfont": {"size": 10.5, "color": TEXT_MUTED},
        "automargin": True,
        "title": {"text": date_label or "", "font": {"size": 11, "color": "#8A9AAE"}, "standoff": 6},
    }
    if date_tickformat:
        xaxis["tickformat"] = date_tickformat
    fig.update_layout(
        xaxis=xaxis,
        yaxis=_axis(title=value_label, show_grid=True, tickvals=tickvals, ticktext=ticktext, axis_range=[low - pad, high + pad]),
        hovermode="x unified",
    )
    return fig


# ---------------------------------------------------------------------------
# Histograms
# ---------------------------------------------------------------------------


def histogram_figure(
    values: pd.Series | list[float],
    *,
    value_label: str,
    bins: int = 30,
    unit: str = "",
    height: int = 330,
) -> go.Figure:
    numeric = pd.to_numeric(pd.Series(values), errors="coerce").dropna().astype(float)
    if numeric.empty:
        return _empty_figure("当前条件下没有有效的数值", height)
    n_bins = int(min(max(bins, 5), 100))
    counts, edges = np.histogram(numeric.to_numpy(), bins=n_bins)
    widths = np.diff(edges)
    centers = edges[:-1] + widths / 2
    ranges = [f"{format_compact(edges[i], unit)} – {format_compact(edges[i + 1], unit)}" for i in range(len(centers))]
    tickvals, ticktext, low, high = _tick_axis(numeric, suffix=unit)
    y_ticks, y_text, _, y_high = _tick_axis(counts, include_zero=True)
    fig = _base_figure(height, {"l": 12, "r": 18, "t": 26, "b": 42})
    fig.add_trace(
        go.Bar(
            x=centers,
            y=counts,
            width=widths * 0.94,
            marker={"color": "#6EA2F5", "line": {"color": "#FFFFFF", "width": 0.7}},
            customdata=[[item] for item in ranges],
            hovertemplate="%{customdata[0]}<br>记录数: %{y}<extra></extra>",
            name="记录数",
        )
    )
    mean = float(numeric.mean())
    fig.add_vline(
        x=mean,
        line={"color": AMBER, "width": 1.6, "dash": "dash"},
        annotation={"text": f"均值 {format_compact(mean, unit)}", "font": {"size": 11, "color": "#B45309"}, "bgcolor": "rgba(255,247,237,.88)", "borderpad": 3},
        annotation_position="top right",
    )
    fig.update_layout(
        xaxis=_axis(title=value_label, show_grid=False, tickvals=tickvals, ticktext=ticktext, axis_range=[low, high]),
        yaxis=_axis(title="记录数", show_grid=True, tickvals=y_ticks, ticktext=y_text, axis_range=[0, y_high]),
        bargap=0.03,
    )
    return fig


# ---------------------------------------------------------------------------
# Scatter plots
# ---------------------------------------------------------------------------


def _color_groups(series: pd.Series) -> pd.Series:
    text = series.astype("string").fillna("未分组")
    # Avoid duplicate/none labels and keep legend entries human-friendly.
    def render(value: Any) -> str:
        if value == "True":
            return "是"
        if value == "False":
            return "否"
        return str(value)

    return text.map(render)


def scatter_figure(
    data: pd.DataFrame,
    *,
    x: str,
    y: str,
    color: str | None = None,
    x_label: str | None = None,
    y_label: str | None = None,
    height: int = 380,
    show_trend: bool = True,
) -> go.Figure:
    """Scatter (or bubble-free grouped scatter) with an optional OLS trend line."""
    if data is None or data.empty:
        return _empty_figure("当前条件下没有有效的数值对", height)
    work = data.dropna(subset=[x, y]).copy()
    if work.empty:
        return _empty_figure("当前条件下没有有效的数值对", height)
    work[x] = pd.to_numeric(work[x], errors="coerce").astype(float)
    work[y] = pd.to_numeric(work[y], errors="coerce").astype(float)
    work = work.dropna(subset=[x, y])
    if work.empty:
        return _empty_figure("当前条件下没有有效的数值对", height)
    x_title = x_label or x
    y_title = y_label or y
    xticks, xtext, xlow, xhigh = _tick_axis(work[x])
    yticks, ytext, ylow, yhigh = _tick_axis(work[y])
    n = len(work)
    size = 9 if n <= 180 else (7.5 if n <= 1200 else 5.5)
    opacity = 0.72 if n <= 1200 else 0.48
    fig = _base_figure(height, {"l": 12, "r": 18, "t": 14, "b": 42})

    legend_items: list[str] = []
    if color and color in work.columns and work[color].notna().any():
        groups = _color_groups(work[color])
        counts = groups.value_counts()
        keep = list(counts.head(7).index)
        if len(counts) > 7:
            groups = groups.where(groups.isin(keep), "其他分组")
            order = keep + ["其他分组"]
        else:
            order = keep
        for index, name in enumerate(order):
            subset = work[groups == name]
            if subset.empty:
                continue
            legend_items.append(str(name))
            fig.add_trace(
                go.Scatter(
                    x=subset[x],
                    y=subset[y],
                    mode="markers",
                    name=str(name),
                    marker={
                        "size": size,
                        "color": COLORS[index % len(COLORS)],
                        "opacity": opacity,
                        "line": {"width": 0.8, "color": "#FFFFFF"},
                    },
                    hovertemplate=(
                        f"<b>{_safe(name)}</b><br>{_safe(x_title)}: %{{x:,.2f}}<br>{_safe(y_title)}: %{{y:,.2f}}<extra></extra>"
                    ),
                    showlegend=True,
                )
            )
    else:
        fig.add_trace(
            go.Scatter(
                x=work[x],
                y=work[y],
                mode="markers",
                name="",
                marker={"size": size, "color": PRIMARY, "opacity": opacity * 0.86, "line": {"width": 0.7, "color": "#FFFFFF"}},
                hovertemplate=f"{_safe(x_title)}: %{{x:,.2f}}<br>{_safe(y_title)}: %{{y:,.2f}}<extra></extra>",
            )
        )

    if show_trend and n >= 3 and work[x].nunique() >= 2 and work[y].nunique() >= 2:
        slope, intercept = np.polyfit(work[x].to_numpy(dtype=float), work[y].to_numpy(dtype=float), 1)
        if math.isfinite(slope) and math.isfinite(intercept):
            line_x = [float(work[x].min()), float(work[x].max())]
            line_y = [float(intercept + slope * value) for value in line_x]
            fig.add_trace(
                go.Scatter(
                    x=line_x,
                    y=line_y,
                    mode="lines",
                    name="线性趋势",
                    line={"color": "#475569", "width": 1.7, "dash": "dash"},
                    hoverinfo="skip",
                    showlegend=bool(legend_items),
                )
            )

    if legend_items:
        fig.update_layout(
            showlegend=True,
            legend={
                "orientation": "h",
                "yanchor": "bottom",
                "y": 1.015,
                "xanchor": "left",
                "x": 0,
                "font": {"size": 10.5, "color": "#64748B"},
                "bgcolor": "rgba(0,0,0,0)",
                "itemsizing": "constant",
            },
            margin={"l": 12, "r": 18, "t": 48, "b": 42},
        )
    fig.update_layout(
        xaxis=_axis(title=x_title, show_grid=True, tickvals=xticks, ticktext=xtext, axis_range=[xlow, xhigh]),
        yaxis=_axis(title=y_title, show_grid=True, tickvals=yticks, ticktext=ytext, axis_range=[ylow, yhigh]),
        hovermode="closest",
    )
    return fig


# ---------------------------------------------------------------------------
# Correlation heatmap
# ---------------------------------------------------------------------------


def heatmap_figure(matrix: pd.DataFrame, height: int | None = None) -> go.Figure:
    """Diverging blue/white/rose heatmap with cell annotations."""
    if matrix is None or matrix.empty:
        return _empty_figure("选择至少两个有效数值字段后生成相关矩阵", 360)
    columns = [str(column) for column in matrix.columns]
    count = len(columns)
    z_values = matrix.to_numpy(dtype=float)
    custom = [
        ["—" if not np.isfinite(value) else f"r = {value:.2f}" for value in row]
        for row in z_values
    ]
    fig = _base_figure(
        height or max(370, 250 + count * 25),
        {"l": 12, "r": 12, "t": 14, "b": 54 if count > 4 else 38},
    )
    fig.add_trace(
        go.Heatmap(
            z=z_values,
            x=columns,
            y=columns,
            zmin=-1,
            zmax=1,
            colorscale=[
                [0.0, "#B91C1C"],
                [0.18, "#E36A6A"],
                [0.36, "#F6B4B4"],
                [0.5, "#F8FAFC"],
                [0.64, "#BBD3FC"],
                [0.82, "#5B92EE"],
                [1.0, "#1D4ED8"],
            ],
            xgap=3,
            ygap=3,
            hoverongaps=False,
            customdata=custom,
            hovertemplate="<b>%{x}</b> × <b>%{y}</b><br>%{customdata}<extra></extra>",
            colorbar={
                "thickness": 8,
                "len": 0.78,
                "outlinewidth": 0,
                "tickvals": [-1, -0.5, 0, 0.5, 1],
                "tickfont": {"size": 10, "color": TEXT_MUTED},
                "title": {"text": "r", "side": "right", "font": {"size": 11, "color": TEXT_MUTED}},
                "x": 1.02,
            },
        )
    )
    for row_index, row_name in enumerate(columns):
        for col_index, col_name in enumerate(columns):
            value = float(z_values[row_index, col_index])
            label = "—" if not np.isfinite(value) else f"{value:.2f}"
            fig.add_annotation(
                x=col_name,
                y=row_name,
                text=label,
                showarrow=False,
                font={"size": 11, "color": "#FFFFFF" if np.isfinite(value) and abs(value) >= 0.68 else TEXT_DARK, "family": FONT_STACK},
            )
    fig.update_layout(
        xaxis={
            "type": "category",
            "side": "bottom",
            "showgrid": False,
            "showline": False,
            "zeroline": False,
            "ticks": "",
            "tickangle": -27 if count > 4 else 0,
            "tickfont": {"size": 11, "color": "#475569"},
            "automargin": True,
        },
        yaxis={
            "type": "category",
            "autorange": "reversed",
            "showgrid": False,
            "showline": False,
            "zeroline": False,
            "ticks": "",
            "tickfont": {"size": 11, "color": "#475569"},
            "automargin": True,
        },
    )
    return fig
