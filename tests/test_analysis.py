from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from insightlab.analysis import (
    aggregate_by_dimension,
    apply_filters,
    correlation_matrix,
    date_bounds,
    describe_correlation,
    detect_roles,
    overview_metrics,
    pearson_r,
    percent_change,
    previous_period,
    resolve_time_grain,
    scatter_sample,
    top_correlations,
)
from insightlab.data import infer_schema


@pytest.fixture()
def roles(sample_frame):
    return detect_roles(sample_frame, infer_schema(sample_frame))


def test_detects_business_roles_in_sample(sample_frame, roles):
    assert roles["revenue"] == "销售额"
    assert roles["profit"] == "利润"
    assert roles["cost"] == "成本"
    assert roles["quantity"] == "销售数量"
    assert roles["price"] == "单价"
    assert roles["primary"] == "销售额"
    assert roles["secondary"] == "利润"
    assert roles["date"] == "订单日期"
    assert roles["category"] == "品类"
    assert roles["order_id"] == "订单编号"


def test_overview_metrics_are_role_aware(sample_frame, roles):
    cards = {card["key"]: card for card in overview_metrics(sample_frame, roles)}
    assert list(cards) == ["primary", "secondary", "margin", "records"]
    assert cards["primary"]["label"] == "销售额"
    assert cards["primary"]["format"] == "number"
    assert cards["primary"]["value"] == pytest.approx(1_167_917.64, abs=0.05)
    assert cards["secondary"]["label"] == "利润"
    assert cards["secondary"]["value"] == pytest.approx(462_046.46, abs=0.05)
    assert cards["margin"]["format"] == "percent"
    assert cards["margin"]["value"] == pytest.approx(39.5616, abs=0.01)
    assert cards["records"]["value"] == 878
    assert cards["records"]["label"] == "订单数"

    no_numeric = sample_frame[["地区", "渠道", "品类"]]
    fallback = overview_metrics(no_numeric, {"primary": None, "order_id": None})
    assert [(card["key"], card["value"]) for card in fallback] == [("records", 878), ("fields", 3)]

    one_numeric = sample_frame[["销售额"]]
    generic = overview_metrics(one_numeric, {"primary": "销售额", "revenue": None, "profit": None, "order_id": None})
    assert generic[0]["label"] == "销售额 合计"
    assert [card["key"] for card in generic] == ["primary", "primary_mean", "primary_max", "records"]
    assert generic[-1]["label"] == "记录数"


def test_date_and_category_filters_are_inclusive_and_combined(sample_frame):
    start, end = date_bounds(sample_frame["订单日期"])
    assert start == pd.Timestamp("2026-01-01")
    assert end == pd.Timestamp("2026-06-29")

    last_day = apply_filters(
        sample_frame,
        date_col="订单日期",
        date_range=(pd.Timestamp("2026-06-29 15:30"), pd.Timestamp("2026-06-29 01:00")),
    )
    assert len(last_day) > 0
    assert (last_day["订单日期"] == pd.Timestamp("2026-06-29")).all()

    filtered = apply_filters(
        sample_frame,
        date_col="订单日期",
        date_range=(pd.Timestamp("2026-04-01"), pd.Timestamp("2026-06-29")),
        categories={"品类": ["数码配件"], "地区": ["华东", "华南"]},
    )
    dates = sample_frame["订单日期"]
    expected = sample_frame[
        (dates >= pd.Timestamp("2026-04-01"))
        & (dates < pd.Timestamp("2026-06-30"))
        & sample_frame["品类"].eq("数码配件")
        & sample_frame["地区"].isin(["华东", "华南"])
    ]
    assert len(filtered) == len(expected) > 0
    assert filtered.index.equals(expected.index)
    assert apply_filters(sample_frame, categories={"品类": []}).empty
    assert date_bounds(pd.Series([pd.NaT, None])) == (None, None)


def test_previous_window_and_percent_change():
    start, end = previous_period("2025-03-01", "2025-03-31")
    assert start == pd.Timestamp("2025-01-29")
    assert end == pd.Timestamp("2025-02-28")
    prev_start, prev_end = previous_period("2024-03-01", "2024-03-31")
    assert (prev_start, prev_end) == (pd.Timestamp("2024-01-30"), pd.Timestamp("2024-02-29"))
    assert percent_change(112.3, 100) == pytest.approx(12.3)
    assert percent_change(80, 100) == pytest.approx(-20.0)
    assert percent_change(10, 0) is None
    assert percent_change(10, None) is None
    assert percent_change(10, float("nan")) is None
    with pytest.raises(ValueError, match="end"):
        previous_period("2025-03-10", "2025-03-01")


def test_auto_time_grain_thresholds():
    def span(days: int) -> pd.Series:
        return pd.Series(pd.date_range("2024-01-01", periods=days + 1, freq="D"))

    assert resolve_time_grain(span(900)) == "quarter"
    assert resolve_time_grain(span(800)) == "quarter"
    assert resolve_time_grain(span(200)) == "month"
    assert resolve_time_grain(span(121)) == "month"
    assert resolve_time_grain(span(60)) == "week"
    assert resolve_time_grain(span(36)) == "week"
    assert resolve_time_grain(span(35)) == "day"
    assert resolve_time_grain(pd.Series([pd.NaT])) == "day"
    assert resolve_time_grain(span(900), "week") == "week"
    assert resolve_time_grain(pd.Series([pd.Timestamp("2026-01-01")]), "quarter") == "quarter"
    # Unknown choices fall back to automatic selection rather than breaking a view.
    assert resolve_time_grain(span(5), "decade") == "day"
    assert resolve_time_grain(span(900), "decade") == "quarter"


def test_monthly_time_series_is_sorted_chronologically(sample_frame):
    trend = aggregate_by_dimension(
        sample_frame, "订单日期", metric="销售额", agg="sum", top_n=None, time_grain="auto"
    )
    assert len(trend) == 6
    assert trend["group"].tolist() == list(pd.date_range("2026-01-01", periods=6, freq="MS"))
    assert trend["value"].iloc[0] == pytest.approx(182_073.29, abs=0.05)
    assert trend["value"].iloc[4] == pytest.approx(246_984.79, abs=0.05)
    assert trend["value"].max() == pytest.approx(246_984.79, abs=0.05)
    assert trend["group"].is_monotonic_increasing


def test_grouped_aggregation_top_n_and_count(sample_frame):
    ranking = aggregate_by_dimension(sample_frame, "品类", metric="销售额", agg="sum", top_n=2)
    expected = sample_frame.groupby("品类")["销售额"].sum().sort_values(ascending=False)
    assert ranking["group"].tolist() == expected.index[:2].tolist()
    assert np.allclose(ranking["value"].to_numpy(), expected.iloc[:2].to_numpy())
    assert ranking["value"].is_monotonic_decreasing

    counts = aggregate_by_dimension(sample_frame, "渠道")
    assert counts["value"].sum() == len(sample_frame)
    mean_by_region = aggregate_by_dimension(sample_frame, "地区", metric="利润", agg="mean")
    expected_mean = sample_frame.groupby("地区")["利润"].mean().sort_values(ascending=False)
    assert mean_by_region["group"].tolist() == expected_mean.index.tolist()
    assert np.allclose(mean_by_region["value"].to_numpy(), expected_mean.to_numpy())

    assert aggregate_by_dimension(sample_frame, "不存在").empty
    assert aggregate_by_dimension(sample_frame.iloc[0:0], "品类").empty
    with pytest.raises(ValueError, match="Unsupported aggregation"):
        aggregate_by_dimension(sample_frame, "品类", metric="销售额", agg="std")


def test_correlation_matrix_helpers_and_interpretation(sample_frame):
    columns = ["销售额", "利润", "销售数量", "折扣率", "客户评分"]
    matrix = correlation_matrix(sample_frame, columns)
    assert matrix.shape == (5, 5)
    assert np.allclose(np.diag(matrix), 1.0)
    assert np.allclose(matrix.to_numpy(), matrix.to_numpy().T, equal_nan=True)
    assert pearson_r(sample_frame, "销售额", "利润") == pytest.approx(0.97, abs=0.01)
    assert pearson_r(sample_frame, "销售额", "折扣率") == pytest.approx(-0.26, abs=0.02)
    assert pearson_r(sample_frame, "客户评分", "销售额") == pytest.approx(-0.01, abs=0.02)
    assert pearson_r(sample_frame, "地区", "销售额") is None
    constant = pd.DataFrame({"x": [1, 1, 1], "y": [2, 3, 4]})
    assert pearson_r(constant, "x", "y") is None
    assert correlation_matrix(sample_frame, ["地区"]).empty

    assert describe_correlation(0.85) == {"label": "强正相关", "tone": "positive", "strength": "强"}
    assert describe_correlation(-0.5)["label"] == "中等负相关"
    assert describe_correlation(-0.3) == {"label": "弱负相关", "tone": "negative", "strength": "弱"}
    assert describe_correlation(0.1) == {"label": "几乎无线性相关", "tone": "neutral", "strength": "极弱"}

    pairs = top_correlations(matrix, limit=5)
    assert len(pairs) == 5
    magnitudes = [abs(item["r"]) for item in pairs]
    assert magnitudes == sorted(magnitudes, reverse=True)
    assert len({frozenset((item["left"], item["right"])) for item in pairs}) == 5
    assert all(item["left"] != item["right"] for item in pairs)
    assert len(top_correlations(pd.DataFrame(), limit=5)) == 0


def test_scatter_sampling_removes_missing_pairs_and_caps_rows():
    frame = pd.DataFrame(
        {
            "x": [1, 2, 3, 4, 5, None, 7, 8],
            "y": [2, 4, None, 8, 10, 12, 14, 16],
            "group": list("AABBCCDD"),
        }
    )
    sampled, was_sampled = scatter_sample(frame, "x", "y", color="group", max_points=4)
    assert was_sampled is True
    assert len(sampled) == 4
    assert {"x", "y", "group"} <= set(sampled.columns)
    assert sampled["x"].notna().all() and sampled["y"].notna().all()
    all_rows, was_sampled = scatter_sample(frame, "x", "y", max_points=100)
    assert was_sampled is False and len(all_rows) == 6
    assert scatter_sample(frame, "missing", "y")[0].empty
