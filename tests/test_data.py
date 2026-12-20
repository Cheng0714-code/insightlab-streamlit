from __future__ import annotations

from io import BytesIO

import pandas as pd
import pytest
from openpyxl import Workbook

import insightlab.data as data_module
from insightlab.data import (
    DataLoadError,
    clean_dataframe,
    cleaning_summary,
    column_detail,
    column_profile,
    infer_schema,
    load_uploaded,
    normalise_columns,
    prepare_dataframe,
)


def test_bundled_sample_contract(sample_frame, sample_path):
    assert sample_path.exists() and sample_path.stat().st_size < 500_000
    assert sample_frame.shape == (878, 15)
    assert sample_frame["订单日期"].is_monotonic_increasing
    assert pd.api.types.is_datetime64_any_dtype(sample_frame["订单日期"])
    assert sample_frame["订单编号"].is_unique
    assert not sample_frame.isna().any().any()
    assert sample_frame["销售额"].sum() == pytest.approx(1_167_917.64, abs=0.05)
    assert sample_frame["利润"].sum() == pytest.approx(462_046.46, abs=0.05)
    assert sample_frame["客户评分"].between(1, 5).all()

    schema = infer_schema(sample_frame)
    assert schema.datetime == ["订单日期"]
    assert "订单编号" in schema.identifiers
    assert {"销售额", "利润", "成本", "销售数量", "折扣率", "客户评分"} <= set(schema.numeric)
    assert {"销售额", "订单编号", "客户评分"} <= set(schema.numeric) | set(schema.identifiers)
    assert {"地区", "城市", "渠道", "品类"} <= set(schema.low_cardinality)
    assert {"地区", "城市", "渠道", "品类"} <= set(schema.filterable)
    assert set(schema.numeric).isdisjoint(schema.text)
    assert set(schema.numeric).isdisjoint(schema.identifiers)


@pytest.mark.parametrize("encoding", ["utf-8", "utf-8-sig", "gb18030", "utf-16", "big5"])
def test_csv_common_chinese_encodings(encoding):
    csv_text = "地区,销售额\n华东,100\n华南,200\n华东,300\n"
    try:
        payload = csv_text.encode(encoding)
    except UnicodeEncodeError:
        pytest.skip(f"{encoding} cannot encode the simplified-Chinese fixture")
    frame, meta = load_uploaded(payload, "销售.csv")
    assert frame.shape == (3, 2)
    assert frame["地区"].tolist() == ["华东", "华南", "华东"]
    assert frame["销售额"].tolist() == [100, 200, 300]
    assert meta["delimiter"] == "逗号"


@pytest.mark.parametrize("delimiter,label", [(";", "分号"), ("\t", "制表符"), ("|", "竖线")])
def test_csv_delimiter_detection(delimiter, label):
    payload = f"地区{delimiter}销售额\n华东{delimiter}100\n华南{delimiter}200\n".encode("utf-8")
    frame, meta = load_uploaded(payload, "sales.csv")
    assert frame.shape == (2, 2)
    assert frame["销售额"].tolist() == [100, 200]
    assert meta["delimiter"] == label


def test_xlsx_reads_first_non_empty_sheet_and_reports_metadata():
    workbook = Workbook()
    workbook.active.title = "说明"
    sheet = workbook.create_sheet("销售明细")
    sheet.append(["地区", "销售额", "订单日期"])
    sheet.append(["华东", 1200, "2026-01-05"])
    sheet.append(["华南", 2300, "2026-01-06"])
    buffer = BytesIO()
    workbook.save(buffer)

    frame, meta = load_uploaded(buffer.getvalue(), "订单.xlsx")
    assert frame.shape == (2, 3)
    assert frame["销售额"].tolist() == [1200, 2300]
    assert pd.api.types.is_datetime64_any_dtype(frame["订单日期"])
    assert meta["source"] == "xlsx"
    assert meta["sheet"] == "销售明细"
    assert meta["sheets"] == ["说明", "销售明细"]
    assert any("空工作表" in warning for warning in meta["warnings"])
    assert any("销售明细" in warning for warning in meta["warnings"])


@pytest.mark.parametrize(
    ("payload", "filename", "fragment"),
    [
        (b"", "empty.csv", "文件是空的"),
        (b"", "empty.xlsx", "文件是空的"),
        (b"legacy", "legacy.xls", "另存为 .xlsx"),
        (b"text", "notes.txt", "仅支持 CSV 和 XLSX"),
        (b"not really a workbook", "broken.xlsx", "无法打开这个 XLSX"),
    ],
)
def test_invalid_uploads_raise_readable_errors(payload, filename, fragment):
    with pytest.raises(DataLoadError, match=fragment):
        load_uploaded(payload, filename)


def test_file_size_limit_is_enforced(monkeypatch):
    monkeypatch.setattr(data_module, "MAX_UPLOAD_BYTES", 16)
    with pytest.raises(DataLoadError, match="超过 25 MB"):
        load_uploaded("地区,销售额\n华东,100\n".encode("utf-8"), "too-large.csv")


def test_header_only_and_empty_workbook_are_rejected():
    with pytest.raises(DataLoadError, match="没有可分析的数据行"):
        load_uploaded("地区,销售额\n".encode("utf-8"), "header-only.csv")
    workbook = Workbook()
    buffer = BytesIO()
    workbook.save(buffer)
    with pytest.raises(DataLoadError, match="没有包含数据的表"):
        load_uploaded(buffer.getvalue(), "blank.xlsx")


def test_normalise_columns_and_prepare_types():
    raw = pd.DataFrame(
        [
            [" 华东 ", "1,200", "是", "2026-01-02"],
            ["华南", "￥2,300", "否", "2026-01-03"],
            [None, None, None, None],
        ],
        columns=[" 地区 ", " 金额 ", "已启用", "统计日期"],
    )
    raw["空列"] = None
    prepared = prepare_dataframe(raw)
    assert prepared.columns.tolist() == ["地区", "金额", "已启用", "统计日期"]
    assert len(prepared) == 2
    assert prepared["地区"].tolist() == ["华东", "华南"]
    assert prepared["金额"].tolist() == [1200, 2300]
    assert str(prepared["已启用"].dtype).lower() in {"boolean", "bool"}
    assert prepared["已启用"].tolist() == [True, False]
    assert pd.api.types.is_datetime64_any_dtype(prepared["统计日期"])
    assert any("数字文本" in note for note in prepared.attrs["warnings"])
    assert any("日期" in note for note in prepared.attrs["warnings"])
    assert raw[" 地区 "].tolist()[0] == " 华东 "  # input is not mutated


def test_normalise_columns_names_blanks_and_duplicates():
    frame = pd.DataFrame([[1, 2, 3, 4]], columns=[" 销售   额 ", "金额", "金额", "Unnamed: 2"])
    normalised = normalise_columns(frame)
    assert normalised.columns.tolist() == ["销售 额", "金额", "金额_2", "列4"]


def test_clean_dataframe_logs_actions_and_keeps_dates_unfilled():
    raw = pd.DataFrame(
        {
            "地区": ["华东", "华东", "华南", None],
            "销售额": [100, 100, None, 300],
            "订单日期": ["2026-01-01", "2026-01-01", "2026-01-02", None],
        }
    )
    prepared = prepare_dataframe(raw)
    summary = cleaning_summary(prepared)
    assert summary["rows"] == 4
    assert summary["duplicates"] == 1
    assert summary["numeric_missing"] == 1
    assert summary["text_missing"] == 1
    assert summary["date_missing"] == 1
    assert summary["total_missing"] == 3

    cleaned, log = clean_dataframe(prepared)
    assert len(cleaned) == 3
    assert log["removed_duplicates"] == 1
    assert log["filled_numeric"] == 1
    assert log["filled_text"] == 1
    assert log["before_rows"] == 4 and log["after_rows"] == 3
    assert cleaned["销售额"].tolist() == [100.0, 200.0, 300.0]
    assert "未知" in cleaned["地区"].tolist()
    assert cleaned["订单日期"].isna().sum() == 1
    assert prepared["销售额"].isna().sum() == 1  # original remains untouched


def test_cleaning_can_be_disabled_independently():
    frame = prepare_dataframe(
        pd.DataFrame({"类别": ["A", "A", "B", None], "金额": [1, 1, None, 3]})
    )
    cleaned, log = clean_dataframe(
        frame, remove_duplicates=False, fill_numeric=False, fill_text=False
    )
    assert len(cleaned) == 4
    assert log["removed_duplicates"] == 0
    assert log["filled_numeric"] == 0
    assert log["filled_text"] == 0
    assert cleaned["金额"].isna().sum() == 1
    assert cleaned["类别"].isna().sum() == 1


def test_column_profile_and_numeric_detail(sample_frame):
    profile = column_profile(sample_frame)
    assert len(profile) == 15
    assert {"字段", "类型", "唯一值", "缺失值", "缺失率", "最小值", "均值", "最大值"} <= set(profile[0])
    kinds = {row["字段"]: row["类型"] for row in profile}
    assert kinds["订单日期"] == "日期"
    assert kinds["销售额"] == "数值"
    assert kinds["地区"] == "文本"

    detail = column_detail(sample_frame, "销售额")
    assert detail["kind"] == "数值"
    assert detail["total"] == 878 and detail["non_null"] == 878 and detail["missing"] == 0
    assert detail["unique"] == sample_frame["销售额"].nunique()
    assert detail["unique"] > 500
    stats = dict(detail["stats"])
    assert {"最小值", "下四分位", "中位数", "均值", "上四分位", "最大值", "标准差"} <= set(stats)

    category = column_detail(sample_frame, "品类")
    assert category["kind"] == "文本"
    assert len(category["top_values"]) == 3
    assert category["top_values"][0]["value"] == "数码配件"
    assert category["top_values"][0]["count"] == 403
    assert sum(item["share"] for item in category["top_values"]) == pytest.approx(1.0)

    dates = column_detail(sample_frame, "订单日期")
    assert dates["kind"] == "日期"
    assert "2026-01-01" in dates["range"] and "2026-06-29" in dates["range"]
