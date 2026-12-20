"""Load, tidy, clean and profile tabular data.

The UI layer stays deliberately thin: everything here is plain pandas code
that can be unit-tested without Streamlit.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd

MAX_UPLOAD_BYTES = 25 * 1024 * 1024
MAX_ROWS = 100_000
MISSING_TEXT = "未知"

_ID_WORD = re.compile(
    r"(编号|编码|序号|单号|ID|Id|id|uuid|UUID|code|Code|_no|^no$)"
)
_DATE_WORD = re.compile(r"日期|时间|年月|date|datetime|timestamp|month|period", re.I)
_BOOL_VALUES = {
    "是": True,
    "否": False,
    "true": True,
    "false": False,
    "yes": True,
    "no": False,
    "y": True,
    "n": False,
}


class DataLoadError(ValueError):
    """A user-facing error raised when a file cannot be used."""


@dataclass
class DataSchema:
    """Column groups after type inference.

    Identifier columns are kept apart so they do not become meaningless
    numeric KPIs (for example, averaging an order ID).
    """

    numeric: list[str] = field(default_factory=list)
    datetime: list[str] = field(default_factory=list)
    boolean: list[str] = field(default_factory=list)
    text: list[str] = field(default_factory=list)
    identifiers: list[str] = field(default_factory=list)
    low_cardinality: list[str] = field(default_factory=list)
    filterable: list[str] = field(default_factory=list)

    @property
    def categorical(self) -> list[str]:
        return self.text + self.boolean

    @property
    def dimensions(self) -> list[str]:
        return self.categorical + self.datetime

    @property
    def all_columns(self) -> list[str]:
        return self.numeric + self.datetime + self.categorical + self.identifiers


# ---------------------------------------------------------------------------
# Reading and tidying
# ---------------------------------------------------------------------------


def _decode_csv(data: bytes) -> str:
    if len(data) >= 2 and data[:2] in (b"\xff\xfe", b"\xfe\xff"):
        try:
            return data.decode("utf-16")
        except UnicodeError as exc:
            raise DataLoadError("CSV 文本编码无法识别，请另存为 UTF-8 后重试。") from exc
    for encoding in ("utf-8-sig", "utf-8", "gb18030", "big5"):
        try:
            return data.decode(encoding)
        except UnicodeError:
            continue
    raise DataLoadError("CSV 文本编码无法识别，请另存为 UTF-8 后重试。")


def _sniff_delimiter(text: str) -> str:
    # The Sniffer only sees a small sample and can itself raise; failure is
    # expected for single-column files, so comma remains a safe fallback.
    sample_lines = [line for line in text.splitlines() if line.strip()][:20]
    sample = "\n".join(sample_lines)[:8192]
    try:
        return csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        return ","


def read_csv_bytes(data: bytes, filename: str = "upload.csv") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Decode a CSV from common encodings and delimiters into a data frame."""
    if not data or not data.strip():
        raise DataLoadError("文件是空的，请选择包含数据的 CSV 文件。")
    if len(data) > MAX_UPLOAD_BYTES:
        raise DataLoadError("文件超过 25 MB，请拆分数据或先抽样后再上传。")
    text = _decode_csv(data)
    if not text.strip():
        raise DataLoadError("文件是空的，请选择包含数据的 CSV 文件。")
    delimiter = _sniff_delimiter(text)
    warnings: list[str] = []
    try:
        raw = pd.read_csv(
            io.StringIO(text),
            sep=delimiter,
            engine="python",
            on_bad_lines="skip",
        )
    except (pd.errors.ParserError, pd.errors.EmptyDataError, ValueError) as exc:
        raise DataLoadError("CSV 解析失败，请检查分隔符、引号或表头格式后重试。") from exc
    if raw.shape[1] == 1 and raw.shape[0] > 0 and delimiter == ",":
        # A common mistake is a CSV saved with a single quoted column or an
        # exotic delimiter; we surface it instead of silently showing garbage.
        warnings.append("仅识别到一列数据。若源文件使用特殊分隔符，请另存为标准 CSV。")
    if len(raw) > MAX_ROWS:
        raise DataLoadError(f"数据超过 {MAX_ROWS:,} 行，请拆分文件或先抽样后再上传。")
    meta = {
        "source": "csv",
        "filename": filename,
        "delimiter": {",": "逗号", ";": "分号", "\t": "制表符", "|": "竖线"}.get(delimiter, delimiter),
        "warnings": warnings,
    }
    return raw, meta


def read_excel_bytes(data: bytes, filename: str = "upload.xlsx") -> tuple[pd.DataFrame, dict[str, Any]]:
    """Read the first non-empty worksheet from an .xlsx workbook."""
    if not data:
        raise DataLoadError("文件是空的，请选择包含数据的 XLSX 工作簿。")
    if len(data) > MAX_UPLOAD_BYTES:
        raise DataLoadError("文件超过 25 MB，请拆分数据或先抽样后再上传。")
    try:
        workbook = pd.ExcelFile(io.BytesIO(data), engine="openpyxl")
    except Exception as exc:  # openpyxl raises several different exception types
        raise DataLoadError("无法打开这个 XLSX 文件。请确认它是有效的 .xlsx 工作簿，而不是改了后缀名的旧文件。") from exc

    empty_sheets: list[str] = []
    selected_name = ""
    raw: pd.DataFrame | None = None
    sheet_names = [str(name) for name in workbook.sheet_names]
    try:
        for name in workbook.sheet_names:
            candidate = workbook.parse(name)
            candidate = candidate.dropna(how="all").dropna(axis=1, how="all")
            if not candidate.empty:
                raw, selected_name = candidate, str(name)
                break
            empty_sheets.append(str(name))
    except Exception as exc:
        raise DataLoadError("读取工作表失败，请检查 Excel 文件是否损坏。") from exc
    finally:
        workbook.close()
    if raw is None:
        raise DataLoadError("工作簿中没有包含数据的表，请检查后重试。")
    if len(raw) > MAX_ROWS:
        raise DataLoadError(f"数据超过 {MAX_ROWS:,} 行，请拆分文件或先抽样后再上传。")
    warnings: list[str] = []
    if len(empty_sheets) > 0:
        warnings.append(f"已跳过 {len(empty_sheets)} 个空工作表。")
    if len(sheet_names) > 1:
        warnings.append(f"已读取第一个非空工作表「{selected_name}」；其他工作表未纳入本次分析。")
    meta = {
        "source": "xlsx",
        "filename": filename,
        "sheet": selected_name,
        "sheets": sheet_names,
        "warnings": warnings,
    }
    return raw, meta


def load_uploaded(data: bytes, filename: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Dispatch by extension, then tidy the result. Returns (frame, metadata)."""
    suffix = Path(filename).suffix.lower()
    if suffix == ".csv":
        raw, meta = read_csv_bytes(data, filename)
    elif suffix == ".xlsx":
        raw, meta = read_excel_bytes(data, filename)
    elif suffix == ".xls":
        raise DataLoadError("暂不支持旧版 .xls，请在 Excel 中另存为 .xlsx 后再上传。")
    else:
        raise DataLoadError("仅支持 CSV 和 XLSX 文件，请检查文件扩展名。")
    frame = prepare_dataframe(raw, warnings=meta.get("warnings"))
    meta["warnings"] = list(frame.attrs.get("warnings", []))
    return frame, meta


def normalise_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Strip header whitespace, name blank columns and make names unique."""
    result = frame.copy()
    names: list[str] = []
    used: set[str] = set()
    for index, original in enumerate(result.columns):
        name = "" if original is None else str(original).strip()
        name = " ".join(name.split())
        if not name or name.lower().startswith("unnamed:") or name.lower() == "nan":
            name = f"列{index + 1}"
        candidate = name
        counter = 2
        while candidate in used:
            candidate = f"{name}_{counter}"
            counter += 1
        used.add(candidate)
        names.append(candidate)
    result.columns = names
    return result


def prepare_dataframe(raw: pd.DataFrame, warnings: list[str] | None = None) -> pd.DataFrame:
    """Tidy an arbitrary table and infer useful dtypes.

    - Removes fully empty rows/columns and surrounding whitespace.
    - Converts numeric-looking text, ISO-like dates and yes/no text.
    - Never drops rows with partial missing values.
    """
    if raw is None or len(raw.columns) == 0:
        raise DataLoadError("文件中没有可用的列，请检查后重试。")
    frame = raw.dropna(how="all").dropna(axis=1, how="all").copy()
    if frame.empty or len(frame.columns) == 0:
        raise DataLoadError("文件中没有可分析的数据行，请检查后重试。")
    frame = normalise_columns(frame)
    frame = frame.reset_index(drop=True)
    notes = list(warnings or [])
    converted_numeric = 0
    converted_date = 0

    for name in frame.columns:
        series = frame[name]
        if pd.api.types.is_bool_dtype(series.dtype):
            continue
        if pd.api.types.is_datetime64_any_dtype(series.dtype):
            if isinstance(series.dtype, pd.DatetimeTZDtype):
                frame[name] = series.dt.tz_localize(None)
            continue

        if pd.api.types.is_numeric_dtype(series.dtype):
            # Integers such as 20260101 stored under a date-like header.
            if _DATE_WORD.search(str(name)):
                numeric_values = pd.to_numeric(series, errors="coerce")
                in_range = numeric_values.dropna().between(19000101, 21991231)
                if len(numeric_values.dropna()) > 0 and bool(in_range.all()):
                    parsed = pd.to_datetime(
                        numeric_values.astype("Int64").astype("string"),
                        format="%Y%m%d",
                        errors="coerce",
                    )
                    if parsed.notna().mean() >= 0.85:
                        frame[name] = parsed
                        converted_date += 1
            continue

        # Everything else is treated as text and normalised first.
        text_series = series.astype("string").str.strip()
        text_series = text_series.mask(text_series == "")
        non_null = text_series.dropna()
        if len(non_null) == 0:
            frame[name] = text_series
            continue

        # Do not turn identifiers/codes into numbers or dates.
        is_id_name = bool(_ID_WORD.search(str(name)))
        lowered = non_null.str.casefold()
        if not is_id_name and set(lowered.unique()).issubset(set(_BOOL_VALUES)):
            frame[name] = lowered.map(_BOOL_VALUES).astype("boolean")
            continue

        converted: pd.Series | None = None
        numeric_candidate = pd.to_numeric(
            text_series.str.replace(",", "", regex=False)
            .str.replace("，", "", regex=False)
            .str.replace("¥", "", regex=False)
            .str.replace("￥", "", regex=False),
            errors="coerce",
        )
        if not is_id_name and float(numeric_candidate.notna().sum()) / len(non_null) >= 0.95:
            converted = numeric_candidate
            converted_numeric += 1
        elif _DATE_WORD.search(str(name)):
            try:
                date_candidate = pd.to_datetime(text_series, errors="coerce", format="mixed")
            except (ValueError, TypeError, OverflowError):
                date_candidate = pd.Series(pd.NaT, index=text_series.index)
            if len(non_null) > 0 and float(date_candidate.notna().sum()) / len(non_null) >= 0.85:
                if isinstance(date_candidate.dtype, pd.DatetimeTZDtype):
                    date_candidate = date_candidate.dt.tz_localize(None)
                elif not pd.api.types.is_datetime64_any_dtype(date_candidate.dtype):
                    # Mixed offsets produce object dtype; UTC conversion makes
                    # comparisons safe and loses only presentation detail.
                    try:
                        date_candidate = pd.to_datetime(date_candidate, errors="coerce", utc=True).dt.tz_localize(None)
                    except (ValueError, TypeError):
                        date_candidate = pd.Series(pd.NaT, index=text_series.index)
                if len(non_null) > 0 and float(date_candidate.notna().sum()) / len(non_null) >= 0.85:
                    converted = date_candidate
                    converted_date += 1
        frame[name] = converted if converted is not None else text_series

    # Drop columns which became entirely empty after cleaning; keep all else.
    frame = frame.loc[:, ~frame.isna().all(axis=0)]
    if len(frame.columns) == 0:
        raise DataLoadError("清理空白内容后没有可分析的字段，请检查文件数据。")
    if converted_numeric:
        notes.append(f"已将 {converted_numeric} 个数字文本列转换为数值类型。")
    if converted_date:
        notes.append(f"已将 {converted_date} 个日期列转换为日期类型。")
    frame.attrs["warnings"] = notes
    return frame


# ---------------------------------------------------------------------------
# Schema discovery
# ---------------------------------------------------------------------------


def infer_schema(frame: pd.DataFrame) -> DataSchema:
    schema = DataSchema()
    n_rows = len(frame)
    for name in frame.columns:
        series = frame[name]
        if pd.api.types.is_bool_dtype(series.dtype):
            schema.boolean.append(name)
        elif pd.api.types.is_datetime64_any_dtype(series.dtype):
            schema.datetime.append(name)
        elif pd.api.types.is_numeric_dtype(series.dtype):
            unique = int(series.nunique(dropna=True))
            looks_id = bool(_ID_WORD.search(str(name))) and unique >= 50 and unique / max(1, n_rows) >= 0.8
            (schema.identifiers if looks_id else schema.numeric).append(name)
        else:
            unique = int(series.nunique(dropna=True))
            looks_id = bool(_ID_WORD.search(str(name))) and unique >= 50 and unique / max(1, n_rows) >= 0.8
            looks_unique_text = unique >= 50 and unique / max(1, n_rows) >= 0.98
            (schema.identifiers if (looks_id or looks_unique_text) else schema.text).append(name)

    for name in schema.categorical:
        unique = int(frame[name].nunique(dropna=True))
        if 2 <= unique <= 30:
            schema.low_cardinality.append(name)
        if 2 <= unique <= 50:
            schema.filterable.append(name)
    schema.low_cardinality.sort(key=lambda c: (int(frame[c].nunique(dropna=True)), c))
    schema.filterable.sort(key=lambda c: (int(frame[c].nunique(dropna=True)), c))
    return schema


# ---------------------------------------------------------------------------
# Quality checks, cleaning, profiles
# ---------------------------------------------------------------------------


def _kind(series: pd.Series) -> str:
    if pd.api.types.is_bool_dtype(series.dtype):
        return "布尔"
    if pd.api.types.is_datetime64_any_dtype(series.dtype):
        return "日期"
    if pd.api.types.is_numeric_dtype(series.dtype):
        return "数值"
    return "文本"


def _numeric_columns(frame: pd.DataFrame) -> list[str]:
    return [
        c
        for c in frame.columns
        if pd.api.types.is_numeric_dtype(frame[c].dtype) and not pd.api.types.is_bool_dtype(frame[c].dtype)
    ]


def _text_columns(frame: pd.DataFrame) -> list[str]:
    return [c for c in frame.columns if _kind(frame[c]) == "文本"]


def cleaning_summary(frame: pd.DataFrame) -> dict[str, int]:
    numeric = _numeric_columns(frame)
    text = _text_columns(frame)
    dates = [c for c in frame.columns if _kind(frame[c]) == "日期"]
    return {
        "rows": int(len(frame)),
        "duplicates": int(frame.duplicated().sum()),
        "numeric_missing": int(frame[numeric].isna().sum().sum()) if numeric else 0,
        "text_missing": int(frame[text].isna().sum().sum()) if text else 0,
        "date_missing": int(frame[dates].isna().sum().sum()) if dates else 0,
        "total_missing": int(frame.isna().sum().sum()),
    }


def clean_dataframe(
    frame: pd.DataFrame,
    *,
    remove_duplicates: bool = True,
    fill_numeric: bool = True,
    fill_text: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply opt-in cleaning and return a copy plus a readable log.

    Numeric gaps are filled with the column median and text gaps with "未知".
    Date gaps are intentionally left untouched. The input frame is not mutated.
    """
    cleaned = frame.copy()
    log: dict[str, Any] = {
        "remove_duplicates": bool(remove_duplicates),
        "fill_numeric": bool(fill_numeric),
        "fill_text": bool(fill_text),
        "removed_duplicates": 0,
        "filled_numeric": 0,
        "filled_text": 0,
        "before_rows": int(len(cleaned)),
        "after_rows": int(len(cleaned)),
    }
    if remove_duplicates:
        before = len(cleaned)
        cleaned = cleaned.drop_duplicates().reset_index(drop=True)
        log["removed_duplicates"] = int(before - len(cleaned))
    if fill_numeric:
        for column in _numeric_columns(cleaned):
            missing = int(cleaned[column].isna().sum())
            if missing == 0:
                continue
            median = cleaned[column].median()
            if pd.notna(median):
                cleaned[column] = cleaned[column].fillna(median)
                log["filled_numeric"] += missing
    if fill_text:
        for column in _text_columns(cleaned):
            missing = int(cleaned[column].isna().sum())
            if missing == 0:
                continue
            cleaned[column] = cleaned[column].fillna(MISSING_TEXT)
            log["filled_text"] += missing
    log["after_rows"] = int(len(cleaned))
    cleaned.attrs["warnings"] = list(frame.attrs.get("warnings", []))
    return cleaned, log


def column_profile(frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Per-column completeness and type-aware descriptive statistics."""
    rows: list[dict[str, Any]] = []
    for name in frame.columns:
        series = frame[name]
        kind = _kind(series)
        valid = series.dropna()
        total = len(series)
        missing = int(series.isna().sum())
        entry: dict[str, Any] = {
            "字段": name,
            "类型": kind,
            "唯一值": int(valid.nunique()),
            "缺失值": missing,
            "缺失率": missing / total if total else 0.0,
            "最小值": None,
            "均值": None,
            "最大值": None,
        }
        if kind == "数值" and len(valid) > 0:
            entry["最小值"] = float(valid.min())
            entry["均值"] = float(valid.mean())
            entry["最大值"] = float(valid.max())
        rows.append(entry)
    return rows


def _display_value(value: Any, kind: str) -> str:
    if pd.isna(value):
        return "—"
    if kind == "日期":
        try:
            stamp = pd.Timestamp(value)
            return stamp.strftime("%Y-%m-%d") if stamp.time() == pd.Timestamp(0).time() else stamp.strftime("%Y-%m-%d %H:%M")
        except (ValueError, TypeError):
            return str(value)
    if kind == "布尔":
        return "是" if bool(value) else "否"
    if kind == "数值":
        return f"{float(value):,.2f}"
    return str(value)


def column_detail(frame: pd.DataFrame, column: str) -> dict[str, Any]:
    """Detailed profile for one column, ready for rendering."""
    series = frame[column]
    kind = _kind(series)
    valid = series.dropna()
    total = len(series)
    missing = int(series.isna().sum())
    detail: dict[str, Any] = {
        "column": column,
        "kind": kind,
        "total": int(total),
        "non_null": int(len(valid)),
        "missing": missing,
        "missing_rate": missing / total if total else 0.0,
        "unique": int(valid.nunique()),
        "stats": [],
        "range": "",
        "top_values": [],
    }
    if kind == "数值" and len(valid) > 0:
        detail["stats"] = [
            ("最小值", f"{float(valid.min()):,.2f}"),
            ("下四分位", f"{float(valid.quantile(0.25)):,.2f}"),
            ("中位数", f"{float(valid.median()):,.2f}"),
            ("均值", f"{float(valid.mean()):,.2f}"),
            ("上四分位", f"{float(valid.quantile(0.75)):,.2f}"),
            ("最大值", f"{float(valid.max()):,.2f}"),
            ("标准差", f"{float(valid.std(ddof=0)):,.2f}"),
        ]
    elif kind == "日期" and len(valid) > 0:
        detail["range"] = f"{_display_value(valid.min(), '日期')} 至 {_display_value(valid.max(), '日期')}"
    elif len(valid) > 0:
        counts = valid.value_counts(dropna=True).head(8)
        for value, count in counts.items():
            detail["top_values"].append(
                {
                    "value": _display_value(value, kind),
                    "count": int(count),
                    "share": float(count) / len(valid) if len(valid) else 0.0,
                }
            )
    return detail
