from __future__ import annotations

import pytest
from streamlit.testing.v1 import AppTest


@pytest.fixture()
def app(project_root):
    at = AppTest.from_file(str(project_root / "app.py"), default_timeout=30)
    at.run()
    assert not at.exception
    return at


def test_default_overview_renders_key_cards(app):
    assert app.radio(key="nav").value == "经营总览"
    assert len(app.get("plotly_chart")) == 3
    assert len(app.dataframe) == 0
    html = "\n".join(item.value for item in app.markdown)
    assert "116.8万" in html and "46.2万" in html and "878" in html
    assert '39.6<span class="kpi-unit">%</span>' in html
    assert 'class="kpi-card"' in html
    assert "orders" not in html  # no debugging output leaked into the UI


@pytest.mark.parametrize(
    ("page", "charts"),
    [("经营总览", 3), ("探索分析", 2), ("相关性洞察", 2), ("数据质量", 0), ("明细数据", 0)],
)
def test_all_five_views_render_without_exceptions(app, page, charts):
    app.radio(key="nav").set_value(page).run()
    assert not app.exception
    assert app.radio(key="nav").value == page
    assert len(app.get("plotly_chart")) == charts


def test_explore_rebuilds_for_time_dimension_and_other_aggregation(app):
    app.radio(key="nav").set_value("探索分析").run()
    assert app.selectbox(key="exp_dimension").value == "品类"
    assert app.selectbox(key="exp_top_n").value == 10
    app.selectbox(key="exp_agg").set_value("mean").run()
    assert not app.exception
    app.selectbox(key="exp_dimension").set_value("订单日期").run()
    assert not app.exception
    assert app.selectbox(key="exp_grain").value == "auto"
    app.selectbox(key="exp_grain").set_value("week").run()
    assert not app.exception
    assert len(app.get("plotly_chart")) == 2
    assert len(app.dataframe) == 1


def test_correlation_view_handles_fewer_than_two_columns(app):
    app.radio(key="nav").set_value("相关性洞察").run()
    app.multiselect(key="corr_columns").set_value(["销售额"]).run()
    assert not app.exception
    html = "\n".join(item.value for item in app.markdown)
    assert "至少" in html or "两个" in html or "2 个" in html


def test_sidebar_filter_search_download_and_reset(app):
    app.multiselect(key="flt_品类").set_value(["数码配件"]).run()
    assert not app.exception
    assert app.multiselect(key="flt_品类").value == ["数码配件"]
    html = "\n".join(item.value for item in app.markdown)
    assert "数码配件" in html and "已应用 1 项筛选" in html

    app.radio(key="nav").set_value("明细数据").run()
    assert not app.exception
    filtered = app.dataframe[0].value
    assert len(filtered) == 403
    assert filtered["品类"].eq("数码配件").all()
    assert len(app.get("download_button")) == 1

    app.text_input(key="detail_search").set_value("杭州").run()
    assert not app.exception
    searched = app.dataframe[0].value
    assert 0 < len(searched) <= 403
    assert searched["城市"].eq("杭州").all() if len(searched) else True

    app.button(key="detail_clear_search").click().run()
    assert app.text_input(key="detail_search").value == ""
    assert len(app.dataframe[0].value) == 403

    app.button(key="clear_filters_button").click().run()
    assert app.multiselect(key="flt_品类").value == []
    assert len(app.dataframe[0].value) == 878


def test_quality_column_selector_updates_details(app):
    app.radio(key="nav").set_value("数据质量").run()
    assert app.selectbox(key="qual_column").value == "销售额"
    app.selectbox(key="qual_column").set_value("品类").run()
    assert not app.exception
    assert app.selectbox(key="qual_column").value == "品类"
    html = "\n".join(item.value for item in app.markdown)
    assert "数码配件" in html and "403" in html


def test_page_query_parameter_routes_to_expected_view(project_root):
    at = AppTest.from_file(str(project_root / "app.py"), default_timeout=30)
    at.query_params["page"] = "correlations"
    at.run()
    assert not at.exception
    assert at.radio(key="nav").value == "相关性洞察"
