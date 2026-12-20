"""InsightLab · 数据分析工作台 — Streamlit entrypoint.

Run locally from the repository root:
    streamlit run app.py
"""

from __future__ import annotations

import hashlib
import html
import math
import sys
from pathlib import Path
from typing import Any

import pandas as pd
import streamlit as st

# ``streamlit run`` normally adds the entrypoint directory to sys.path. Make
# that explicit so local runner variants and hosted launches resolve the
# bundled package the same way.
_APP_DIR = Path(__file__).resolve().parent
if str(_APP_DIR) not in sys.path:
    sys.path.insert(0, str(_APP_DIR))

from insightlab.analysis import (
    AGG_LABELS,
    TIME_GRAIN_LABELS,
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
from insightlab.charts import (
    bar_figure,
    heatmap_figure,
    histogram_figure,
    line_figure,
    scatter_figure,
)
from insightlab.data import (
    DataLoadError,
    cleaning_summary,
    clean_dataframe,
    column_detail,
    column_profile,
    infer_schema,
    load_uploaded,
)
from insightlab.theme import (
    APP_CSS,
    card_header,
    format_compact,
    format_delta,
    format_full,
)


BASE_DIR = _APP_DIR
SAMPLE_PATH = BASE_DIR / "data" / "retail_sales.csv"
PAGES = ["经营总览", "探索分析", "相关性洞察", "数据质量", "明细数据"]
PAGE_KEYS = dict(zip(PAGES, ["overview", "explore", "correlations", "quality", "data"]))
PAGE_FROM_QUERY = {value: key for key, value in PAGE_KEYS.items()}
RECORD = "__record_count__"
COLOR_NONE = "__no_color__"
CHART_CONFIG = {"displayModeBar": False}
MAX_FILTER_COLUMNS = 8


EXTRA_CSS = """
<style>
.data-table-wrap { overflow-x: auto; margin-top: 4px; border: 1px solid #EAF0F7; border-radius: 13px; }
.data-table { width: 100%; border-collapse: collapse; font-size: .78rem; color: #334155; min-width: 810px; }
.data-table th { text-align: left; font-size: .67rem; letter-spacing: .04em; color: #7C8BA1; font-weight: 650; background: #F8FAFD; padding: 10px 12px; white-space: nowrap; border-bottom: 1px solid #EAF0F7; }
.data-table td { padding: 10px 12px; border-bottom: 1px solid #F1F5FA; white-space: nowrap; font-variant-numeric: tabular-nums; }
.data-table tr:last-child td { border-bottom: none; }
.data-table tbody tr:hover { background: #F8FBFF; }
.data-table .col-name { color: #1E293B; font-weight: 650; }
.data-table .has-missing { color: #B45309; font-weight: 700; }
.freq-list.detail-freq .freq-row { grid-template-columns: minmax(86px, 150px) minmax(0, 1fr) 108px; }
.freq-list.detail-freq .freq-count { font-size: .69rem; }
[data-testid="stSidebar"] [data-testid="stExpander"] { border: 1px solid #E7EEF7; border-radius: 12px; background: #FAFCFF; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary { padding: .35rem .65rem; font-size: .77rem; color: #475569; font-weight: 600; }
[data-testid="stSidebar"] [data-testid="stCheckbox"] label p { font-size: .76rem; color: #526176; }
</style>
"""


# ---------------------------------------------------------------------------
# Small UI building blocks
# ---------------------------------------------------------------------------


def esc(value: Any) -> str:
    """Escape all values interpolated into custom HTML."""
    return html.escape(str(value), quote=True)


def show(markup: str) -> None:
    """Render one compact HTML fragment without Markdown surprises."""
    st.markdown(" ".join(part.strip() for part in markup.splitlines()), unsafe_allow_html=True)


def _icon(name: str) -> str:
    paths = {
        "revenue": '<rect x="3" y="6" width="18" height="13" rx="3"/><path d="M3 10h18"/><path d="M16 15h2"/>',
        "profit": '<path d="M4 17l5-5 4 3 7-8"/><path d="M15 7h5v5"/>',
        "margin": '<path d="M19 5L5 19"/><circle cx="7" cy="7" r="2.3"/><circle cx="17" cy="17" r="2.3"/>',
        "records": '<path d="M7 3h10a2 2 0 012 2v14a2 2 0 01-2 2H7a2 2 0 01-2-2V5a2 2 0 012-2z"/><path d="M9 8h6M9 12h6M9 16h4"/>',
        "chart": '<path d="M4 20V10M10 20V4M16 20v-8M22 20H2"/>',
        "spark": '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8L12 3z"/><path d="M19 15l.7 2.3L22 18l-2.3.7L19 21l-.7-2.3L16 18l2.3-.7L19 15z"/>',
        "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6"/><circle cx="12" cy="7.6" r=".9" fill="currentColor" stroke="none"/>',
        "filter": '<path d="M3 5h18l-7 8v5l-4 2v-7L3 5z"/>',
        "check": '<path d="M20 6L9 17l-5-5"/>',
        "layers": '<path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 12l9 5 9-5"/><path d="M3 16l9 5 9-5"/>',
        "grid": '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
        "download": '<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 20h16"/>',
        "search": '<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>',
        "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    }
    return (
        '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
        f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths.get(name, paths["info"])}</svg>'
    )


def _empty_html(title: str, text: str, icon: str = "info") -> str:
    return (
        '<div class="empty-state">'
        f'<div class="empty-icon">{_icon(icon)}</div>'
        f'<div class="empty-title">{esc(title)}</div>'
        f'<div class="empty-text">{esc(text)}</div>'
        "</div>"
    )


def _insights_html(items: list[tuple[str, str, str]]) -> str:
    tones = [("#EAF2FF", "#2563EB"), ("#E7F8F5", "#0D9488"), ("#FFF5E6", "#B45309")]
    parts = ['<div class="insight-list">']
    for index, (kicker, text, tone) in enumerate(items[:3]):
        soft, accent = tones[index % len(tones)]
        parts.append(
            f'<div class="insight-item"><div class="insight-num" style="--soft:{soft};--accent:{accent}">'
            f"{index + 1:02d}</div><div><div class=\"insight-kicker\">{esc(kicker)}</div>"
            f'<div class="insight-text {esc(tone)}">{text}</div></div></div>'
        )
    parts.append('</div><div class="insight-footnote">洞察基于当前筛选范围自动计算，仅供辅助判断。</div>')
    return "".join(parts)


def _chips_html(items: list[tuple[str, str]]) -> str:
    cells = "".join(
        f'<div class="quality-chip"><div class="quality-chip-label">{esc(label)}</div>'
        f'<div class="quality-chip-value">{esc(value)}</div></div>'
        for label, value in items
    )
    return f'<div class="quality-summary">{cells}</div>'


def _freq_html(rows: list[tuple[str, int, str]], total: int, extra_class: str = "") -> str:
    parts = [f'<div class="freq-list {extra_class}">']
    for label, count, right_text in rows:
        width = max(0.0, min(100.0, (count / total * 100) if total else 0.0))
        parts.append(
            f'<div class="freq-row"><div class="freq-label" title="{esc(label)}">{esc(label)}</div>'
            f'<div class="freq-track"><div class="freq-bar" style="width:{width:.2f}%"></div></div>'
            f'<div class="freq-count" title="{esc(right_text)}">{esc(right_text)}</div></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def _clean_number(value: Any) -> bool:
    try:
        return value is not None and math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def _safe_multiselect(
    label: str,
    options: list[Any],
    default: list[Any],
    key: str,
    max_selections: int | None = None,
    placeholder: str = "请选择",
) -> list[Any]:
    """Keep widget state valid after a dataset or option change."""
    existing = st.session_state.get(key, default)
    if not isinstance(existing, (list, tuple)):
        existing = list(default)
    valid = [item for item in existing if item in options]
    if max_selections is not None:
        valid = valid[:max_selections]
    st.session_state[key] = valid
    return st.multiselect(
        label,
        options,
        key=key,
        max_selections=max_selections,
        placeholder=placeholder,
    )


def _selectbox(
    label: str,
    options: list[Any],
    default: Any,
    key: str,
    format_func: Any = None,
    **kwargs: Any,
) -> Any:
    """Keep selectbox state valid when the available columns change."""
    if st.session_state.get(key) not in options:
        st.session_state[key] = default if default in options else options[0]
    return st.selectbox(
        label,
        options,
        key=key,
        format_func=format_func or str,
        **kwargs,
    )


def _chart(fig: Any, key: str) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, config=CHART_CONFIG, key=key)


# ---------------------------------------------------------------------------
# Data loading and session callbacks
# ---------------------------------------------------------------------------


@st.cache_data(show_spinner=False, max_entries=4)
def _load_sample(version: int) -> tuple[pd.DataFrame, dict[str, Any]]:
    del version  # only there to bust the cache if the bundled CSV changes
    return load_uploaded(SAMPLE_PATH.read_bytes(), "retail_sales.csv")


@st.cache_data(show_spinner=False, max_entries=8)
def _load_uploaded(file_bytes: bytes, filename: str) -> tuple[pd.DataFrame, dict[str, Any]]:
    return load_uploaded(file_bytes, filename)


def _reset_to_sample() -> None:
    st.session_state.pop("data_upload", None)
    st.session_state["_flash"] = "已切换回内置零售示例数据，筛选条件也已重置。"


def _clear_filters() -> None:
    for key in list(st.session_state.keys()):
        if str(key).startswith("flt_"):
            st.session_state.pop(key, None)


def _clear_detail_search() -> None:
    st.session_state.pop("detail_search", None)


def _clear_filter_state_if_new_data(fingerprint: str) -> None:
    if st.session_state.get("_data_fp") == fingerprint:
        return
    st.session_state["_data_fp"] = fingerprint
    for key in list(st.session_state.keys()):
        if str(key).startswith(("flt_", "exp_", "corr_", "qual_", "detail_")):
            st.session_state.pop(key, None)


def _format_widget_options(series: pd.Series) -> tuple[list[str], dict[str, Any]]:
    values = series.dropna().unique().tolist()
    values.sort(key=lambda value: str(value))
    labels: list[str] = []
    mapping: dict[str, Any] = {}
    used: set[str] = set()
    for value in values:
        label = str(value)
        if label == "nan" or label in used:
            continue
        used.add(label)
        labels.append(label)
        mapping[label] = value
    return labels, mapping


def _period_label(ctx: dict[str, Any]) -> str:
    if ctx["date_col"] and ctx["date_filter"] is not None:
        start, end = ctx["date_filter"]
        return f"{start:%Y.%m.%d} – {end:%Y.%m.%d}"
    bounds = ctx.get("date_bounds")
    if ctx["date_col"] and bounds and bounds[0] is not None:
        return f"{bounds[0]:%Y.%m.%d} – {bounds[1]:%Y.%m.%d}"
    return "无日期维度"


def _dataset_card(ctx: dict[str, Any]) -> str:
    log = ctx["log"]
    cleaned_changed = bool(log.get("removed_duplicates") or log.get("filled_numeric") or log.get("filled_text"))
    if ctx["is_sample"]:
        badge = "示例数据"
    elif ctx["load_error"]:
        badge = "示例 · 回退"
    else:
        suffix = " · 已清洗" if cleaned_changed else ""
        badge = ("Excel" if ctx["meta"].get("source") == "xlsx" else "CSV") + suffix
    rows = len(ctx["filtered"])
    total_rows = len(ctx["cleaned"])
    rows_text = f"{rows:,}/{total_rows:,} 行" if ctx["active_filters"] else f"{total_rows:,} 行 · {len(ctx['cleaned'].columns)} 列"
    meta = ctx["meta"]
    filename = str(meta.get("filename") or "retail_sales.csv")
    if ctx["is_sample"]:
        meta_text = "合成零售订单 · 2026.01.01 – 2026.06.29"
    else:
        sheet = meta.get("sheet")
        source_text = f"Sheet · {sheet}" if sheet and str(sheet).lower() not in {"sheet1", "sheet 1"} else "首个非空工作表"
        meta_text = f"{source_text} · 原始 {len(ctx['raw_summary']['rows']):,} 行"
    badge_class = " cleaned" if cleaned_changed and not ctx["is_sample"] else ""
    return (
        '<div class="dataset-card"><div class="dataset-card-top">'
        f'<span class="source-badge{badge_class}">{esc(badge)}</span>'
        f'<span class="dataset-rows">{esc(rows_text)}</span></div>'
        f'<div class="dataset-name" title="{esc(filename)}">{esc(filename)}</div>'
        f'<div class="dataset-meta">{esc(meta_text)}</div></div>'
    )


# ---------------------------------------------------------------------------
# Sidebar: navigation -> data source -> cleaning -> filters
# ---------------------------------------------------------------------------


def render_sidebar() -> dict[str, Any]:
    with st.sidebar:
        show(
            '<div class="brand"><div class="brand-mark" aria-hidden="true"><i></i><i></i><i></i></div>'
            '<div><div class="brand-name">Insight<span>Lab</span></div>'
            '<div class="brand-sub">DATA, MADE CLEAR.</div></div></div>'
            '<p class="side-intro">把原始数据，变成清晰决策。<br>上传、清洗、分析，在一个工作台完成。</p>'
        )
        # Keep navigation near the top of the sidebar. Uploaded datasets can
        # expose up to eight filters, so a bottom navigation would easily fall
        # below the fold on laptop screens.
        show('<div class="section-label">工作台</div>')
        if "nav" not in st.session_state:
            requested = st.query_params.get("page")
            if isinstance(requested, (list, tuple)):
                requested = requested[0] if requested else None
            mapped = PAGE_FROM_QUERY.get(str(requested).lower()) if requested else None
            if mapped:
                st.session_state["nav"] = mapped
        st.radio("工作台导航", PAGES, key="nav", label_visibility="collapsed")

        show('<div class="section-label">01 / 数据源</div>')
        dataset_slot = st.empty()

        uploaded = st.file_uploader(
            "上传你的数据",
            type=["csv", "xlsx"],
            key="data_upload",
            label_visibility="collapsed",
            help="CSV 支持 UTF-8 / GB18030 等常见编码；Excel 读取第一个非空工作表。",
        )
        st.caption("CSV / XLSX · 最大 25 MB · 最多 100,000 行")

        if uploaded is not None:
            st.button(
                "恢复内置示例",
                key="reset_sample_button",
                on_click=_reset_to_sample,
                icon=":material/restart_alt:",
                width="stretch",
            )

        load_error: str | None = None
        if uploaded is not None:
            file_bytes = uploaded.getvalue()
            upload_id = hashlib.sha1(file_bytes).hexdigest()[:12]
            fingerprint = f"upload:{upload_id}:{uploaded.name}:{uploaded.size}"
            try:
                raw, meta = _load_uploaded(file_bytes, uploaded.name)
                is_sample = False
            except DataLoadError as exc:
                load_error = str(exc)
                raw, meta = _load_sample(SAMPLE_PATH.stat().st_mtime_ns)
                is_sample = True
                fingerprint = f"fallback:{fingerprint}"
            except Exception:
                load_error = "文件解析失败，请确认它是有效的 CSV 或 XLSX 文件。"
                raw, meta = _load_sample(SAMPLE_PATH.stat().st_mtime_ns)
                is_sample = True
                fingerprint = f"fallback:{fingerprint}"
        else:
            raw, meta = _load_sample(SAMPLE_PATH.stat().st_mtime_ns)
            is_sample = True
            fingerprint = "sample"

        _clear_filter_state_if_new_data(fingerprint)
        raw = raw.copy()
        meta = dict(meta)
        raw_summary = cleaning_summary(raw)
        warnings = list(meta.get("warnings") or [])
        if raw.attrs.get("warnings"):
            warnings.extend(str(item) for item in raw.attrs["warnings"])
        warnings = list(dict.fromkeys(warnings))

        with st.expander("清洗规则", expanded=False):
            remove_duplicates = st.checkbox("移除完全重复的行", value=True, key="opt_dedup")
            fill_numeric = st.checkbox("数值缺失 → 列中位数", value=True, key="opt_fill_numeric")
            fill_text = st.checkbox("文本缺失 → 未知", value=True, key="opt_fill_text")
            st.caption("日期缺失不自动填补；清洗只作用于当前会话，不改写原始文件。")

        cleaned, log = clean_dataframe(
            raw,
            remove_duplicates=remove_duplicates,
            fill_numeric=fill_numeric,
            fill_text=fill_text,
        )
        schema = infer_schema(cleaned)
        roles = detect_roles(cleaned, schema)
        date_col = roles.get("date")
        bounds = date_bounds(cleaned[date_col]) if date_col else (None, None)

        show('<div class="section-label">02 / 筛选范围</div>')
        active_filters = 0
        date_filter: tuple[pd.Timestamp, pd.Timestamp] | None = None
        category_filters: dict[str, list[Any]] = {}

        if date_col and bounds[0] is not None and bounds[1] is not None:
            min_day, max_day = bounds[0].date(), bounds[1].date()
            date_key = "flt__date_range"
            existing = st.session_state.get(date_key)
            valid_existing = (
                isinstance(existing, (tuple, list))
                and len(existing) == 2
                and all(min_day <= pd.Timestamp(item).date() <= max_day for item in existing)
            )
            if not valid_existing:
                st.session_state[date_key] = (min_day, max_day)
            picked = st.date_input(
                f"{date_col}范围",
                min_value=min_day,
                max_value=max_day,
                key=date_key,
                format="YYYY/MM/DD",
            )
            if isinstance(picked, (tuple, list)) and len(picked) == 2:
                start = pd.Timestamp(picked[0]).normalize()
                end = pd.Timestamp(picked[1]).normalize()
                if end < start:
                    start, end = end, start
                date_filter = (start, end)
                if start.date() != min_day or end.date() != max_day:
                    active_filters += 1
            elif isinstance(picked, (tuple, list)) and len(picked) == 1:
                day = pd.Timestamp(picked[0]).normalize()
                date_filter = (day, day)
                active_filters += 1
            else:
                date_filter = None

        filter_cols: list[str] = []
        preferred = roles.get("category")
        if preferred in schema.filterable and preferred not in filter_cols:
            filter_cols.append(preferred)
        for column in schema.filterable:
            if column not in filter_cols and column != date_col:
                filter_cols.append(column)
        filter_cols = filter_cols[:MAX_FILTER_COLUMNS]

        for column in filter_cols:
            labels, mapping = _format_widget_options(cleaned[column])
            if len(labels) < 2:
                continue
            selected_labels = _safe_multiselect(
                column,
                labels,
                [],
                f"flt_{column}",
                placeholder="全部",
            )
            if selected_labels:
                category_filters[column] = [mapping[label] for label in selected_labels]
                active_filters += 1

        filtered = apply_filters(
            cleaned,
            date_col=date_col if date_filter is not None else None,
            date_range=date_filter,
            categories=category_filters,
        )
        if active_filters:
            st.button(
                "清除全部筛选",
                key="clear_filters_button",
                on_click=_clear_filters,
                icon=":material/filter_alt_off:",
                width="stretch",
            )

        ctx: dict[str, Any] = {
            "raw": raw,
            "raw_summary": raw_summary,
            "cleaned": cleaned,
            "log": log,
            "schema": schema,
            "roles": roles,
            "date_col": date_col,
            "date_bounds": bounds,
            "date_filter": date_filter,
            "category_filters": category_filters,
            "filtered": filtered,
            "meta": meta,
            "meta_warnings": warnings,
            "is_sample": is_sample,
            "load_error": load_error,
            "active_filters": active_filters,
        }
        dataset_slot.markdown(_dataset_card(ctx), unsafe_allow_html=True)

        flash = st.session_state.pop("_flash", None)
        if flash:
            show(f'<div class="callout success">{esc(flash)}</div>')
        if load_error:
            show(
                f'<div class="source-warning"><strong>上传未成功</strong> · {esc(load_error)} '
                "当前已自动回退到内置示例数据。</div>"
            )
        if warnings:
            warning_text = "；".join(warnings[:2])
            if len(warnings) > 2:
                warning_text += f"；另有 {len(warnings) - 2} 条提示"
            show(f'<div class="source-warning"><strong>解析提示</strong> · {esc(warning_text)}</div>')

        show(
            '<div class="side-foot">数据仅在当前应用会话中处理，不写入服务器磁盘。<br>'
            "Built with Streamlit · 示例为合成数据</div>"
        )
    return ctx


# ---------------------------------------------------------------------------
# Page chrome
# ---------------------------------------------------------------------------


PAGE_HEADINGS = {
    "overview": ("OVERVIEW · 经营总览", "经营总览", "从关键指标到趋势与结构，快速掌握当前业务状态。"),
    "explore": ("EXPLORE · 探索分析", "探索分析", "自由组合指标、聚合方式与维度，让数据回答你的下一个问题。"),
    "correlations": ("CORRELATIONS · 相关性洞察", "相关性洞察", "比较数值字段之间的线性关系，找到值得进一步验证的业务假设。"),
    "quality": ("QUALITY · 数据质量", "数据质量", "检查数据完整性与字段特征，知道每一份结论建立在怎样的数据之上。"),
    "data": ("DATA · 明细数据", "明细数据", "检索、查看并导出当前筛选范围的明细记录。"),
}


def _render_page_head(ctx: dict[str, Any], page_key: str) -> None:
    eyebrow, title, subtitle = PAGE_HEADINGS[page_key]
    show(
        '<div class="page-head">'
        f'<div class="eyebrow">{esc(eyebrow)}</div>'
        f"<h1>{esc(title)}</h1>"
        f"<p>{esc(subtitle)}</p></div>"
    )
    active = ctx["active_filters"]
    pill = f"已应用 {active} 项筛选" if active else "全部数据"
    pill_class = "" if active else " plain"
    show(
        '<div class="scope-strip"><span class="scope-dot"></span><span>分析范围</span>'
        f'<span class="scope-sep">/</span><span><strong>{len(ctx["filtered"]):,}</strong> 行 · '
        f'<strong>{len(ctx["filtered"].columns)}</strong> 个字段</span>'
        f'<span class="scope-sep">/</span><span>{esc(_period_label(ctx))}</span>'
        f'<span class="scope-pill{pill_class}">{esc(pill)}</span></div>'
    )


def _render_footer() -> None:
    show(
        '<div class="app-footer"><b>InsightLab</b> · 数据分析工作台　'
        "本地运行 / Streamlit Community Cloud　·　上传数据仅在当前会话中处理</div>"
    )


def _no_filtered_data() -> None:
    with st.container(border=True):
        show(
            _empty_html(
                "当前筛选范围没有数据",
                "试着放宽日期范围，或在左侧清除部分分类筛选后再查看。",
                "filter",
            )
        )


# ---------------------------------------------------------------------------
# Page 1 — Overview
# ---------------------------------------------------------------------------


def _tone_styles(metric: dict[str, Any], index: int) -> tuple[str, str, str, str]:
    fallback = [
        ("chart", "#2563EB", "#EAF2FF", "#E8F1FF"),
        ("spark", "#0D9488", "#E6F7F4", "#DCF5F0"),
        ("layers", "#D97706", "#FFF4DF", "#FDEDD2"),
        ("records", "#7C3AED", "#F1EBFF", "#ECE2FF"),
    ]
    role = metric.get("role") or metric.get("key")
    if role == "primary":
        return ("revenue", "#2563EB", "#EAF2FF", "#E8F1FF")
    if role == "secondary":
        return ("profit" if metric.get("label") == "利润" else "layers", "#0D9488", "#E6F7F4", "#DCF5F0")
    if role == "margin":
        return ("margin", "#D97706", "#FFF4DF", "#FDEDD2")
    if metric.get("key") == "records":
        return ("records", "#7C3AED", "#F1EBFF", "#ECE2FF")
    return fallback[index % len(fallback)]


def _kpi_card(metric: dict[str, Any], index: int, previous: dict[str, Any] | None) -> str:
    icon_name, accent, soft, tint = _tone_styles(metric, index)
    fmt = metric.get("format", "number")
    value = metric.get("value")
    if _clean_number(value):
        if fmt == "percent":
            display, unit = f"{float(value):.1f}", "%"
        elif fmt == "integer":
            display, unit = f"{int(round(float(value))):,}", ""
        else:
            display, unit = format_compact(float(value)), ""
        tooltip = format_full(float(value)) + ("%" if fmt == "percent" else "")
    else:
        display, unit, tooltip = "—", "", "无可计算的值"

    foot = ""
    if previous is not None and metric["key"] in previous and _clean_number(value):
        old = previous[metric["key"]].get("value")
        if _clean_number(old):
            if fmt == "percent":
                change = float(value) - float(old)
                if abs(change) < 0.05:
                    pill = '<span class="delta-pill delta-flat">基本持平</span>'
                else:
                    css = "delta-up" if change > 0 else "delta-down"
                    pill = f'<span class="delta-pill {css}">{change:+.1f} pp</span>'
            else:
                change = percent_change(float(value), float(old))
                if change is None:
                    pill = '<span class="delta-pill delta-flat">上期无基数</span>'
                elif abs(change) < 0.05:
                    pill = '<span class="delta-pill delta-flat">基本持平</span>'
                else:
                    css = "delta-up" if change > 0 else "delta-down"
                    pill = f'<span class="delta-pill {css}">{format_delta(change)}</span>'
            foot = f'<div class="kpi-foot">{pill}<span class="delta-note">较上期</span></div>'

    if not foot:
        if fmt == "integer":
            note = "按唯一标识去重" if metric.get("label") == "订单数" else "当前范围"
        elif fmt == "percent":
            note = "利润总额 ÷ 销售额"
        elif metric.get("role") in {"primary", "secondary"}:
            note = "当前筛选范围合计"
        else:
            note = "当前筛选范围"
        foot = f'<div class="kpi-foot"><span class="delta-note">{esc(note)}</span></div>'

    return (
        f'<div class="kpi-card" style="--accent:{accent};--soft:{soft};--tint:{tint}" title="{esc(tooltip)}">'
        f'<div class="kpi-top"><span class="kpi-label">{esc(metric.get("label", "指标"))}</span>'
        f'<span class="kpi-icon">{_icon(icon_name)}</span></div>'
        f'<div class="kpi-value">{esc(display)}<span class="kpi-unit">{esc(unit)}</span></div>{foot}</div>'
    )


def _previous_filtered_frame(ctx: dict[str, Any]) -> pd.DataFrame | None:
    if ctx["date_filter"] is None or not ctx["date_col"]:
        return None
    start, end = ctx["date_filter"]
    prev_start, prev_end = previous_period(start, end)
    if prev_start is None or prev_end is None:
        return None
    previous = apply_filters(
        ctx["cleaned"],
        date_col=ctx["date_col"],
        date_range=(prev_start, prev_end),
        categories=ctx["category_filters"],
    )
    return previous if not previous.empty else None


def _bucket_label(value: Any, grain: str) -> str:
    stamp = pd.Timestamp(value)
    if grain == "month":
        return stamp.strftime("%Y-%m")
    if grain == "quarter":
        return f"{stamp.year} Q{(stamp.month - 1) // 3 + 1}"
    return stamp.strftime("%Y-%m-%d")


def _grain_name(grain: str) -> str:
    return {"day": "日", "week": "周", "month": "月", "quarter": "季度"}.get(grain, grain)


def _business_dimensions(
    frame: pd.DataFrame,
    schema: Any,
    roles: dict[str, Any],
    exclude: set[str] | None = None,
) -> list[str]:
    exclude = exclude or set()
    candidates = [c for c in schema.low_cardinality if c in frame.columns and c not in exclude]
    keywords = ("地区", "区域", "大区", "省份", "城市", "渠道", "门店", "部门", "客户类型", "品牌")
    ordered: list[str] = []
    for keyword in keywords:
        for column in candidates:
            if keyword in str(column) and column not in ordered:
                ordered.append(column)
    for column in candidates:
        if column not in ordered:
            ordered.append(column)
    return ordered


def _overview_insights(
    ctx: dict[str, Any],
    metrics: list[dict[str, Any]],
    trend: pd.DataFrame,
    grain: str | None,
) -> list[tuple[str, str, str]]:
    data = ctx["filtered"]
    roles = ctx["roles"]
    schema = ctx["schema"]
    primary = roles.get("primary")
    metric_name = primary or "记录数"
    metric_col = primary if primary else None
    agg = "sum" if primary else "count"
    agg_label = "合计" if primary else ""
    insights: list[tuple[str, str, str]] = []

    if roles.get("date") and grain and not trend.empty:
        peak = trend.loc[trend["value"].idxmax()]
        peak_label = _bucket_label(peak["group"], grain)
        peak_value = float(peak["value"])
        text = f"<strong>{esc(peak_label)}</strong> 为区间峰值，{esc(metric_name)}{agg_label}达 <strong>{format_compact(peak_value)}</strong>"
        peak_pos = int(trend["value"].to_numpy().argmax()) if len(trend) else -1
        change: float | None = None
        if peak_pos > 0:
            change = percent_change(peak_value, float(trend.iloc[peak_pos - 1]["value"]))
            if change is not None and abs(change) >= 0.05:
                direction = "上升" if change > 0 else "下降"
                text += f"，较前一{_grain_name(grain)}{direction} <strong>{abs(change):.1f}%</strong>"
        tone = "positive" if change is not None and change > 0 else "negative" if change is not None and change < 0 else ""
        insights.append(("趋势焦点", text + "。", tone))
    elif roles.get("date"):
        insights.append(("趋势焦点", "日期字段已识别，但当前范围没有可汇总的数值记录。", ""))
    else:
        insights.append(("趋势焦点", "当前数据没有可识别的日期字段，暂不展示时间趋势。", ""))

    category = roles.get("category")
    used_dimensions: set[str] = set()
    if category and category in data.columns:
        grouped = aggregate_by_dimension(data, category, metric_col, agg=agg, top_n=None, time_grain=None)
        if not grouped.empty:
            used_dimensions.add(category)
            total = float(grouped["value"].sum())
            top = grouped.iloc[0]
            share = float(top["value"]) / total * 100 if total > 0 else None
            text = f"<strong>{esc(top['group'])}</strong> 在「{esc(category)}」中{esc(metric_name)}{agg_label}最高"
            if share is not None:
                text += f"，占当前范围的 <strong>{share:.1f}%</strong>"
            if len(grouped) > 1:
                text += f"；其次是 {esc(grouped.iloc[1]['group'])}（{format_compact(float(grouped.iloc[1]['value']))}）"
            insights.append(("结构亮点", text + "。", ""))

    dim2_candidates = _business_dimensions(data, schema, roles, exclude=used_dimensions | {category})
    dim2 = dim2_candidates[0] if dim2_candidates else None
    if dim2:
        grouped = aggregate_by_dimension(data, dim2, metric_col, agg=agg, top_n=2, time_grain=None)
        if not grouped.empty:
            total = float(aggregate_by_dimension(data, dim2, metric_col, agg=agg, top_n=None)["value"].sum())
            top = grouped.iloc[0]
            text = f"「{esc(dim2)}」中 <strong>{esc(top['group'])}</strong> 领先，{esc(metric_name)}{agg_label}为 <strong>{format_compact(float(top['value']))}</strong>"
            if total > 0:
                text += f"，占该维度 {float(top['value']) / total * 100:.1f}%"
            if len(grouped) > 1:
                text += f"；{esc(grouped.iloc[1]['group'])} 以 {format_compact(float(grouped.iloc[1]['value']))} 位列第二"
            insights.append(("区域/渠道机会", text + "。", ""))

    if len(insights) < 3:
        revenue = roles.get("revenue")
        profit = roles.get("profit")
        if revenue and profit and revenue in data.columns and profit in data.columns:
            rev_total = float(pd.to_numeric(data[revenue], errors="coerce").sum())
            profit_total = float(pd.to_numeric(data[profit], errors="coerce").sum())
            if rev_total > 0:
                margin = profit_total / rev_total * 100
                tone = "positive" if margin >= 10 else "negative" if margin < 0 else ""
                insights.append((
                    "盈利质量",
                    f"整体利润率为 <strong>{margin:.1f}%</strong>，{esc(metric_name)}合计 <strong>{format_full(rev_total)}</strong>。",
                    tone,
                ))
        elif len(data.columns):
            insights.append((
                "分析提示",
                f"当前范围已识别 <strong>{len(schema.numeric)}</strong> 个数值字段，可前往「探索分析」继续拆解。",
                "",
            ))

    return insights[:3]


def _page_overview(ctx: dict[str, Any]) -> None:
    _render_page_head(ctx, "overview")
    data = ctx["filtered"]
    if data.empty:
        _no_filtered_data()
        return

    roles = ctx["roles"]
    schema = ctx["schema"]
    primary = roles.get("primary")
    metric_col = primary if primary else None
    metric_name = primary or "记录数"
    agg = "sum" if primary else "count"
    agg_label = "合计" if primary else "记录数"
    metrics = overview_metrics(data, roles)
    previous_frame = _previous_filtered_frame(ctx)
    previous_metrics = (
        {item["key"]: item for item in overview_metrics(previous_frame, roles)}
        if previous_frame is not None
        else None
    )
    cards = "".join(_kpi_card(metric, idx, previous_metrics) for idx, metric in enumerate(metrics))
    show(f'<div class="kpi-grid">{cards}</div>')

    date_col = roles.get("date")
    grain: str | None = None
    trend = pd.DataFrame(columns=["group", "value"])
    if date_col and date_col in data.columns and pd.to_datetime(data[date_col], errors="coerce").notna().any():
        grain = resolve_time_grain(data[date_col], "auto")
        trend = aggregate_by_dimension(data, date_col, metric_col, agg=agg, top_n=None, time_grain=grain)

    insights = _overview_insights(ctx, metrics, trend, grain)
    left, right = st.columns([1.62, 1], gap="medium")
    with left:
        with st.container(border=True):
            caption = f"按{_grain_name(grain)}汇总 · {agg_label} · {metric_name}" if grain else f"{agg_label} · {metric_name}"
            show(card_header(f"{metric_name}趋势" if grain else "记录分布", caption, "MOMENTUM"))
            if grain and not trend.empty:
                tickformat = "%Y-%m" if grain in {"month", "quarter"} else "%m-%d"
                fig = line_figure(
                    trend,
                    value_label=metric_name,
                    date_label="",
                    date_tickformat=tickformat,
                    height=336,
                )
                _chart(fig, "overview_trend")
            else:
                show(_empty_html("暂无时间趋势", "当前数据未识别到日期字段，或日期没有可汇总的数值。", "chart"))
    with right:
        with st.container(border=True):
            show(card_header("关键发现", "自动提炼当前范围的关键信号", "WHAT STANDS OUT"))
            show(_insights_html(insights))

    category = roles.get("category")
    exclude = {category} if category else set()
    dimensions = _business_dimensions(data, schema, roles, exclude=exclude)[:2]
    if category and category in data.columns and category in schema.low_cardinality:
        dimensions = [category] + [d for d in dimensions if d != category]
    dimensions = dimensions[:2]

    if dimensions:
        columns = st.columns(len(dimensions), gap="medium")
        for idx, (column, dimension) in enumerate(zip(columns, dimensions)):
            grouped = aggregate_by_dimension(data, dimension, metric_col, agg=agg, top_n=8, time_grain=None)
            with column:
                with st.container(border=True):
                    title = f"{dimension} · {metric_name}{'贡献' if primary else '分布'}"
                    show(card_header(title, f"按{metric_name}{agg_label}降序 · 最多展示 8 项", "CATEGORY MIX"))
                    if grouped.empty:
                        show(_empty_html("暂无分组数据", "该字段在当前范围内没有可汇总的非空值。", "layers"))
                    else:
                        fig = bar_figure(
                            grouped,
                            value_label=metric_name,
                            category_label="",
                            horizontal=True,
                            height=336,
                        )
                        _chart(fig, f"overview_dimension_{idx}")
    else:
        show(
            '<div class="callout warn"><strong>缺少可分组维度</strong> 当前数据未识别到品类、地区等低基数文本字段；'
            "仍可查看上方指标与趋势，或到「探索分析」查看数值分布。</div>"
        )


# ---------------------------------------------------------------------------
# Page 2 — Explore
# ---------------------------------------------------------------------------


def _explore_reading(
    data: pd.DataFrame,
    dimension: str,
    metric_col: str | None,
    agg: str,
    aggregated: pd.DataFrame,
    grain: str | None,
    metric_name: str,
    agg_label: str,
) -> str:
    if aggregated.empty:
        return '<div class="callout warn"><strong>暂时无法解读</strong> 所选维度在当前范围内没有可汇总的数据。</div>'
    if grain:
        peak = aggregated.loc[aggregated["value"].idxmax()]
        latest = aggregated.iloc[-1]
        peak_label = _bucket_label(peak["group"], grain)
        latest_label = _bucket_label(latest["group"], grain)
        text = (
            f"「{esc(dimension)}」按{_grain_name(grain)}聚合后，峰值出现在 <strong>{esc(peak_label)}</strong>"
            f"（{esc(metric_name)} {format_compact(float(peak['value']))}）；最新一期为 "
            f"<strong>{esc(latest_label)}</strong>（{format_compact(float(latest['value']))}）。"
        )
        return f'<div class="callout"><strong>一眼看懂</strong> {text}<small>口径：{esc(agg_label)} · 当前筛选范围全部数据。</small></div>'

    top = aggregated.iloc[0]
    if agg in {"sum", "count"}:
        all_groups = aggregate_by_dimension(data, dimension, metric_col, agg=agg, top_n=None)
        total = float(all_groups["value"].sum()) if not all_groups.empty else 0.0
        share_text = f"，占当前维度总量的 <strong>{float(top['value']) / total * 100:.1f}%</strong>" if total > 0 else ""
    else:
        share_text = ""
    second_text = ""
    if len(aggregated) > 1:
        second = aggregated.iloc[1]
        second_text = f"；{esc(second['group'])} 以 {format_compact(float(second['value']))} 排在第二"
    if metric_col is None:
        text = (
            f"在「{esc(dimension)}」中，<strong>{esc(top['group'])}</strong> 的记录数最多，"
            f"为 <strong>{format_compact(float(top['value']))}</strong> 条{share_text}{second_text}。"
        )
    else:
        text = (
            f"在「{esc(dimension)}」中，<strong>{esc(top['group'])}</strong> 的{esc(metric_name)}{esc(agg_label)}最高，"
            f"为 <strong>{format_compact(float(top['value']))}</strong>{share_text}{second_text}。"
        )
    return f'<div class="callout"><strong>一眼看懂</strong> {text}<small>口径：{esc(agg_label)} · 非空值参与计算；当前视图展示 {len(aggregated)} 组。</small></div>'


def _explore_table(grouped: pd.DataFrame, grain: str | None, count_mode: bool) -> pd.DataFrame:
    if grouped.empty:
        return grouped
    display = pd.DataFrame()
    if grain:
        display["分组"] = [_bucket_label(value, grain) for value in grouped["group"]]
    else:
        display["分组"] = [str(value) for value in grouped["group"]]
    if count_mode:
        display["值"] = grouped["value"].round().astype("int64").to_numpy()
    else:
        display["值"] = grouped["value"].astype(float).round(2).to_numpy()
    return display


def _page_explore(ctx: dict[str, Any]) -> None:
    _render_page_head(ctx, "explore")
    data = ctx["filtered"]
    if data.empty:
        _no_filtered_data()
        return
    schema = ctx["schema"]
    roles = ctx["roles"]
    numeric = list(schema.numeric)
    dimensions = [column for column in schema.dimensions if column not in schema.identifiers and column in data.columns]

    if not dimensions:
        with st.container(border=True):
            show(card_header("数值分布", "当前数据没有可用于分组的文本或日期维度，先查看数值指标的整体分布。", "DISTRIBUTION"))
            if numeric:
                column = roles.get("primary") or numeric[0]
                values = pd.to_numeric(data[column], errors="coerce").dropna()
                if values.empty:
                    show(_empty_html("暂无可绘制数值", f"「{column}」在当前范围内没有有效数值。", "chart"))
                else:
                    show('<div class="callout"><strong>分析提示</strong> 上传包含地区、品类或日期等维度的数据后，可在这里按维度拆解指标。</div>')
                    _chart(histogram_figure(values, value_label=column, height=360), "explore_histogram_no_dims")
            else:
                show(_empty_html("暂无可分析维度", "这份数据既没有分组维度，也没有数值字段，暂时只能查看明细。", "layers"))
        return

    with st.container(border=True):
        show(card_header("分析设置", "选择指标、聚合方式与拆分维度，结果会立即更新。", "EXPLORE BUILDER"))
        metric_options = [RECORD] + numeric
        preferred_metric = roles.get("primary") if roles.get("primary") in numeric else RECORD
        preferred_dim = roles.get("category") if roles.get("category") in dimensions else dimensions[0]
        c1, c2, c3, c4 = st.columns([1.3, 1.05, 1.4, 1.05], gap="small")
        with c1:
            metric = _selectbox(
                "指标",
                metric_options,
                preferred_metric,
                "exp_metric",
                format_func=lambda value: "记录数" if value == RECORD else value,
            )
        with c2:
            if metric == RECORD:
                agg = "count"
                st.selectbox(
                    "聚合方式",
                    ["count"],
                    key="exp_agg_record_count",
                    format_func=lambda value: "记录条数",
                    disabled=True,
                )
            else:
                agg_options = ["sum", "mean", "median", "max", "count"]
                agg = _selectbox(
                    "聚合方式",
                    agg_options,
                    "sum",
                    "exp_agg",
                    format_func=lambda value: AGG_LABELS.get(value, value),
                )
        with c3:
            dimension = _selectbox("分析维度", dimensions, preferred_dim, "exp_dimension")
        is_time_dim = dimension in schema.datetime
        with c4:
            if is_time_dim:
                grain_requested = _selectbox(
                    "时间粒度",
                    ["auto", "day", "week", "month", "quarter"],
                    "auto",
                    "exp_grain",
                    format_func=lambda value: TIME_GRAIN_LABELS.get(value, value),
                )
                grain = resolve_time_grain(data[dimension], grain_requested)
                top_n = None
            else:
                grain = None
                top_n = _selectbox(
                    "展示数量",
                    [5, 8, 10, 15, 20],
                    10,
                    "exp_top_n",
                    format_func=lambda value: f"前 {value} 项",
                )

    metric_col = None if metric == RECORD else metric
    metric_name = "记录数" if metric == RECORD else metric
    agg_label = "记录条数" if metric == RECORD else AGG_LABELS.get(agg, agg)
    count_mode = metric == RECORD or agg == "count"
    aggregated = aggregate_by_dimension(
        data,
        dimension,
        metric_col,
        agg=agg,
        top_n=top_n,
        time_grain=grain if is_time_dim else None,
    )

    with st.container(border=True):
        if is_time_dim and grain:
            title = f"{metric_name}趋势 · 按{_grain_name(grain)}"
            caption = f"{agg_label} · 共 {len(data):,} 行 · 按时间升序展示全部时间分组"
            eyebrow = "TIME SERIES"
        else:
            title = f"{dimension} · {metric_name}排行"
            caption = f"{agg_label} · 按数值降序 · 展示前 {top_n} 项"
            eyebrow = "DIMENSION RANKING"
        show(card_header(title, caption, eyebrow))
        if aggregated.empty:
            show(_empty_html("没有可汇总的数据", "该维度在当前范围内没有可用的非空值，请更换指标或维度。", "chart"))
        elif is_time_dim and grain:
            tickformat = "%Y-%m" if grain in {"month", "quarter"} else "%m-%d"
            fig = line_figure(
                aggregated,
                value_label=metric_name,
                date_label="",
                date_tickformat=tickformat,
                height=350,
            )
            _chart(fig, "explore_main_trend")
        else:
            fig = bar_figure(
                aggregated,
                value_label=metric_name,
                category_label="",
                horizontal=True,
                height=min(530, max(320, 92 + 42 * len(aggregated))),
            )
            _chart(fig, "explore_main_ranking")
    if not aggregated.empty:
        show(_explore_reading(data, dimension, metric_col, agg, aggregated, grain if is_time_dim else None, metric_name, agg_label))

    distribution_col = metric_col if metric_col else (roles.get("primary") or (numeric[0] if numeric else None))
    table = _explore_table(aggregated, grain if is_time_dim else None, count_mode)
    if distribution_col is not None:
        left, right = st.columns([1.08, 1], gap="medium")
        left_box, right_box = left, right
    else:
        left_box, right_box = None, st.container()

    if left_box is not None:
        with left_box:
            with st.container(border=True):
                values = pd.to_numeric(data[distribution_col], errors="coerce").dropna()
                show(card_header(f"{distribution_col}分布", "每条记录一个数值 · 橙色虚线为均值", "DISTRIBUTION"))
                if values.empty:
                    show(_empty_html("暂无可绘制数值", f"「{distribution_col}」在当前范围内没有有效数值。", "chart"))
                else:
                    _chart(
                        histogram_figure(values, value_label=distribution_col, height=336),
                        "explore_histogram",
                    )
    with right_box:
        with st.container(border=True):
            show(card_header("聚合明细", "与左侧/上方结果对应的精确数值", "LOOKUP TABLE"))
            if table.empty:
                show(_empty_html("暂无聚合结果", "调整指标、聚合方式或维度后再试。", "grid"))
            else:
                st.dataframe(
                    table,
                    width="stretch",
                    height=min(380, 42 + 35 * len(table)),
                    hide_index=True,
                    key="explore_result_table",
                    column_config={
                        "分组": st.column_config.TextColumn("分组", width="medium"),
                        "值": st.column_config.NumberColumn(
                            f"{metric_name}（{agg_label}）",
                            format="%d" if count_mode else "%.2f",
                        ),
                    },
                )
                st.caption(f"共 {len(table):,} 个分组 · 点击列头可排序，滚动查看全部结果。")


# ---------------------------------------------------------------------------
# Page 3 — Correlations
# ---------------------------------------------------------------------------


def _ordered_numeric(roles: dict[str, Any], numeric: list[str]) -> list[str]:
    ordered: list[str] = []
    for key in ("primary", "secondary", "revenue", "profit", "quantity", "price", "cost"):
        column = roles.get(key)
        if column in numeric and column not in ordered:
            ordered.append(column)
    for column in numeric:
        if column not in ordered:
            ordered.append(column)
    return ordered


def _relation_list_html(pairs: list[dict[str, Any]]) -> str:
    if not pairs:
        return '<div class="relation-empty">当前所选字段之间暂无可计算的相关系数。请增加数值字段或检查取值是否恒定。</div>'
    parts = ['<div class="relation-list">']
    for pair in pairs:
        tone = esc(pair.get("tone", "neutral"))
        r_value = float(pair["r"])
        width = min(100.0, abs(r_value) * 100)
        r2 = r_value * r_value * 100
        parts.append(
            '<div class="relation-item"><div class="relation-head">'
            f'<span class="relation-pair">{esc(pair["left"])} <span style="color:#94A3B8">×</span> {esc(pair["right"])}</span>'
            f'<span class="relation-badge {tone}">{esc(pair["label"])}</span></div>'
            f'<div class="relation-track"><span class="relation-fill {tone}" style="width:{width:.1f}%"></span></div>'
            f'<div class="relation-meta"><span>r = <strong>{r_value:+.2f}</strong></span><span>R² ≈ {r2:.0f}%</span></div></div>'
        )
    parts.append("</div>")
    return "".join(parts)


def _page_correlations(ctx: dict[str, Any]) -> None:
    _render_page_head(ctx, "correlations")
    data = ctx["filtered"]
    if data.empty:
        _no_filtered_data()
        return
    schema = ctx["schema"]
    roles = ctx["roles"]
    numeric = _ordered_numeric(roles, [column for column in schema.numeric if column in data.columns])

    if len(numeric) < 2:
        with st.container(border=True):
            show(
                _empty_html(
                    "至少需要两个数值字段",
                    "相关性分析需要可计算的数值列。请上传包含数值指标的数据，或恢复内置示例体验完整功能。",
                    "chart",
                )
            )
        return

    with st.container(border=True):
        show(card_header("选择变量", "默认优先纳入核心指标；最多同时比较 8 个数值字段。", "CORRELATION BUILDER"))
        selected = _safe_multiselect(
            "参与分析的数值字段",
            numeric,
            numeric[:8],
            "corr_columns",
            max_selections=8,
            placeholder="选择至少 2 个数值字段",
        )

    if len(selected) < 2:
        show(
            '<div class="callout warn"><strong>请选择至少两个字段</strong> 相关矩阵需要成对计算 Pearson 相关系数；'
            "当前已选不足两个，请在上方补充。</div>"
        )
        return

    matrix = correlation_matrix(data, selected)
    pairs = top_correlations(matrix, limit=5)
    left, right = st.columns([1.15, 1], gap="medium")
    with left:
        with st.container(border=True):
            show(card_header("相关矩阵", f"Pearson r · {len(selected)} 个字段 · 颜色越深，线性关系越强", "HEATMAP"))
            if matrix.empty:
                show(_empty_html("暂无可计算的相关系数", "所选字段有效数值不足，或至少一个字段的取值为常量。", "chart"))
            else:
                _chart(heatmap_figure(matrix, height=max(370, 260 + 26 * len(selected))), "correlation_heatmap")
    with right:
        with st.container(border=True):
            show(card_header("最值得关注的关联", "按 |r| 从大到小 · 展示前 5 对", "TOP RELATIONSHIPS"))
            show(_relation_list_html(pairs))
            show(
                '<div class="insight-footnote">r 的范围为 −1 到 1；越接近 ±1 线性关系越强。'
                "R² 表示一对变量的线性相关程度，不等同于因果解释力。</div>"
            )

    default_x = roles.get("quantity") if roles.get("quantity") in selected else selected[0]
    default_y = roles.get("primary") if roles.get("primary") in selected else next(
        (column for column in selected if column != default_x), selected[1]
    )
    if default_y == default_x:
        default_y = next((column for column in selected if column != default_x), selected[1])
    color_candidates = [column for column in schema.low_cardinality if column in data.columns]
    color_options = [COLOR_NONE] + color_candidates
    default_color = roles.get("category") if roles.get("category") in color_options else COLOR_NONE

    with st.container(border=True):
        show(card_header("散点探索", "选择一个数值对与可选的分组维度，观察点云形态、离群点与组间差异。", "BIVARIATE VIEW"))
        c1, c2, c3 = st.columns(3, gap="small")
        with c1:
            x_col = _selectbox("横轴（X）", selected, default_x, "corr_x")
        with c2:
            y_col = _selectbox("纵轴（Y）", selected, default_y, "corr_y")
        with c3:
            color_choice = _selectbox(
                "着色维度",
                color_options,
                default_color,
                "corr_color",
                format_func=lambda value: "不分组" if value == COLOR_NONE else value,
            )
        color_col = None if color_choice == COLOR_NONE else color_choice

        if x_col == y_col:
            show('<div class="callout warn"><strong>请选择两个不同的变量</strong> 将横轴与纵轴设为同一字段时，只能得到一条 r = 1 的直线，无法观察变量间关系。</div>')
        else:
            r_value = pearson_r(data, x_col, y_col)
            valid_pairs = int(data[[x_col, y_col]].dropna().shape[0])
            scatter_data, sampled = scatter_sample(data, x=x_col, y=y_col, color=color_col, max_points=5000)
            if r_value is None:
                show(
                    '<div class="callout warn"><strong>无法计算相关系数</strong> 所选变量的有效数值对不足，'
                    "或其中一个字段在当前范围内为常量。</div>"
                )
            else:
                description = describe_correlation(r_value)
                show(
                    f'<div class="callout"><strong>Pearson r = {r_value:+.3f}</strong> · {esc(description["label"])}'
                    f"<small>基于 {valid_pairs:,} 个有效数据对 · 横轴 X = {esc(x_col)}，纵轴 Y = {esc(y_col)}"
                    + (" · 散点图随机抽取最多 5,000 个点；相关系数基于全部有效数据计算" if sampled else "")
                    + "</small></div>"
                )
            if scatter_data.empty:
                show(_empty_html("暂无可绘制的散点", "所选数值字段在当前范围内没有成对的有效数值。", "chart"))
            else:
                fig = scatter_figure(
                    scatter_data,
                    x=x_col,
                    y=y_col,
                    color=color_col,
                    x_label=x_col,
                    y_label=y_col,
                    height=400,
                    show_trend=True,
                )
                _chart(fig, "correlation_scatter")
                notes = ["灰色虚线为线性趋势参考，不代表因果。"]
                if color_col:
                    notes.insert(0, f"按「{color_col}」着色：重点展示最多 7 个分组，其余合并为「其他分组」。")
                show(f'<div class="insight-footnote">{" ".join(esc(note) for note in notes)}</div>')

    show(
        '<div class="callout warn"><strong>相关不等于因果</strong> Pearson r 只衡量线性关系，并且对极端值敏感。'
        "即使两个指标高度相关，也可能是共同受第三个因素影响，或只是巧合；请结合业务知识进一步验证。</div>"
    )


# ---------------------------------------------------------------------------
# Page 4 — Data quality
# ---------------------------------------------------------------------------


def _cleaning_callout(ctx: dict[str, Any]) -> str:
    log = ctx["log"]
    changed = bool(log.get("removed_duplicates") or log.get("filled_numeric") or log.get("filled_text"))
    if changed:
        return (
            '<div class="callout success"><strong>本次清洗已生效</strong> '
            f"移除重复行 <b>{int(log.get('removed_duplicates', 0)):,}</b> 行，填补数值缺失 "
            f"<b>{int(log.get('filled_numeric', 0)):,}</b> 个、文本缺失 <b>{int(log.get('filled_text', 0)):,}</b> 个。"
            "<small>清洗仅作用于当前会话，不会改写原始文件。日期缺失不会自动填补。"
            f"原始 {int(log.get('before_rows', len(ctx['raw']))):,} 行 → 清洗后 {int(log.get('after_rows', len(ctx['cleaned']))):,} 行。</small></div>"
        )
    enabled: list[str] = []
    if log.get("remove_duplicates"):
        enabled.append("移除重复行")
    if log.get("fill_numeric"):
        enabled.append("数值缺失 → 中位数")
    if log.get("fill_text"):
        enabled.append("文本缺失 → 未知")
    if enabled:
        return (
            '<div class="callout"><strong>清洗规则已启用</strong> '
            f"当前启用：{esc('、'.join(enabled))}；在当前数据中未发现需要处理的重复行或缺失值。"
            "<small>日期缺失不会自动填补。清洗规则可在左侧「清洗规则」中调整。</small></div>"
        )
    return (
        '<div class="callout warn"><strong>未启用自动清洗</strong> '
        "当前展示的是只做列名规范化与类型推断后的数据，缺失值和重复行均保留。</div>"
    )


def _profile_table_html(profile: list[dict[str, Any]]) -> str:
    head = (
        "<thead><tr><th>字段</th><th>类型</th><th>唯一值</th><th>缺失值</th>"
        "<th>缺失率</th><th>最小值</th><th>均值</th><th>最大值</th></tr></thead>"
    )
    rows: list[str] = []
    for row in profile:
        missing = int(row["缺失值"] or 0)
        miss_class = ' class="has-missing"' if missing else ""
        numeric_bits: list[str] = []
        for key in ("最小值", "均值", "最大值"):
            value = row.get(key)
            numeric_bits.append("<td>—</td>" if not _clean_number(value) else f"<td>{esc(format_compact(float(value)))}</td>")
        rows.append(
            f'<tr><td class="col-name">{esc(row["字段"])}</td><td>{esc(row["类型"])}</td>'
            f'<td>{int(row["唯一值"] or 0):,}</td><td{miss_class}>{missing:,}</td>'
            f'<td{miss_class}>{float(row["缺失率"] or 0) * 100:.1f}%</td>'
            + "".join(numeric_bits)
            + "</tr>"
        )
    return f'<div class="data-table-wrap"><table class="data-table">{head}<tbody>{"".join(rows)}</tbody></table></div>'


def _detail_stats_html(stats: list[list[str]]) -> str:
    cells = "".join(
        f'<div class="detail-stat"><div class="detail-stat-label">{esc(label)}</div>'
        f'<div class="detail-stat-value" title="{esc(value)}">{esc(value)}</div></div>'
        for label, value in stats
    )
    return f'<div class="detail-stats">{cells}</div>'


def _page_quality(ctx: dict[str, Any]) -> None:
    _render_page_head(ctx, "quality")
    data = ctx["filtered"]
    if data.empty:
        _no_filtered_data()
        return
    schema = ctx["schema"]
    summary = cleaning_summary(data)
    total_cells = int(summary["rows"] * len(data.columns))
    complete = 100.0 * (1 - summary["total_missing"] / total_cells) if total_cells else 100.0

    with st.container(border=True):
        show(card_header("质量概览", "以下指标基于当前筛选范围；清洗情况反映本次会话对完整数据所做的处理。", "QUALITY SCORECARD"))
        show(_chips_html([
            ("当前记录", f"{int(summary['rows']):,} 行"),
            ("字段数量", f"{len(data.columns)} 个"),
            ("重复行", f"{int(summary['duplicates']):,} 行"),
            ("缺失单元格", f"{int(summary['total_missing']):,} 个"),
            ("数据完整率", f"{complete:.1f}%"),
        ]))
    show(_cleaning_callout(ctx))

    missing = data.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)
    type_rows = [
        ("数值型", len(schema.numeric)),
        ("文本型", len(schema.text)),
        ("日期型", len(schema.datetime)),
        ("布尔型", len(schema.boolean)),
    ]
    left, right = st.columns([1.3, 1], gap="medium")
    with left:
        with st.container(border=True):
            show(card_header("缺失值分布", "只列出当前范围存在缺失的字段，数值为缺失单元格数量。", "MISSING VALUES"))
            if missing.empty:
                show(_empty_html("没有发现缺失值", "当前筛选范围内的每个字段都是完整的。", "check"))
            else:
                missing_df = pd.DataFrame({"group": missing.index.astype(str), "value": missing.to_numpy(dtype=float)}).head(15)
                show(f'<div class="callout"><strong>{len(missing)} 个字段存在缺失</strong> 下方按缺失数量降序展示最多 15 个字段。</div>')
                _chart(
                    bar_figure(
                        missing_df,
                        value_label="缺失单元格数",
                        category_label="",
                        horizontal=True,
                        height=max(270, 86 + 38 * len(missing_df)),
                    ),
                    "quality_missing_chart",
                )
    with right:
        with st.container(border=True):
            show(card_header("字段类型构成", f"自动识别 · 共 {len(data.columns)} 个字段", "TYPE MIX"))
            total_fields = max(1, len(data.columns))
            show(_freq_html(
                [(label, count, f"{count} 个") for label, count in type_rows],
                total_fields,
            ))
            show('<div class="insight-footnote">字段类型决定可用的分析方式。「数值」用于指标与相关分析，「文本 / 日期 / 布尔」用于分组、筛选与时间趋势。</div>')
            if schema.identifiers:
                identifiers = "、".join(str(column) for column in schema.identifiers[:4])
                if len(schema.identifiers) > 4:
                    identifiers += " 等"
                show(f'<div class="insight-footnote">识别为标识字段（不计入数值分析）：{esc(identifiers)}。</div>')

    profile = column_profile(data)
    with st.container(border=True):
        show(card_header("字段档案", f"共 {len(profile)} 个字段 · 描述统计随当前筛选范围更新", "COLUMN DICTIONARY"))
        show(_profile_table_html(profile))

    all_columns = list(data.columns)
    if all_columns:
        default_column = roles_primary(ctx, all_columns)
        with st.container(border=True):
            show(card_header("字段详情", "深入查看单个字段的分布、集中趋势与代表性取值。", "COLUMN INSPECTOR"))
            selected_column = _selectbox("选择要检查的字段", all_columns, default_column, "qual_column")
            detail = column_detail(data, selected_column)
            show(
                f'<div class="card-head"><div><div class="card-eyebrow">FIELD FOCUS</div>'
                f'<h3 class="card-title">{esc(selected_column)}</h3>'
                f'<p class="card-caption">类型：{esc(detail["kind"])} · 基于当前范围 {int(detail["total"]):,} 行</p></div></div>'
            )
            show(_chips_html([
                ("非空值", f'{int(detail["non_null"]):,}'),
                ("缺失值", f'{int(detail["missing"]):,}'),
                ("缺失率", f'{float(detail["missing_rate"]) * 100:.1f}%'),
                ("唯一值", f'{int(detail["unique"]):,}'),
            ]))
            kind = detail["kind"]
            if kind == "数值":
                if detail.get("stats"):
                    show(_detail_stats_html(detail["stats"]))
                else:
                    show(_empty_html("暂无可计算的统计量", "当前范围内该字段没有有效数值。", "chart"))
                show(f'<div class="insight-footnote">以上统计量基于 {int(detail["non_null"]):,} 个非空数值计算，可能受极端值影响。</div>')
            elif kind == "日期":
                date_range = detail.get("range")
                if date_range:
                    show(f'<div class="detail-range"><b>时间跨度</b>　{esc(date_range)}</div>')
                else:
                    show(_empty_html("暂无有效日期", "当前范围内该字段没有可解析的日期。", "info"))
            else:
                top_values = detail.get("top_values") or []
                if top_values:
                    show('<div class="section-label">高频取值 · 最多展示前 8 项</div>')
                    show(_freq_html(
                        [
                            (str(item["value"]), int(item["count"]), f'{int(item["count"]):,} · {float(item["share"]) * 100:.1f}%')
                            for item in top_values
                        ],
                        max(1, int(detail["non_null"])),
                        "detail-freq",
                    ))
                    show('<div class="insight-footnote">占比以该字段当前范围内的非空值为分母；较小分组和缺失值未在图中单列。</div>')
                else:
                    show(_empty_html("暂无取值可展示", "当前范围内该字段没有非空值。", "info"))


def roles_primary(ctx: dict[str, Any], all_columns: list[str]) -> str:
    primary = ctx["roles"].get("primary")
    if primary in all_columns:
        return primary
    return all_columns[0]


# ---------------------------------------------------------------------------
# Page 5 — Detail data
# ---------------------------------------------------------------------------


def _filter_keyword(frame: pd.DataFrame, query: str) -> pd.DataFrame:
    needle = query.strip().casefold()
    if not needle:
        return frame
    mask = pd.Series(False, index=frame.index)
    for column in frame.columns:
        try:
            values = frame[column].astype("string").fillna("").str.casefold()
            mask = mask | values.str.contains(needle, regex=False).fillna(False)
        except Exception:
            continue
    return frame.loc[mask]


def _page_data(ctx: dict[str, Any]) -> None:
    _render_page_head(ctx, "data")
    data = ctx["filtered"]
    if data.empty:
        _no_filtered_data()
        return

    with st.container(border=True):
        show(card_header("检索与导出", "在当前筛选结果中查找关键词；下载会导出搜索后的全部行。", "RECORD EXPLORER"))
        c1, c2, c3 = st.columns([1.95, 0.8, 1.2], gap="small", vertical_alignment="bottom")
        with c1:
            query = st.text_input(
                "在当前结果中搜索",
                placeholder="输入关键词，例如：华东、数码配件、SO-2026",
                key="detail_search",
            )
        with c2:
            st.button(
                "清空搜索",
                key="detail_clear_search",
                on_click=_clear_detail_search,
                icon=":material/close:",
                width="stretch",
                disabled=not bool(query.strip()),
            )
        with c3:
            download_name = "insightlab_filtered.csv"
            filename = ctx["meta"].get("filename")
            if not ctx["is_sample"] and filename:
                stem = Path(str(filename)).stem.strip() or "insightlab"
                download_name = f"{stem}_filtered.csv"
            result = _filter_keyword(data, query)
            st.download_button(
                "下载当前结果（CSV）",
                data=result.to_csv(index=False).encode("utf-8-sig"),
                file_name=download_name,
                mime="text/csv",
                key="detail_download",
                icon=":material/download:",
                width="stretch",
            )

    if result.empty:
        with st.container(border=True):
            show(
                _empty_html(
                    "没有找到匹配的记录",
                    f"没有记录包含「{query.strip()}」。尝试更短的关键词，或点击「清空搜索」查看全部当前结果。",
                    "search",
                )
            )
        return

    query_clean = query.strip()
    if query_clean:
        preview = query_clean if len(query_clean) <= 22 else query_clean[:22] + "…"
        pill = f"关键词：{preview}"
        pill_class = ""
    else:
        pill = "未使用关键词"
        pill_class = " plain"
    show(
        '<div class="scope-strip"><span class="scope-dot"></span><span>当前展示</span>'
        f'<span class="scope-sep">/</span><span><strong>{len(result):,}</strong> / {len(data):,} 行</span>'
        f'<span class="scope-sep">/</span><span><strong>{len(result.columns)}</strong> 个字段</span>'
        f'<span class="scope-pill{pill_class}">{esc(pill)}</span></div>'
    )

    with st.container(border=True):
        show(card_header("数据明细", "点击列头可排序；横向滚动可查看全部字段。", "DATA TABLE"))
        detail_config: dict[str, Any] = {}
        for column in result.columns:
            if column in ctx["schema"].datetime:
                detail_config[column] = st.column_config.DateColumn(column, format="YYYY-MM-DD")
            elif column in ctx["schema"].numeric:
                if pd.api.types.is_integer_dtype(result[column].dtype):
                    detail_config[column] = st.column_config.NumberColumn(column, format="%d")
                else:
                    detail_config[column] = st.column_config.NumberColumn(column, format="%.2f")
        st.dataframe(
            result.reset_index(drop=True),
            width="stretch",
            height=560,
            hide_index=True,
            key="detail_table",
            column_config=detail_config,
        )
        st.caption("表格仅展示当前搜索后的结果；下载按钮导出相同范围的全部行（UTF-8 with BOM，便于 Excel 打开）。")


# ---------------------------------------------------------------------------
# Entrypoint
# ---------------------------------------------------------------------------


def main() -> None:
    st.set_page_config(
        page_title="InsightLab · 数据分析工作台",
        page_icon="📊",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    st.markdown(APP_CSS + EXTRA_CSS, unsafe_allow_html=True)
    ctx = render_sidebar()
    page_name = st.session_state.get("nav", PAGES[0])
    if page_name not in PAGES:
        page_name = PAGES[0]
    page_key = PAGE_KEYS[page_name]
    {
        "overview": _page_overview,
        "explore": _page_explore,
        "correlations": _page_correlations,
        "quality": _page_quality,
        "data": _page_data,
    }[page_key](ctx)
    _render_footer()


if __name__ == "__main__":
    main()
