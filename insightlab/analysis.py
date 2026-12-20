"""Framework-free analysis helpers used by the Streamlit pages."""

from __future__ import annotations

import math
import re
from typing import Any

import numpy as np
import pandas as pd

from .data import DataSchema

AGG_LABELS = {
    "sum": "求和",
    "mean": "平均值",
    "median": "中位数",
    "max": "最大值",
    "count": "非空计数",
}
AGG_OPTIONS = list(AGG_LABELS)
TIME_GRAIN_LABELS = {"auto": "自动", "day": "按日", "week": "按周", "month": "按月", "quarter": "按季"}

_MONEY_RATE = re.compile(r"率|占比|比例|ratio|rate|percent|%", re.I)
_ROLE_ALIASES = {
    "revenue": ["销售额", "营业收入", "营业额", "营收", "收入", "成交额", "销售金额", "gmv", "sales", "revenue", "amount"],
    "profit": ["利润", "毛利", "净利", "profit", "margin"],
    "cost": ["成本", "cost", "cogs"],
    "quantity": ["销售数量", "销量", "数量", "件数", "quantity", "qty", "units"],
    "price": ["单价", "销售价", "售价", "价格", "unitprice", "price"],
}


# ---------------------------------------------------------------------------
# Semantic roles (best effort; all charts also let the user pick columns)
# ---------------------------------------------------------------------------


def _normalise(name: str) -> str:
    return re.sub(r"[\s_\-（）()\[\]【】]", "", str(name).casefold())


def detect_roles(frame: pd.DataFrame, schema: DataSchema) -> dict[str, str | None]:
    numeric = schema.numeric
    roles: dict[str, str | None] = {key: None for key in _ROLE_ALIASES}
    for role, aliases in _ROLE_ALIASES.items():
        for alias in aliases:
            match = None
            for column in numeric:
                if roles[role] is not None and roles[role] != column:
                    continue
                if column in roles.values():
                    continue
                if _normalise(alias) in _normalise(column):
                    if role in {"revenue", "profit", "cost", "quantity", "price"} and _MONEY_RATE.search(column):
                        continue
                    match = column
                    break
            if match is not None:
                roles[role] = match
                break

    roles["primary"] = roles["revenue"] or roles["profit"] or (numeric[0] if numeric else None)
    if roles["profit"] and roles["profit"] != roles["primary"]:
        secondary = roles["profit"]
    elif roles["cost"] and roles["cost"] != roles["primary"]:
        secondary = roles["cost"]
    else:
        secondary = next((c for c in numeric if c not in {roles["primary"], roles["price"]}), None)
        if secondary == roles["primary"]:
            secondary = None
    roles["secondary"] = secondary

    dates = schema.datetime
    roles["date"] = next((c for c in dates if "日期" in c or re.search(r"date", c, re.I)), dates[0] if dates else None)
    category_candidates = schema.low_cardinality
    roles["category"] = next(
        (c for c in category_candidates if re.search(r"品类|类别|分类|类型|category|type", c, re.I)),
        category_candidates[0] if category_candidates else None,
    )
    roles["order_id"] = next(
        (c for c in schema.identifiers if re.search(r"订单|order", c, re.I)),
        None,
    )
    return roles


# ---------------------------------------------------------------------------
# Filters and headline numbers
# ---------------------------------------------------------------------------


def apply_filters(
    frame: pd.DataFrame,
    *,
    date_col: str | None = None,
    date_range: tuple[Any, Any] | None = None,
    categories: dict[str, list[Any]] | None = None,
) -> pd.DataFrame:
    """Return rows inside an inclusive date range and selected categories."""
    result = frame
    if date_col and date_range is not None and date_col in result.columns:
        start, end = date_range
        start_stamp = pd.Timestamp(start).normalize()
        end_exclusive = pd.Timestamp(end).normalize() + pd.Timedelta(days=1)
        dates = pd.to_datetime(result[date_col], errors="coerce")
        if isinstance(dates.dtype, pd.DatetimeTZDtype):
            dates = dates.dt.tz_localize(None)
        result = result[(dates >= start_stamp) & (dates < end_exclusive)]
    for column, values in (categories or {}).items():
        if column in result.columns:
            result = result[result[column].isin(list(values))]
    return result.copy()


def date_bounds(series: pd.Series) -> tuple[pd.Timestamp | None, pd.Timestamp | None]:
    valid = pd.to_datetime(series, errors="coerce").dropna()
    if valid.empty:
        return None, None
    return valid.min().normalize(), valid.max().normalize()


def previous_period(start: Any, end: Any) -> tuple[pd.Timestamp, pd.Timestamp]:
    """The equally long window immediately before [start, end]."""
    start_stamp = pd.Timestamp(start).normalize()
    end_stamp = pd.Timestamp(end).normalize()
    if end_stamp < start_stamp:
        raise ValueError("end must not be earlier than start")
    length = (end_stamp - start_stamp).days + 1
    previous_end = start_stamp - pd.Timedelta(days=1)
    previous_start = previous_end - pd.Timedelta(days=length - 1)
    return previous_start, previous_end


def percent_change(current: float, previous: float | None) -> float | None:
    if previous is None or pd.isna(previous) or not np.isfinite(previous) or previous == 0:
        return None
    return float((current - previous) / abs(previous) * 100.0)


def _finite(value: Any) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def overview_metrics(frame: pd.DataFrame, roles: dict[str, str | None]) -> list[dict[str, Any]]:
    """Up to four role-aware headline cards: revenue/profit/margin/orders when possible."""
    primary = roles.get("primary")
    revenue = roles.get("revenue")
    profit = roles.get("profit")
    record_label = "订单数" if roles.get("order_id") else "记录数"

    def total(column: str) -> float:
        series = pd.to_numeric(frame[column], errors="coerce").dropna()
        return float(series.sum()) if not series.empty else float("nan")

    def mean(column: str) -> float:
        series = pd.to_numeric(frame[column], errors="coerce").dropna()
        return float(series.mean()) if not series.empty else float("nan")

    def maximum(column: str) -> float:
        series = pd.to_numeric(frame[column], errors="coerce").dropna()
        return float(series.max()) if not series.empty else float("nan")

    def record_card() -> dict[str, Any]:
        order_id = roles.get("order_id")
        if order_id and order_id in frame.columns:
            value = int(frame[order_id].dropna().nunique())
        else:
            value = int(len(frame))
        return {"key": "records", "label": record_label, "value": value, "format": "integer"}

    if primary is None or primary not in frame.columns:
        return [
            {"key": "records", "label": "记录数", "value": int(len(frame)), "format": "integer"},
            {"key": "fields", "label": "字段数", "value": int(len(frame.columns)), "format": "integer"},
        ]

    label = primary if primary == revenue else f"{primary} 合计"
    cards: list[dict[str, Any]] = [
        {"key": "primary", "label": label, "value": _finite(total(primary)), "format": "number", "role": "primary"}
    ]
    if revenue and profit and revenue in frame.columns and profit in frame.columns and revenue != profit:
        cards.append(
            {"key": "secondary", "label": "利润", "value": _finite(total(profit)), "format": "number", "role": "secondary"}
        )
        revenue_total, profit_total = total(revenue), total(profit)
        if revenue_total not in (0,) and math.isfinite(revenue_total) and math.isfinite(profit_total):
            margin = profit_total / revenue_total * 100.0
            cards.append({"key": "margin", "label": "利润率", "value": _finite(margin), "format": "percent", "role": "margin"})
        else:
            cards.append({"key": "primary_mean", "label": f"{primary} 均值", "value": _finite(mean(primary)), "format": "number"})
        cards.append(record_card())
        return cards

    numeric = [c for c in frame.columns if pd.api.types.is_numeric_dtype(frame[c].dtype) and not pd.api.types.is_bool_dtype(frame[c].dtype)]
    secondary = roles.get("secondary")
    if secondary and secondary in frame.columns and secondary != primary:
        label_secondary = secondary if secondary in {roles.get("cost"), roles.get("profit")} else f"{secondary} 合计"
        cards.append({"key": "secondary", "label": label_secondary, "value": _finite(total(secondary)), "format": "number", "role": "secondary"})
        cards.append({"key": "primary_mean", "label": f"{primary} 均值", "value": _finite(mean(primary)), "format": "number"})
    elif len(numeric) >= 2:
        other = next((c for c in numeric if c != primary), primary)
        cards.append({"key": "secondary", "label": f"{other} 合计", "value": _finite(total(other)), "format": "number", "role": "secondary"})
        cards.append({"key": "primary_mean", "label": f"{primary} 均值", "value": _finite(mean(primary)), "format": "number"})
    else:
        cards.append({"key": "primary_mean", "label": f"{primary} 均值", "value": _finite(mean(primary)), "format": "number"})
        cards.append({"key": "primary_max", "label": f"{primary} 最大值", "value": _finite(maximum(primary)), "format": "number"})
    cards.append(record_card())
    return cards


# ---------------------------------------------------------------------------
# Grouped aggregation and time series
# ---------------------------------------------------------------------------


def resolve_time_grain(series: pd.Series, requested: str = "auto") -> str:
    if requested in {"day", "week", "month", "quarter"}:
        return requested
    valid = series.dropna()
    if valid.empty:
        return "day"
    span_days = (valid.max() - valid.min()).total_seconds() / 86400.0
    if span_days > 730:
        return "quarter"
    if span_days > 120:
        return "month"
    if span_days > 35:
        return "week"
    return "day"


def _bucket_datetime(series: pd.Series, grain: str) -> pd.Series:
    grain = resolve_time_grain(series, grain)
    if grain == "day":
        return series.dt.normalize()
    if grain == "week":
        return series.dt.to_period("W").dt.start_time
    if grain == "month":
        return series.dt.to_period("M").dt.start_time
    if grain == "quarter":
        return series.dt.to_period("Q").dt.start_time
    raise ValueError(f"Unsupported time grain: {grain}")


def aggregate_by_dimension(
    frame: pd.DataFrame,
    dimension: str,
    metric: str | None = None,
    agg: str = "sum",
    top_n: int | None = None,
    time_grain: str | None = None,
) -> pd.DataFrame:
    """Group and aggregate, returning tidy columns ["group", "value"].

    metric=None counts records. For datetime dimensions, ``time_grain``
    buckets rows; "auto" chooses day/week/month/quarter from the date span.
    """
    empty = pd.DataFrame({"group": pd.Series(dtype="object"), "value": pd.Series(dtype="float64")})
    if frame.empty or dimension not in frame.columns:
        return empty
    if metric is not None and metric not in frame.columns:
        return empty
    if agg not in AGG_LABELS:
        raise ValueError(f"Unsupported aggregation: {agg}")

    work = frame[dimension].rename("group").to_frame()
    if metric is not None:
        work["metric"] = pd.to_numeric(frame[metric], errors="coerce")
    work = work[work["group"].notna()].copy()
    if work.empty:
        return empty

    is_time_dimension = pd.api.types.is_datetime64_any_dtype(work["group"].dtype)
    if is_time_dimension and time_grain:
        work["group"] = _bucket_datetime(work["group"], time_grain)
        is_time_dimension = True

    if metric is None:
        grouped = work.groupby("group", sort=False, dropna=True).size().astype("float64").rename("value")
    else:
        grouped_metric = work.groupby("group", sort=False, dropna=True)["metric"]
        if agg == "sum":
            # min_count=1 avoids reporting 0 for groups where every value is missing.
            grouped = grouped_metric.sum(min_count=1).rename("value")
        else:
            grouped = getattr(grouped_metric, agg)().rename("value")
        grouped = grouped.dropna()
    result = grouped.reset_index()
    result = result[["group", "value"]].copy()
    if result.empty:
        return empty
    if is_time_dimension and top_n is None:
        result = result.sort_values("group", ascending=True, kind="mergesort")
    else:
        result = result.sort_values("value", ascending=False, kind="mergesort")
        if top_n is not None:
            result = result.head(max(1, int(top_n)))
    return result.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Correlation and scatter helpers
# ---------------------------------------------------------------------------


def numeric_pair(frame: pd.DataFrame, x: str, y: str) -> pd.DataFrame:
    """Rows with both numeric fields present, as plain float columns."""
    if x not in frame.columns or y not in frame.columns:
        return pd.DataFrame(columns=[x, y])
    pair = pd.DataFrame(
        {
            x: pd.to_numeric(frame[x], errors="coerce").astype("float64"),
            y: pd.to_numeric(frame[y], errors="coerce").astype("float64"),
        }
    )
    return pair.dropna(subset=[x, y])


def pearson_r(frame: pd.DataFrame, x: str, y: str) -> float | None:
    pair = numeric_pair(frame, x, y)
    if len(pair) < 2 or pair[x].nunique() < 2 or pair[y].nunique() < 2:
        return None
    value = pair[x].corr(pair[y], method="pearson")
    return _finite(value)


def correlation_matrix(frame: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    chosen = [c for c in columns if c in frame.columns and pd.api.types.is_numeric_dtype(frame[c].dtype) and not pd.api.types.is_bool_dtype(frame[c].dtype)]
    if not chosen:
        return pd.DataFrame()
    work = frame[chosen].apply(pd.to_numeric, errors="coerce").astype("float64")
    return work.corr(method="pearson")


def describe_correlation(value: float) -> dict[str, Any]:
    value = float(value)
    magnitude = abs(value)
    if magnitude >= 0.8:
        strength = "强"
    elif magnitude >= 0.5:
        strength = "中等"
    elif magnitude >= 0.3:
        strength = "弱"
    else:
        strength = "极弱"
    direction = "正" if value > 0 else "负"
    if strength == "极弱":
        label = "几乎无线性相关"
        tone = "neutral"
    else:
        label = f"{strength}{direction}相关"
        tone = "positive" if value > 0 else "negative"
    return {"label": label, "tone": tone, "strength": strength}


def top_correlations(matrix: pd.DataFrame, limit: int = 5) -> list[dict[str, Any]]:
    """Unique unordered pairs with the largest absolute Pearson r."""
    if matrix.empty or matrix.shape[0] < 2:
        return []
    pairs: list[dict[str, Any]] = []
    columns = list(matrix.columns)
    for i, left in enumerate(columns):
        for j in range(i + 1, len(columns)):
            right = columns[j]
            value = matrix.iloc[i, j]
            if pd.isna(value) or not np.isfinite(value):
                continue
            pairs.append({"left": left, "right": right, "r": float(value), **describe_correlation(float(value))})
    pairs.sort(key=lambda item: abs(item["r"]), reverse=True)
    return pairs[:limit]


def scatter_sample(
    frame: pd.DataFrame,
    x: str,
    y: str,
    color: str | None = None,
    max_points: int = 5_000,
) -> tuple[pd.DataFrame, bool]:
    """Return at most max_points rows for a legible scatter plot."""
    columns = [x, y] + ([color] if color and color in frame.columns else [])
    available = list(dict.fromkeys(columns))
    if x not in frame.columns or y not in frame.columns:
        return pd.DataFrame(columns=available), False
    work = frame.loc[:, available].copy()
    work[x] = pd.to_numeric(work[x], errors="coerce").astype("float64")
    work[y] = pd.to_numeric(work[y], errors="coerce").astype("float64")
    work = work.dropna(subset=[x, y])
    sampled = False
    if len(work) > max_points:
        work = work.sample(n=max_points, random_state=42)
        sampled = True
    return work.reset_index(drop=True), sampled
