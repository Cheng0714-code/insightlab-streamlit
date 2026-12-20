"""Visual identity, formatting helpers and the app's small CSS design system."""

from __future__ import annotations

from typing import Any

FONT_STACK = '"Inter", "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif'
COLORS = ["#2563EB", "#0D9488", "#F59E0B", "#7C3AED", "#E11D48", "#0891B2", "#EA580C", "#65A30D"]
INK = "#0F172A"
MUTED = "#64748B"
GRID = "#E8EEF6"


def format_compact(value: Any, suffix: str = "") -> str:
    """Human-friendly Chinese compact numbers for chart labels and ticks."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    if number != number or abs(number) == float("inf"):
        return "—"
    absolute = abs(number)
    if absolute == 0:
        return f"0{suffix}"
    if absolute >= 100_000_000:
        text = f"{number / 100_000_000:,.2f}".rstrip("0").rstrip(".") + "亿"
    elif absolute >= 10_000:
        text = f"{number / 10_000:,.1f}".rstrip("0").rstrip(".") + "万"
    elif absolute >= 1_000:
        text = f"{number:,.0f}"
    elif absolute >= 10:
        text = f"{number:,.1f}".rstrip("0").rstrip(".")
    elif absolute >= 1:
        text = f"{number:,.2f}".rstrip("0").rstrip(".")
    else:
        text = f"{number:.3g}"
    return f"{text}{suffix}"


def format_full(value: Any, *args: Any, **kwargs: Any) -> str:
    """Full-precision formatting for tooltips and labels."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "—"
    if number != number:
        return "—"
    if abs(number) >= 1_000_000_000:
        return f"{number:,.0f}"
    if abs(number - round(number)) < 1e-9:
        return f"{int(round(number)):,}"
    return f"{number:,.2f}"


def format_delta(value: float) -> str:
    return f"{value:+.1f}%"


def format_date(value: Any) -> str:
    """Compact Chinese date label, e.g. 2026.03.12."""
    try:
        return value.strftime("%Y.%m.%d")
    except AttributeError:
        try:
            import pandas as pd

            stamp = pd.Timestamp(value)
            return stamp.strftime("%Y.%m.%d") if stamp.time().isoformat() == "00:00:00" else stamp.strftime("%Y.%m.%d %H:%M")
        except Exception:
            return str(value)


def card_header(title: str, caption: str = "", eyebrow: str = "") -> str:
    """HTML for the heading row inside a bordered card. Callers escape text."""
    extra = f'<div class="card-eyebrow">{eyebrow}</div>' if eyebrow else ""
    caption_html = f'<p class="card-caption">{caption}</p>' if caption else ""
    return f'<div class="card-head"><div>{extra}<h3 class="card-title">{title}</h3>{caption_html}</div></div>'


APP_CSS = """
<style>
:root {
  --ink: #0F172A;
  --muted: #64748B;
  --line: #E4ECF5;
  --blue: #2563EB;
  --soft-blue: #EFF6FF;
  --teal: #0D9488;
  --radius: 20px;
}

html, body { font-family: "Inter", "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif; }
.stApp, .stApp button, .stApp input, .stApp textarea, .stApp [data-baseweb="select"] {
  font-family: "Inter", "Noto Sans SC", "PingFang SC", "Microsoft YaHei", sans-serif;
}
.stApp {
  color: #0F172A;
  background:
    radial-gradient(1100px 520px at 74% -12%, rgba(37, 99, 235, .10), transparent 64%),
    radial-gradient(850px 420px at 105% 12%, rgba(13, 148, 136, .075), transparent 60%),
    #F4F7FB;
}
[data-testid="stHeader"] { background: transparent; height: 2.1rem; }
[data-testid="stToolbar"], [data-testid="stDecoration"], footer { display: none !important; }
[data-testid="stMain"] .block-container {
  max-width: 1500px;
  padding: 2rem 2.5rem 2.1rem 2.7rem;
}
[data-testid="stMain"] [data-testid="stVerticalBlock"] { gap: .9rem; }

/* ---------- Sidebar shell ---------- */
[data-testid="stSidebar"] {
  background: #FFFFFF;
  border-right: 1px solid #E4ECF5;
  box-shadow: 8px 0 34px rgba(30, 64, 120, .035);
}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] { padding: 0.3rem 1.12rem 1.25rem; }
[data-testid="stSidebarHeader"] { height: 2.3rem; padding: .42rem .65rem 0; }
[data-testid="stSidebarCollapseButton"] button { color: #94A3B8; border-radius: 8px; }
[data-testid="stSidebarCollapseButton"] button:hover { background: #F1F5F9; color: #2563EB; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap: .64rem; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
  font-size: .74rem; font-weight: 600; color: #64748B; letter-spacing: .01em;
}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] { margin-bottom: -0.1rem; }
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p { font-size: .71rem; line-height: 1.55; color: #94A3B8; }
[data-testid="stSidebar"] .stButton > button { min-height: 2.25rem; font-size: .77rem; padding: .28rem .75rem; }
[data-testid="stSidebar"] .stButton { margin-top: .05rem; }

/* ---------- Sidebar brand ---------- */
.brand { display: flex; align-items: center; gap: 11px; margin: 3px 0 10px; }
.brand-mark {
  width: 41px; height: 41px; border-radius: 13px; flex: 0 0 41px;
  background: linear-gradient(140deg, #2563EB 0%, #1D4ED8 48%, #0D9488 120%);
  box-shadow: 0 8px 18px rgba(37, 99, 235, .27);
  display: flex; align-items: flex-end; justify-content: center; gap: 3px; padding-bottom: 11px;
}
.brand-mark i { display: block; width: 4px; border-radius: 3px; background: #fff; opacity: .96; }
.brand-mark i:nth-child(1) { height: 8px; opacity: .72; }
.brand-mark i:nth-child(2) { height: 14px; opacity: .88; }
.brand-mark i:nth-child(3) { height: 20px; opacity: .58; background: #A7F3D0; }
.brand-name { font-size: 1.25rem; font-weight: 800; letter-spacing: -.035em; color: #0F172A; line-height: 1.15; }
.brand-name span { color: #2563EB; }
.brand-sub { font-size: .70rem; color: #64748B; letter-spacing: .11em; margin-top: 4px; font-weight: 500; }
.side-intro { color: #64748B; font-size: .77rem; line-height: 1.65; margin: 0 0 9px 1px; }
.side-title { color: #94A3B8; font-size: .66rem; font-weight: 700; letter-spacing: .14em; margin: 2px 0 0 1px; }
.side-divider { height: 1px; background: #EAF0F7; margin: 9px 0 2px; }
.side-foot { color: #A0AEC0; font-size: .67rem; line-height: 1.65; margin-top: 9px; padding-top: 9px; border-top: 1px solid #EEF3F8; }

/* ---------- Sidebar data source card ---------- */
.dataset-card {
  background: linear-gradient(135deg, #F8FBFF 0%, #F4F8FE 100%);
  border: 1px solid #E1ECF9; border-radius: 14px; padding: 11px 12px 10px; margin-top: 1px;
}
.dataset-card-top { display: flex; justify-content: space-between; align-items: center; gap: 6px; margin-bottom: 7px; }
.source-badge {
  display: inline-flex; align-items: center; gap: 5px; font-size: .65rem; font-weight: 700;
  background: #E6F0FF; color: #1D4ED8; border-radius: 999px; padding: 3px 8px; white-space: nowrap;
}
.source-badge.cleaned { background: #DCFCE7; color: #15803D; }
.dataset-rows { color: #64748B; font-size: .67rem; white-space: nowrap; }
.dataset-name { color: #172033; font-size: .88rem; font-weight: 650; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; margin-bottom: 4px; }
.dataset-meta { color: #7C8BA1; font-size: .68rem; }
.source-warning { color: #92400E; background: #FFFBEB; border: 1px solid #FDE68A; border-radius: 10px; padding: 8px 10px; font-size: .71rem; line-height: 1.55; margin-top: 6px; }

/* ---------- Sidebar navigation (st.radio) ---------- */
[data-testid="stSidebar"] [role="radiogroup"] { gap: 3px; width: 100%; }
[data-testid="stSidebar"] [role="radiogroup"] > label {
  display: flex; align-items: center; width: 100%; margin: 0; padding: 9px 11px;
  border-radius: 11px; color: #526176; font-size: .855rem; font-weight: 500; line-height: 1.2;
  transition: background .15s ease, color .15s ease; cursor: pointer;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:hover { background: #F3F7FD; color: #1D4ED8; }
[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
  background: linear-gradient(90deg, #EAF3FF 0%, #F3F8FF 100%); color: #1D4ED8; font-weight: 700;
  box-shadow: inset 3px 0 0 #2563EB;
}
/* Hide the default radio dot; checked labels carry the active state. */
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child { display: none; }
[data-testid="stSidebar"] [role="radiogroup"] > label::before {
  flex: 0 0 18px; width: 18px; height: 18px; margin-right: 9px; display: inline-block; opacity: .62;
  background-color: currentColor; content: "";
  -webkit-mask-position: center; -webkit-mask-repeat: no-repeat; -webkit-mask-size: 18px 18px;
  mask-position: center; mask-repeat: no-repeat; mask-size: 18px 18px;
}
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-child(1)::before {
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='3' width='7' height='7' rx='1.5'/%3E%3Crect x='14' y='3' width='7' height='7' rx='1.5'/%3E%3Crect x='3' y='14' width='7' height='7' rx='1.5'/%3E%3Crect x='14' y='14' width='7' height='7' rx='1.5'/%3E%3C/svg%3E");
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='1.9' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='3' width='7' height='7' rx='1.5'/%3E%3Crect x='14' y='3' width='7' height='7' rx='1.5'/%3E%3Crect x='3' y='14' width='7' height='7' rx='1.5'/%3E%3Crect x='14' y='14' width='7' height='7' rx='1.5'/%3E%3C/svg%3E");
}
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-child(2)::before {
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M4 20V10M10 20V4M16 20v-8M22 20H2'/%3E%3C/svg%3E");
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M4 20V10M10 20V4M16 20v-8M22 20H2'/%3E%3C/svg%3E");
}
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-child(3)::before {
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M4 18L10 6l4 8 3-5 3 3'/%3E%3Ccircle cx='10' cy='6' r='1.3' fill='black'/%3E%3Ccircle cx='17' cy='9' r='1.3' fill='black'/%3E%3C/svg%3E");
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round'%3E%3Cpath d='M4 18L10 6l4 8 3-5 3 3'/%3E%3Ccircle cx='10' cy='6' r='1.3' fill='black'/%3E%3Ccircle cx='17' cy='9' r='1.3' fill='black'/%3E%3C/svg%3E");
}
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-child(4)::before {
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3l8 3v6c0 4.6-3.3 7.8-8 9-4.7-1.2-8-4.4-8-9V6l8-3z'/%3E%3Cpath d='M8.5 12l2.4 2.4 4.6-4.8'/%3E%3C/svg%3E");
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Cpath d='M12 3l8 3v6c0 4.6-3.3 7.8-8 9-4.7-1.2-8-4.4-8-9V6l8-3z'/%3E%3Cpath d='M8.5 12l2.4 2.4 4.6-4.8'/%3E%3C/svg%3E");
}
[data-testid="stSidebar"] [role="radiogroup"] > label:nth-child(5)::before {
  -webkit-mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='4' width='18' height='16' rx='2'/%3E%3Cpath d='M3 10h18M3 15h18M9 10v10M15 10v10'/%3E%3C/svg%3E");
  mask-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='black' stroke-width='2' stroke-linecap='round' stroke-linejoin='round'%3E%3Crect x='3' y='4' width='18' height='16' rx='2'/%3E%3Cpath d='M3 10h18M3 15h18M9 10v10M15 10v10'/%3E%3C/svg%3E");
}

/* ---------- Sidebar form controls ---------- */
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] {
  background: #F8FAFC; border: 1px dashed #C9D8EA; border-radius: 13px;
  padding: 10px 10px 9px; min-height: 0; gap: 4px; flex-wrap: wrap;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"]:hover { border-color: #2563EB; background: #F5F9FF; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button {
  background: #EAF2FF; color: #1D4ED8; border: 1px solid #D8E7FF; border-radius: 9px;
  font-size: .73rem; font-weight: 600; min-height: 1.9rem; padding: 4px 10px;
}
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] button:hover { background: #DDEBFF; color: #1E40AF; border-color: #BFD4F5; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"] small { font-size: .67rem; color: #8A9AAE; line-height: 1.5; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] { line-height: 1.5; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] span { font-size: .75rem !important; color: #475569 !important; }
[data-testid="stSidebar"] [data-testid="stFileUploaderDropzoneInstructions"] small { font-size: .66rem !important; }
[data-testid="stSidebar"] [data-testid="stFileUploaderFile"] { font-size: .74rem; padding-top: 2px; }

div[data-baseweb="select"] > div {
  border-radius: 10px !important; border-color: #DDE7F3 !important; background: #FFFFFF;
  min-height: 38px; font-size: .84rem; transition: border-color .15s ease, box-shadow .15s ease;
}
[data-testid="stSidebar"] div[data-baseweb="select"] > div { background: #F8FAFC; }
div[data-baseweb="select"] > div:hover { border-color: #A9C4EA !important; }
div[data-baseweb="select"] > div:focus-within { border-color: #2563EB !important; box-shadow: 0 0 0 2px rgba(37, 99, 235, .11); }
div[data-baseweb="tag"] { background: #EAF2FF !important; color: #1D4ED8 !important; border-radius: 6px !important; }
div[data-baseweb="tag"] span, div[data-baseweb="tag"] svg { color: #1D4ED8 !important; fill: #1D4ED8 !important; }
[data-baseweb="popover"] [role="listbox"] { border-radius: 12px; box-shadow: 0 16px 40px rgba(15, 23, 42, .14); border: 1px solid #E4ECF5; padding: 6px; }
[data-baseweb="popover"] [role="option"] { border-radius: 8px; font-size: .84rem; }
[data-testid="stSidebar"] [data-testid="stDateInput"] input { font-size: .79rem; color: #334155; }
[data-testid="stDateInput"] > div > div { border-radius: 10px; border-color: #DDE7F3; }
[data-testid="stSidebar"] [data-testid="stDateInput"] > div > div { background: #F8FAFC; }
[data-testid="stSegmentedControl"] button { border-radius: 9px; font-size: .76rem; min-height: 2.1rem; padding: 3px 8px; }
[data-testid="stSidebar"] [data-testid="stSegmentedControl"] { margin-top: 1px; }

/* ---------- Buttons & feedback ---------- */
.stButton > button, .stDownloadButton > button {
  border-radius: 11px; border: 1px solid #DCE6F2; background: #FFFFFF; color: #334155;
  font-weight: 600; font-size: .83rem; min-height: 2.55rem; box-shadow: none;
  transition: all .15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
  border-color: #93C5FD; color: #1D4ED8; background: #F8FBFF;
}
.stButton > button[kind="primary"], button[data-testid="stBaseButton-primary"] {
  background: #2563EB; border-color: #2563EB; color: #FFFFFF;
  box-shadow: 0 7px 16px rgba(37, 99, 235, .20);
}
.stButton > button[kind="primary"]:hover, button[data-testid="stBaseButton-primary"]:hover {
  background: #1D4ED8; border-color: #1D4ED8; color: #FFFFFF;
}
.stButton > button:disabled, button[data-testid="stBaseButton-primary"]:disabled {
  background: #F1F5F9; border-color: #E2E8F0; color: #94A3B8; box-shadow: none;
}
.stDownloadButton > button { background: #FFFFFF; color: #1D4ED8; border-color: #BFD4F5; }
.stDownloadButton > button:hover { background: #F2F7FF; border-color: #93C5FD; color: #1D4ED8; }
.stButton > button p, .stDownloadButton > button p { font-size: inherit; font-weight: inherit; }
[data-testid="stAlert"] { border-radius: 13px; font-size: .84rem; }

/* ---------- Main headings ---------- */
.page-head { margin: 2px 0 2px; }
.eyebrow {
  color: #2563EB; font-size: .68rem; font-weight: 700; letter-spacing: .17em;
  text-transform: uppercase; margin-bottom: 8px; display: flex; align-items: center; gap: 8px;
}
.eyebrow::before { content: ""; width: 17px; height: 1.5px; border-radius: 2px; background: #2563EB; display: inline-block; }
.page-head h1 { color: #0F172A; font-size: 2.05rem; line-height: 1.24; letter-spacing: -.035em; font-weight: 780; margin: 0 0 9px; }
.page-head p { color: #64748B; font-size: .92rem; line-height: 1.7; margin: 0; max-width: 760px; }
.scope-strip {
  display: flex; align-items: center; flex-wrap: wrap; gap: 8px 11px;
  background: rgba(255, 255, 255, .76); border: 1px solid #E3ECF6; border-radius: 12px;
  padding: 9px 13px; margin: 12px 0 2px; color: #64748B; font-size: .76rem; line-height: 1.4;
  backdrop-filter: blur(6px);
}
.scope-strip strong { color: #1E293B; font-weight: 700; font-variant-numeric: tabular-nums; }
.scope-dot { width: 6px; height: 6px; border-radius: 50%; background: #10B981; box-shadow: 0 0 0 4px rgba(16, 185, 129, .13); display: inline-block; flex: 0 0 6px; }
.scope-sep { color: #CBD5E1; }
.scope-pill {
  margin-left: auto; background: #EEF5FF; color: #1D4ED8; font-weight: 600; font-size: .69rem;
  padding: 4px 9px; border-radius: 999px; white-space: nowrap;
}
.scope-pill.plain { background: #F1F5F9; color: #64748B; }
.section-label { display: flex; align-items: center; gap: 8px; color: #94A3B8; font-size: .68rem; font-weight: 700; letter-spacing: .13em; margin: 11px 2px -1px; }
.section-label::after { content: ""; height: 1px; flex: 1; background: #E5EDF6; }

/* ---------- KPI cards (rendered as HTML) ---------- */
.kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px; margin: 2px 0 2px; }
.kpi-card {
  position: relative; overflow: hidden; background: #FFFFFF; border: 1px solid #E4ECF5;
  border-radius: 18px; padding: 16px 17px 14px; min-height: 135px;
  box-shadow: 0 10px 30px rgba(30, 64, 120, .045);
}
.kpi-card::after {
  content: ""; position: absolute; right: -30px; top: -34px; width: 105px; height: 105px;
  border-radius: 50%; background: radial-gradient(circle, var(--tint) 0%, transparent 68%); opacity: .9; pointer-events: none;
}
.kpi-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 8px; }
.kpi-label { color: #64748B; font-size: .78rem; font-weight: 600; margin: 0 0 5px; letter-spacing: .01em; }
.kpi-icon { width: 32px; height: 32px; border-radius: 10px; background: var(--soft); color: var(--accent); display: grid; place-items: center; flex: 0 0 32px; }
.kpi-icon svg { width: 17px; height: 17px; }
.kpi-value { color: #0F172A; font-size: 1.9rem; line-height: 1.15; font-weight: 780; letter-spacing: -.035em; font-variant-numeric: tabular-nums; margin: 1px 0 10px; white-space: nowrap; }
.kpi-unit { font-size: .95rem; font-weight: 650; color: #64748B; margin-left: 4px; letter-spacing: 0; }
.kpi-foot { display: flex; align-items: center; gap: 7px; flex-wrap: wrap; font-size: .71rem; color: #7C8BA1; line-height: 1.4; }
.delta-pill { padding: 3px 7px; border-radius: 999px; font-weight: 700; font-size: .69rem; white-space: nowrap; font-variant-numeric: tabular-nums; }
.delta-up { color: #047857; background: #ECFDF5; }
.delta-down { color: #BE123C; background: #FFF1F2; }
.delta-flat { color: #64748B; background: #F1F5F9; }
.delta-note { color: #94A3B8; font-size: .70rem; }

/* ---------- Cards & layout ---------- */
[data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] {
  background: #FFFFFF; border: 1px solid #E4ECF5 !important; border-radius: 20px !important;
  padding: 17px 19px 14px !important; box-shadow: 0 12px 34px rgba(30, 64, 120, .045);
}
[data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] > div > [data-testid="stVerticalBlock"] { gap: .48rem; }
[data-testid="stMain"] div[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlock"] { gap: .48rem; }
.card-head { display: flex; justify-content: space-between; gap: 10px; align-items: flex-start; margin: 0 0 1px; }
.card-title { color: #172033; font-size: 1rem; line-height: 1.4; font-weight: 700; letter-spacing: -.015em; margin: 0; padding: 0; }
.card-caption { color: #8A9AAE; font-size: .75rem; line-height: 1.6; margin: 3px 0 0; }
.card-eyebrow { color: #94A3B8; font-size: .64rem; font-weight: 700; letter-spacing: .12em; margin-bottom: 4px; }
[data-testid="stMain"] [data-testid="stWidgetLabel"] p { font-size: .77rem; font-weight: 600; color: #64748B; }
[data-testid="stMain"] [data-testid="stWidgetLabel"] { margin-bottom: -0.1rem; }
[data-testid="stMain"] [data-testid="stPlotlyChart"] { margin: -2px 0 -3px; }
[data-testid="stMain"] [data-testid="stCaptionContainer"] p { font-size: .74rem; color: #8A9AAE; line-height: 1.6; }
[data-testid="stMain"] [data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; }
[data-testid="stMain"] .stCheckbox p { font-size: .84rem; color: #334155; font-weight: 500; }
[data-testid="stMain"] [data-testid="stCheckbox"] { margin-top: 1px; }

/* ---------- Overview: insights ---------- */
.insight-list { display: flex; flex-direction: column; gap: 9px; margin-top: 3px; }
.insight-item {
  display: grid; grid-template-columns: 27px minmax(0, 1fr); gap: 10px; align-items: start;
  background: #F8FAFD; border: 1px solid #EDF3F9; border-radius: 12px; padding: 10px 11px;
}
.insight-num { width: 25px; height: 25px; border-radius: 8px; background: var(--soft); color: var(--accent); font-weight: 750; font-size: .70rem; display: grid; place-items: center; }
.insight-kicker { color: #8A9AAE; font-size: .64rem; font-weight: 700; letter-spacing: .07em; margin: 1px 0 3px; }
.insight-text { color: #334155; font-size: .82rem; line-height: 1.62; word-break: break-word; }
.insight-text strong { color: #0F172A; font-weight: 700; }
.insight-text.positive strong { color: #047857; }
.insight-text.negative strong { color: #BE123C; }
.insight-footnote { color: #94A3B8; font-size: .69rem; line-height: 1.55; margin-top: 2px; }

/* ---------- Empty states, callouts, quality detail ---------- */
.empty-state { display: flex; flex-direction: column; align-items: center; justify-content: center; text-align: center; padding: 34px 18px 32px; }
.empty-icon { width: 50px; height: 50px; border-radius: 15px; background: #F1F6FD; color: #6488B8; display: grid; place-items: center; margin-bottom: 11px; }
.empty-icon svg { width: 24px; height: 24px; }
.empty-title { color: #334155; font-weight: 700; font-size: .93rem; margin-bottom: 5px; }
.empty-text { color: #8A9AAE; font-size: .79rem; line-height: 1.7; max-width: 440px; }
.callout { border-radius: 13px; padding: 11px 13px; font-size: .81rem; line-height: 1.65; background: #F1F7FF; border: 1px solid #DDEBFF; color: #334155; margin: 2px 0; }
.callout strong { color: #1D4ED8; }
.callout.warn { background: #FFF9ED; border-color: #FBE5C0; color: #785213; }
.callout.warn strong { color: #92400E; }
.callout.success { background: #F1FBF6; border-color: #CDEFE0; color: #276152; }
.callout.success strong { color: #047857; }
.callout small { display: block; color: #7C8BA1; font-size: .72rem; margin-top: 3px; line-height: 1.6; }
.quality-summary { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 2px; }
.quality-chip { border: 1px solid #E8EFF7; border-radius: 11px; background: #F9FBFD; padding: 8px 11px; min-width: 105px; }
.quality-chip .quality-chip-label { font-size: .66rem; color: #8A9AAE; margin-bottom: 2px; }
.quality-chip .quality-chip-value { font-size: .9rem; color: #334155; font-weight: 700; font-variant-numeric: tabular-nums; }
.detail-stats { display: grid; grid-template-columns: repeat(auto-fit, minmax(105px, 1fr)); gap: 8px; margin: 3px 0 2px; }
.detail-stat { background: #F8FAFD; border: 1px solid #EDF3F9; border-radius: 11px; padding: 9px 10px; }
.detail-stat-label { font-size: .66rem; color: #8A9AAE; margin-bottom: 3px; }
.detail-stat-value { font-size: .88rem; font-weight: 700; color: #1E293B; font-variant-numeric: tabular-nums; word-break: break-all; }
.freq-list { display: flex; flex-direction: column; gap: 8px; margin-top: 4px; }
.freq-row { display: grid; grid-template-columns: minmax(72px, 138px) minmax(0, 1fr) 65px; gap: 9px; align-items: center; font-size: .78rem; color: #475569; }
.freq-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.freq-track { height: 6px; border-radius: 6px; background: #EEF3F9; overflow: hidden; }
.freq-bar { height: 100%; border-radius: 6px; background: linear-gradient(90deg, #7DB0FF, #2563EB); }
.freq-count { text-align: right; font-size: .71rem; color: #64748B; font-variant-numeric: tabular-nums; white-space: nowrap; }
.detail-range { color: #475569; background: #F8FAFD; border: 1px solid #EDF3F9; border-radius: 11px; padding: 10px 12px; font-size: .83rem; margin: 2px 0; }

/* ---------- Correlation relation list ---------- */
.relation-list { display: flex; flex-direction: column; gap: 12px; margin-top: 4px; }
.relation-item { padding: 0 0 2px; }
.relation-head { display: flex; justify-content: space-between; gap: 8px; align-items: center; margin-bottom: 5px; }
.relation-pair { color: #334155; font-size: .81rem; font-weight: 600; overflow-wrap: anywhere; }
.relation-badge { font-size: .66rem; font-weight: 700; padding: 3px 7px; border-radius: 999px; white-space: nowrap; }
.relation-badge.positive { color: #1D4ED8; background: #EAF2FF; }
.relation-badge.negative { color: #BE123C; background: #FFF1F2; }
.relation-badge.neutral { color: #64748B; background: #F1F5F9; }
.relation-track { height: 6px; border-radius: 6px; background: #F0F4F9; overflow: hidden; margin-bottom: 5px; }
.relation-fill { height: 100%; border-radius: 6px; display: block; }
.relation-fill.positive { background: linear-gradient(90deg, #8DB8FF, #2563EB); }
.relation-fill.negative { background: linear-gradient(90deg, #FDA4AF, #E11D48); }
.relation-fill.neutral { background: #CBD5E1; }
.relation-meta { color: #8A9AAE; font-size: .69rem; display: flex; justify-content: space-between; gap: 8px; }
.relation-meta strong { color: #475569; font-weight: 700; font-variant-numeric: tabular-nums; }
.relation-empty { color: #8A9AAE; font-size: .82rem; padding: 20px 0; text-align: center; }

/* ---------- Footer ---------- */
.app-footer { color: #94A3B8; font-size: .68rem; line-height: 1.65; text-align: center; padding: 8px 0 2px; letter-spacing: .015em; }
.app-footer b { color: #64748B; font-weight: 600; }

/* ---------- Responsive ---------- */
@media (max-width: 1180px) {
  [data-testid="stMain"] .block-container { padding: 1.6rem 1.5rem 1.6rem 1.7rem; }
  .kpi-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .page-head h1 { font-size: 1.85rem; }
}
@media (max-width: 700px) {
  [data-testid="stMain"] .block-container { padding: 1.25rem 1rem 1.4rem; }
  .page-head h1 { font-size: 1.62rem; }
  .page-head p { font-size: .86rem; }
  .kpi-grid { grid-template-columns: 1fr; }
  .kpi-card { min-height: 118px; }
  .scope-pill { margin-left: 0; }
  .freq-row { grid-template-columns: minmax(70px, 120px) minmax(0, 1fr) 60px; }
}
</style>
"""
