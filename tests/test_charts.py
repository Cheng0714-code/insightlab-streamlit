from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from insightlab.charts import (
    bar_figure,
    heatmap_figure,
    histogram_figure,
    line_figure,
    scatter_figure,
)


def test_bar_figure_handles_ranking_and_empty_data():
    frame = pd.DataFrame({"group": ["A", "C", "B"], "value": [30.0, 20.0, 10.0]})
    figure = bar_figure(frame, value_label="销售额", category_label="品类", horizontal=True, unit="元")
    assert len(figure.data) == 1
    assert list(figure.data[0].y) == ["A", "C", "B"]
    assert list(figure.data[0].x) == [30.0, 20.0, 10.0]
    assert figure.layout.yaxis.autorange == "reversed"
    assert figure.layout.height == 320

    empty = bar_figure(pd.DataFrame({"group": [], "value": []}), value_label="销售额")
    assert empty.layout.height == 320
    assert not empty.data


def test_line_histogram_and_scatter_build_expected_traces(sample_frame):
    trend = pd.DataFrame(
        {"group": pd.date_range("2026-01-01", periods=6, freq="MS"), "value": range(6)}
    )
    line = line_figure(trend, value_label="销售额", date_label="订单日期", date_tickformat="%Y-%m")
    assert len(line.data) == 1
    assert len(line.data[0].x) == 6
    assert line.layout.xaxis.tickformat == "%Y-%m"

    histogram = histogram_figure(sample_frame["销售额"], value_label="销售额", unit="元")
    assert len(histogram.data) == 1
    assert sum(histogram.data[0].y) == len(sample_frame)
    assert len(histogram.layout.annotations) == 1

    scatter = scatter_figure(
        sample_frame, x="销售数量", y="销售额", color="品类", x_label="销售数量", y_label="销售额"
    )
    assert len(scatter.data) == 4  # three categories + fitted trend
    assert scatter.data[-1].name == "线性趋势"
    assert scatter.data[-1].line.dash == "dash"
    assert scatter.layout.height == 380


def test_heatmap_and_scatter_constant_data():
    matrix = pd.DataFrame([[1.0, -0.5], [-0.5, 1.0]], index=["销售额", "利润"], columns=["销售额", "利润"])
    heatmap = heatmap_figure(matrix)
    assert len(heatmap.data) == 1
    assert np.allclose(heatmap.data[0].z, matrix.to_numpy())
    assert heatmap.data[0].zmin == -1 and heatmap.data[0].zmax == 1
    assert len(heatmap.layout.annotations) == 4

    constant = pd.DataFrame({"x": [1.0, 2.0, 3.0], "y": [5.0, 5.0, 5.0]})
    figure = scatter_figure(constant, x="x", y="y")
    assert len(figure.data) == 1  # no trend line can be fitted to a constant y
