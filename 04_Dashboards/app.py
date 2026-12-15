import base64
import json
import os
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
try:
    import pyodbc
except ImportError:
    pyodbc = None
import streamlit as st
from plotly.colors import sample_colorscale
from plotly.subplots import make_subplots

# ==========================================
# 1. Page Config & Dynamic FinTech Theme
# ==========================================
BASE_DIR = Path(__file__).resolve().parent
ICON_PATH = BASE_DIR / "logo.png"

st.set_page_config(
    page_title="FTIP | Financial Transaction Intelligence Platform",
    page_icon=str(ICON_PATH) if ICON_PATH.is_file() else "🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)


def get_ftip_svg(width=46, height=48, dark_surface=True, is_dark_theme=True):
    themed_names = (
        ["logo_dark.png", "logo_dark.svg", "logo_dark.webp", "logo_dark.jpg"]
        if dark_surface
        else ["logo_light.png", "logo_light.svg", "logo_light.webp", "logo_light.jpg"]
    )
    candidates = themed_names + ["logo.png", "logo.svg", "logo.webp", "logo.jpg"]
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }

    for folder in (BASE_DIR, BASE_DIR / "assets"):
        for name in candidates:
            img_path = folder / name
            if img_path.is_file():
                mime = mime_map.get(img_path.suffix.lower(), "image/png")
                encoded = base64.b64encode(img_path.read_bytes()).decode("ascii")
                return (
                    f'<img src="data:{mime};base64,{encoded}" '
                    f'style="width:{width}px; height:{height}px; object-fit:contain; border-radius:8px; flex-shrink:0;" />'
                )

    c_primary = "#3F4CE0" if is_dark_theme else "#4549E8"
    c_secondary = "#5869E6" if is_dark_theme else "#7277F5"
    c_success = "#10B981" if is_dark_theme else "#16B88A"
    stroke_f = "#F3F4F6" if dark_surface else c_primary
    stroke_t = "#A5B4FC" if dark_surface else c_secondary
    uid = f"{'d' if dark_surface else 'l'}_{'dm' if is_dark_theme else 'lm'}"
    return (
        f'<svg width="{width}" height="{height}" viewBox="0 0 110 115" fill="none" xmlns="http://www.w3.org/2000/svg">'
        f'<defs>'
        f'<linearGradient id="ftipShield_{uid}" x1="16" y1="10" x2="90" y2="105" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="{c_primary}"/><stop offset="100%" stop-color="{c_secondary}"/></linearGradient>'
        f'<linearGradient id="ftipCurve_{uid}" x1="16" y1="84" x2="92" y2="30" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0%" stop-color="{c_secondary}"/><stop offset="100%" stop-color="{c_primary}"/></linearGradient>'
        f'</defs>'
        f'<path d="M84 23C73 21 62 16 53 10C44 16 33 21 18 23V54C18 80 34 98 53 106C72 98 88 80 88 54V42" stroke="url(#ftipShield_{uid})" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round"/>'
        f'<path d="M33 90V43C33 36 37 33 44 33H77C77 39 73 42 67 42H44V55H65C65 60 61 63 55 63H44V82C44 87 40 90 33 90Z" stroke="{stroke_f}" stroke-width="3.8" stroke-linejoin="round"/>'
        f'<path d="M56 63H66V83C66 88 62 91 56 91V63Z" stroke="{stroke_t}" stroke-width="3.6" stroke-linejoin="round"/>'
        f'<path d="M18 84C28 65 44 58 63 56C76 54 85 45 92 31" stroke="url(#ftipCurve_{uid})" stroke-width="4.5" stroke-linecap="round"/>'
        f'<circle cx="93" cy="29" r="6" fill="{c_success}"/>'
        f'</svg>'
    )


st.session_state.setdefault("ui_theme", "☀️ Light Mode")
IS_DARK = st.session_state["ui_theme"] == "🌙 Dark Mode"

st.sidebar.markdown(
    '<div style="display:flex; align-items:center; gap:11px; padding:4px 2px 14px 2px; border-bottom:1px solid rgba(255,255,255,0.08); margin-bottom:12px;">'
    f'{get_ftip_svg(dark_surface=True, is_dark_theme=IS_DARK)}<div>'
    '<div style="font-size:1.75rem; font-weight:800; letter-spacing:1.2px; color:#F3F4F6; line-height:1;">FTIP</div>'
    '<div style="font-size:0.56rem; font-weight:600; letter-spacing:0.6px; color:#9CA3AF; margin-top:4px; line-height:1.25;">FINANCIAL TRANSACTION<br>INTELLIGENCE PLATFORM</div>'
    '</div></div>',
    unsafe_allow_html=True,
)

theme_choice = st.sidebar.radio(
    "INTERFACE THEME",
    ["🌙 Dark Mode", "☀️ Light Mode"],
    horizontal=True,
    key="ui_theme",
)
IS_DARK = theme_choice == "🌙 Dark Mode"

if IS_DARK:
    PALETTE = {
        "bg": "#0B0E14",
        "sidebar": "#0F121A",
        "card": "#1E2330",
        "primary": "#3F4CE0",
        "secondary": "#5869E6",
        "tint_soft": "#818CF8",
        "tint_deep": "#2A3366",
        "navy": "#11163B",
        "slate": "#64748B",
        "text": "#F3F4F6",
        "muted": "#9CA3AF",
        "border": "#2A3142",
        "grid": "#2A3142",
        "success": "#10B981",
        "warning": "#F59E0B",
        "danger": "#EF4444",
    }
    MONO_SCALE = ["#2A3366", "#354199", "#3F4CE0", "#5869E6", "#818CF8"]
    CHANNEL_COLORS = {
        "Swipe Transaction": "#2E3A75",
        "Chip Transaction": "#3F4CE0",
        "Online Transaction": "#5869E6",
    }
    SIDEBAR_BG = PALETTE["sidebar"]
    SIDEBAR_BORDER = PALETTE["border"]
    CARD_SHADOW = "0 4px 14px rgba(0, 0, 0, 0.28)"
else:
    PALETTE = {
        "bg": "#F5F6FC",
        "sidebar": "#11163B",
        "card": "#FFFFFF",
        "primary": "#4549E8",
        "secondary": "#7277F5",
        "tint_soft": "#B4B8FA",
        "tint_deep": "#E0E2FE",
        "navy": "#11163B",
        "slate": "#475569",
        "text": "#1E293B",
        "muted": "#64748B",
        "border": "#E2E8F0",
        "grid": "#F1F5F9",
        "success": "#16B88A",
        "warning": "#F2A93B",
        "danger": "#E84D5B",
    }
    MONO_SCALE = ["#B4B8FA", "#7277F5", "#4549E8", "#3538CD", "#11163B"]
    CHANNEL_COLORS = {
        "Swipe Transaction": "#11163B",
        "Chip Transaction": "#4549E8",
        "Online Transaction": "#7277F5",
    }
    SIDEBAR_BG = "linear-gradient(180deg, #11163B 0%, #0B0F2B 100%)"
    SIDEBAR_BORDER = "rgba(255,255,255,0.08)"
    CARD_SHADOW = "0 1px 4px rgba(17, 22, 59, 0.04)"

CHART_HEIGHT = 420

if IS_DARK:
    SIDEBAR_INPUT_BG = PALETTE["card"]
    SIDEBAR_INPUT_BORDER = PALETTE["border"]
    SIDEBAR_INPUT_TEXT = PALETTE["text"]
    SIDEBAR_RADIO_HOVER = PALETTE["card"]
    SIDEBAR_BTN_BG = PALETTE["card"]
    SIDEBAR_BTN_BORDER = PALETTE["border"]
    MAIN_INPUT_CSS = f"""
    [data-testid="stForm"] {{
        background-color: {PALETTE['card']} !important;
        border: 1px solid {PALETTE['border']} !important;
        border-radius: 12px !important;
    }}
    [data-testid="stMetric"] {{
        background-color: {PALETTE['card']} !important;
        border: 1px solid {PALETTE['border']} !important;
        border-radius: 12px !important;
        padding: 12px 16px !important;
    }}
    [data-testid="stMetricLabel"] p, [data-testid="stMetricLabel"] {{
        color: {PALETTE['muted']} !important;
    }}
    [data-testid="stMetricValue"] {{
        color: {PALETTE['text']} !important;
    }}
    [data-testid="stAlert"] {{
        background-color: {PALETTE['card']} !important;
        color: {PALETTE['text']} !important;
        border: 1px solid {PALETTE['border']} !important;
        border-radius: 10px !important;
    }}
    [data-testid="stAlert"] p, [data-testid="stAlert"] span {{
        color: {PALETTE['text']} !important;
    }}
    [data-testid="stMain"] input,
    [data-testid="stMain"] [data-baseweb="input"],
    [data-testid="stMain"] [data-baseweb="base-input"],
    [data-testid="stMain"] [data-baseweb="select"] > div,
    [data-testid="stMain"] [data-testid="stSelectbox"] [role="group"] {{
        background-color: {PALETTE['sidebar']} !important;
        color: {PALETTE['text']} !important;
        -webkit-text-fill-color: {PALETTE['text']} !important;
        border-color: {PALETTE['border']} !important;
    }}
    [data-testid="stMain"] [data-baseweb="select"] div,
    [data-testid="stMain"] [data-baseweb="select"] svg,
    [data-testid="stMain"] label p {{
        color: {PALETTE['text']} !important;
        fill: {PALETTE['text']} !important;
    }}
    [data-testid="stNumberInputStepUp"],
    [data-testid="stNumberInputStepDown"] {{
        background-color: {PALETTE['card']} !important;
        color: {PALETTE['text']} !important;
        border-color: {PALETTE['border']} !important;
    }}
    [data-testid="stFormSubmitButton"] button {{
        background-color: {PALETTE['primary']} !important;
        color: #FFFFFF !important;
        border: none !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
    }}
    [data-testid="stFormSubmitButton"] button:hover {{
        background-color: {PALETTE['secondary']} !important;
    }}
    [data-baseweb="popover"] > div,
    [data-baseweb="menu"],
    [role="listbox"] {{
        background-color: {PALETTE['card']} !important;
        border: 1px solid {PALETTE['border']} !important;
        color: {PALETTE['text']} !important;
    }}
    [role="option"] {{
        background-color: {PALETTE['card']} !important;
        color: {PALETTE['text']} !important;
    }}
    [role="option"]:hover, [aria-selected="true"] {{
        background-color: {PALETTE['primary']} !important;
        color: #FFFFFF !important;
    }}
    """
else:
    SIDEBAR_INPUT_BG = "#FFFFFF"
    SIDEBAR_INPUT_BORDER = "#CBD5E1"
    SIDEBAR_INPUT_TEXT = "#1E293B"
    SIDEBAR_RADIO_HOVER = "#1E265E"
    SIDEBAR_BTN_BG = "transparent"
    SIDEBAR_BTN_BORDER = "rgba(255,255,255,0.28)"
    MAIN_INPUT_CSS = ""

st.markdown(f"""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"] {{
        font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    }}
    .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] {{
        background-color: {PALETTE['bg']} !important;
        color: {PALETTE['text']} !important;
    }}

    [data-testid="stDecoration"], [data-testid="stDeployButton"],
    [data-testid="stAppDeployButton"], #MainMenu, [data-testid="stMainMenu"] {{
        display: none !important;
    }}
    [data-testid="stHeader"], [data-testid="stToolbar"] {{
        background: transparent !important;
        pointer-events: none;
    }}
    [data-testid="stExpandSidebarButton"],
    [data-testid="stSidebarCollapsedControl"],
    [data-testid="collapsedControl"] {{
        position: fixed !important;
        top: 12px;
        left: 14px;
        z-index: 999999;
        pointer-events: auto !important;
        visibility: visible !important;
        display: inline-flex !important;
        align-items: center;
        justify-content: center;
        min-width: 36px;
        min-height: 36px;
        background: {PALETTE['navy']} !important;
        border: 1px solid {PALETTE['border']} !important;
        border-radius: 9px !important;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.35);
    }}
    [data-testid="stExpandSidebarButton"] *,
    [data-testid="stSidebarCollapsedControl"] *,
    [data-testid="collapsedControl"] * {{
        color: #FFFFFF !important;
        fill: #FFFFFF !important;
    }}
    [data-testid="stExpandSidebarButton"]:hover,
    [data-testid="stSidebarCollapsedControl"]:hover,
    [data-testid="collapsedControl"]:hover {{
        background: {PALETTE['primary']} !important;
        border-color: {PALETTE['primary']} !important;
    }}
    .block-container {{
        padding-top: 2.2rem !important;
        padding-bottom: 2.5rem !important;
        max-width: 1460px;
    }}

    [data-testid="stSidebar"] {{
        background: {SIDEBAR_BG} !important;
        border-right: 1px solid {SIDEBAR_BORDER} !important;
    }}
    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3,
    [data-testid="stSidebar"] p,
    [data-testid="stSidebar"] label {{
        color: #F3F4F6 !important;
    }}
    [data-testid="stSidebarCollapseButton"] {{ visibility: visible !important; }}
    [data-testid="stSidebarCollapseButton"] * {{ color: #F3F4F6 !important; }}

    [data-testid="stSidebar"] [data-testid="stSelectbox"] [role="group"],
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] .react-aria-ComboBox > [role="group"],
    [data-testid="stSidebar"] div[data-baseweb="select"] > div {{
        background-color: {SIDEBAR_INPUT_BG} !important;
        border: 1px solid {SIDEBAR_INPUT_BORDER} !important;
        border-radius: 8px !important;
    }}
    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] [data-testid="stSelectbox"] svg,
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] svg,
    [data-testid="stSidebar"] div[data-baseweb="select"] div {{
        color: {SIDEBAR_INPUT_TEXT} !important;
        -webkit-text-fill-color: {SIDEBAR_INPUT_TEXT};
        font-size: 0.82rem;
    }}

    [data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-tag],
    [data-testid="stSidebar"] [data-baseweb="tag"] {{
        background-color: {PALETTE['primary']} !important;
        border-radius: 6px !important;
    }}
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-tag] *,
    [data-testid="stSidebar"] [data-baseweb="tag"] * {{
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF;
        fill: #FFFFFF !important;
    }}

    [data-testid="stSidebar"] [data-testid="stMultiSelectTagsContainer"],
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] .react-aria-ComboBox > [role="group"] {{ max-height: 240px !important; }}
    [data-testid="stSidebar"] [data-testid="stMultiSelect"] [data-tag] {{ font-size: 0.76rem; }}

    [data-testid="stSidebar"] .stButton button {{
        background: {SIDEBAR_BTN_BG} !important;
        border: 1px solid {SIDEBAR_BTN_BORDER} !important;
        border-radius: 9px;
        color: #F3F4F6 !important;
    }}
    [data-testid="stSidebar"] .stButton button:hover {{
        background: {PALETTE['primary']} !important;
        border-color: {PALETTE['primary']} !important;
        color: #FFFFFF !important;
    }}

    [data-testid="stSidebar"] div[role="radiogroup"] label {{
        padding: 7px 10px;
        border-radius: 9px;
        margin-bottom: 2px;
        transition: background 0.15s ease;
    }}
    [data-testid="stSidebar"] div[role="radiogroup"] label:hover {{
        background-color: {SIDEBAR_RADIO_HOVER};
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid {PALETTE['border']} !important;
        border-radius: 12px !important;
        overflow: hidden;
        box-shadow: {CARD_SHADOW};
    }}

    .kpi-grid {{
        display: grid;
        gap: 16px;
        margin-bottom: 6px;
    }}
    .kpi-grid-5 {{ grid-template-columns: repeat(5, minmax(0, 1fr)); }}
    .kpi-grid-4 {{ grid-template-columns: repeat(4, minmax(0, 1fr)); }}
    .kpi-grid-3 {{ grid-template-columns: repeat(3, minmax(0, 1fr)); }}
    @media (max-width: 1200px) {{
        .kpi-grid-5, .kpi-grid-4 {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 640px) {{
        .kpi-grid {{ grid-template-columns: 1fr; }}
    }}
    .kpi-card {{
        background: {PALETTE['card']};
        border: 1px solid {PALETTE['border']};
        border-radius: 12px;
        padding: 16px 18px;
        box-shadow: {CARD_SHADOW};
        display: flex;
        flex-direction: column;
        justify-content: space-between;
        height: 132px;
        box-sizing: border-box;
    }}
    .kpi-top {{ display: flex; align-items: center; justify-content: space-between; gap: 8px; }}
    .kpi-title, .kpi-sub {{ white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: {PALETTE['muted']}; }}
    .kpi-title {{ font-size: 0.7rem; font-weight: 700; text-transform: uppercase; letter-spacing: 0.2px; }}
    .kpi-sub {{ font-size: 0.74rem; font-weight: 500; }}
    .kpi-pill {{ font-size: 0.6rem; font-weight: 700; padding: 3px 7px; border-radius: 6px; flex-shrink: 0; }}
    .kpi-val {{ font-size: 1.6rem; font-weight: 800; color: {PALETTE['text']}; letter-spacing: -0.5px; line-height: 1.1; }}

    .section-header {{
        font-size: 0.98rem;
        font-weight: 700;
        color: {PALETTE['text']};
        margin: 12px 0 6px 0;
        padding-bottom: 6px;
        border-bottom: 1px solid {PALETTE['border']};
    }}
    .header-badge {{ padding: 6px 12px; border-radius: 8px; font-size: 0.76rem; font-weight: 600; white-space: nowrap; }}

    [class*="st-key-card_"] {{
        background: {PALETTE['card']} !important;
        border-color: {PALETTE['border']} !important;
        border-radius: 12px !important;
        box-shadow: {CARD_SHADOW};
    }}

    {MAIN_INPUT_CSS}
</style>
""", unsafe_allow_html=True)


# ==========================================
# 2. Formatting & Chart Helpers
# ==========================================
def compact(value, prefix=""):
    sign, value = ("-" if value < 0 else ""), abs(float(value))
    for limit, suffix in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= limit:
            return f"{sign}{prefix}{value / limit:,.2f}{suffix}"
    return f"{sign}{prefix}{value:,.0f}"


def ratio(numerator, denominator):
    return numerator / denominator if denominator else np.nan


def show(value, template):
    return "—" if pd.isna(value) else template.format(value)


def pill_colors(kind):
    if IS_DARK:
        return {
            "primary": ("rgba(63, 76, 224, 0.22)", "#818CF8"),
            "secondary": ("rgba(88, 105, 230, 0.22)", "#A5B4FC"),
            "success": ("rgba(16, 185, 129, 0.18)", PALETTE["success"]),
            "warning": ("rgba(245, 158, 11, 0.18)", PALETTE["warning"]),
            "danger": ("rgba(239, 68, 68, 0.18)", PALETTE["danger"]),
        }[kind]
    return {
        "primary": ("#EEF2FF", "#4549E8"),
        "secondary": ("#EEF2FF", "#3538CD"),
        "success": ("#ECFDF5", "#16B88A"),
        "warning": ("#FFFBEB", "#F2A93B"),
        "danger": ("#FEF2F2", "#E84D5B"),
    }[kind]


def style_chart(fig, height=CHART_HEIGHT, show_legend=True):
    fig.update_layout(
        template="plotly_dark" if IS_DARK else "plotly_white",
        height=height,
        showlegend=show_legend,
        plot_bgcolor=PALETTE["card"],
        paper_bgcolor=PALETTE["card"],
        font=dict(color=PALETTE["text"], family="Inter, sans-serif", size=12),
        title=dict(
            font=dict(color=PALETTE["text"], size=14),
            x=0, xref="container", xanchor="left",
            y=1, yref="container", yanchor="top", pad=dict(t=6, l=4),
        ),
        legend=dict(
            title_text="", orientation="h",
            x=0, xanchor="left", y=0, yref="container", yanchor="bottom",
            font=dict(color=PALETTE["muted"], size=11), itemsizing="constant",
        ),
        margin=dict(l=10, r=16, t=52, b=16),
    )
    axis = dict(
        title_font=dict(color=PALETTE["text"], size=12),
        tickfont=dict(color=PALETTE["muted"], size=11),
        gridcolor=PALETTE["grid"],
        zeroline=False,
        automargin=True,
    )
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis)
    return fig


def style_geo_map(fig):
    if IS_DARK:
        fig.update_geos(
            bgcolor=PALETTE["card"],
            landcolor="#161B26",
            lakecolor=PALETTE["bg"],
            subunitcolor=PALETTE["border"],
            countrycolor=PALETTE["border"],
        )
    return fig


def chart(key, fig):
    with st.container(border=True, key=f"card_{key}"):
        st.plotly_chart(fig, use_container_width=True, theme=None, config={"displaylogo": False}, key=f"plot_{key}")


def empty_card(key, title, message):
    with st.container(border=True, key=f"card_{key}", height=CHART_HEIGHT + 34):
        st.markdown(f"**{title}**")
        st.info(message)


def shorten_ticks(fig, labels, width=34):
    labels = [str(v) for v in labels]
    fig.update_yaxes(
        tickmode="array",
        tickvals=labels,
        ticktext=[v if len(v) <= width else v[: width - 1] + "…" for v in labels],
    )


def render_kpis(cards):
    html_parts = []
    for tag, kind, value, title, sub in cards:
        bg, fg = pill_colors(kind)
        html_parts.append(
            f'<div class="kpi-card"><div class="kpi-top">'
            f'<span class="kpi-title" title="{title}">{title}</span>'
            f'<span class="kpi-pill" style="background:{bg}; color:{fg};">{tag}</span></div>'
            f'<div class="kpi-val">{value}</div>'
            f'<div class="kpi-sub" title="{sub}">{sub}</div></div>'
        )
    st.markdown(f'<div class="kpi-grid kpi-grid-{len(cards)}">{"".join(html_parts)}</div>', unsafe_allow_html=True)


# ==========================================
# 3. SQL Server Data Layer & Cloud Snapshot Fallback
# ==========================================
SQL_SERVER = os.environ.get("BIDM_SQL_SERVER", r".\SQLEXPRESS")
CONN_STR = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    f"SERVER={SQL_SERVER};"
    "DATABASE=FinancialDW;"
    "Trusted_Connection=yes;"
    "TrustServerCertificate=yes;"
)
CACHE_DIR = BASE_DIR / "cache"

FILTER_COLS = ["year", "month", "use_chip", "card_type", "fraud_status"]
CUBE_METRICS = [
    "tx_count", "net_volume", "gross_sales", "total_refunds", "purchase_sum", "purchase_count",
    "refund_count", "fraud_cases", "labeled_count", "fraud_loss", "legit_amt_sum", "legit_count",
]
CUSTOMER_ATTRS = [
    "customer_key", "client_id", "current_age", "age_group", "gender", "yearly_income",
    "per_capita_income", "total_debt", "credit_score", "num_credit_cards", "latitude", "longitude",
]
CUSTOMER_METRICS = ["tx_count", "total_spend", "avg_spend"]


@st.cache_resource(show_spinner=False)
def detect_data_source() -> str:
    mode = os.environ.get("BIDM_DATA_MODE", "auto").lower()
    if mode == "snapshot" and (CACHE_DIR / "snap_cube.parquet").is_file():
        return "snapshot"
    # On Linux cloud deployments (e.g. Streamlit Community Cloud) without explicit BIDM_SQL_SERVER,
    # immediately serve pre-aggregated Parquet snapshots without waiting for a Windows SQL timeout.
    if os.name != "nt" and "BIDM_SQL_SERVER" not in os.environ and (CACHE_DIR / "snap_cube.parquet").is_file():
        return "snapshot"
    if pyodbc is not None:
        try:
            with closing(pyodbc.connect(CONN_STR, timeout=3)) as conn, closing(conn.cursor()) as cur:
                cur.execute("SELECT 1")
            return "live"
        except Exception:
            pass
    if (CACHE_DIR / "snap_cube.parquet").is_file():
        return "snapshot"
    return "error"


@st.cache_data(ttl=3600, show_spinner=False)
def load_snap(name: str) -> pd.DataFrame:
    return pd.read_parquet(CACHE_DIR / f"{name}.parquet")


@st.cache_data(ttl=3600, show_spinner=False)
def load_dim_snapshot() -> dict:
    return json.loads((CACHE_DIR / "snap_dim_values.json").read_text(encoding="utf-8"))


@st.cache_data(ttl=3600, show_spinner=False, max_entries=200)
def run_query(query: str) -> pd.DataFrame:
    with closing(pyodbc.connect(CONN_STR, timeout=30)) as conn, closing(conn.cursor()) as cur:
        cur.execute(query)
        columns = [c[0] for c in cur.description]
        rows = [tuple(r) for r in cur.fetchall()]
    return pd.DataFrame.from_records(rows, columns=columns, coerce_float=True)


def agg_columns() -> dict:
    if DATA_MODE != "live":
        return {}
    df = run_query("""
        SELECT TABLE_NAME, COLUMN_NAME
        FROM INFORMATION_SCHEMA.COLUMNS
        WHERE TABLE_SCHEMA = 'gold' AND TABLE_NAME LIKE 'Agg%'
    """)
    tables = {}
    for table, column in zip(df["TABLE_NAME"], df["COLUMN_NAME"]):
        tables.setdefault(table.lower(), set()).add(column.lower())
    return tables


def has_columns(table, columns):
    return set(columns) <= AGG_COLUMNS.get(table.lower(), set())


def sql_in(column, values):
    items = ",".join(
        str(v) if isinstance(v, int) else "'" + str(v).replace("'", "''") + "'" for v in values
    )
    return f"{column} IN ({items})"


@dataclass(frozen=True)
class Filters:
    year: tuple | None = None
    month: tuple | None = None
    use_chip: tuple | None = None
    card_type: tuple | None = None
    fraud_status: tuple | None = None

    @property
    def active(self):
        return [c for c in FILTER_COLS if getattr(self, c) is not None]

    @property
    def quarter(self):
        if not self.month:
            return None
        return tuple(sorted({((m - 1) // 3) + 1 for m in self.month}))

    def apply(self, df):
        for col in self.active:
            df = df[df[col].isin(getattr(self, col))]
        return df

    def apply_snapshot(self, df):
        if self.year is not None and "year" in df.columns:
            df = df[df["year"].isin(self.year)]
        if self.quarter is not None and "quarter" in df.columns:
            df = df[df["quarter"].isin(self.quarter)]
        elif self.month is not None and "month" in df.columns:
            df = df[df["month"].isin(self.month)]
        for col in ("use_chip", "card_type", "fraud_status"):
            vals = getattr(self, col)
            if vals is not None and col in df.columns:
                df = df[df[col].isin(vals)]
        return df

    def agg_where(self):
        conds = [sql_in(f"[{c}]", getattr(self, c)) for c in self.active]
        return " AND ".join(conds) or "1=1"

    def fact_where(self):
        conds = []
        dates = [sql_in(f"[{c}]", getattr(self, c)) for c in ("year", "month") if getattr(self, c)]
        if dates:
            conds.append(f"f.date_key IN (SELECT date_key FROM gold.Dim_Date WHERE {' AND '.join(dates)})")
        if self.card_type:
            conds.append(f"f.card_key IN (SELECT card_key FROM gold.Dim_Card WHERE {sql_in('card_type', self.card_type)})")
        conds += [sql_in(f"f.{c}", getattr(self, c)) for c in ("use_chip", "fraud_status") if getattr(self, c)]
        return " AND ".join(conds) or "1=1"


def load_cube() -> pd.DataFrame:
    if DATA_MODE == "snapshot":
        return load_snap("snap_cube")
    if has_columns("Agg_Time_Channel_Card", FILTER_COLS + CUBE_METRICS):
        return run_query("SELECT * FROM gold.Agg_Time_Channel_Card WITH (NOLOCK)")
    return run_query("""
        SELECT
            d.[year], d.[month], f.use_chip, c.card_type, f.fraud_status,
            COUNT(*) AS tx_count,
            SUM(f.amount) AS net_volume,
            SUM(CASE WHEN f.amount > 0 THEN f.amount ELSE 0 END) AS gross_sales,
            SUM(CASE WHEN f.amount < 0 THEN f.amount ELSE 0 END) AS total_refunds,
            SUM(CASE WHEN f.is_refund = 0 THEN f.amount ELSE 0 END) AS purchase_sum,
            SUM(CASE WHEN f.is_refund = 0 THEN 1 ELSE 0 END) AS purchase_count,
            SUM(CASE WHEN f.is_refund = 1 THEN 1 ELSE 0 END) AS refund_count,
            SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) AS fraud_cases,
            SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END) AS labeled_count,
            SUM(CASE WHEN f.is_fraud = 1 THEN f.amount ELSE 0 END) AS fraud_loss,
            SUM(CASE WHEN f.is_fraud = 0 THEN f.amount ELSE 0 END) AS legit_amt_sum,
            SUM(CASE WHEN f.is_fraud = 0 THEN 1 ELSE 0 END) AS legit_count
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
        JOIN gold.Dim_Card c WITH (NOLOCK) ON f.card_key = c.card_key
        GROUP BY d.[year], d.[month], f.use_chip, c.card_type, f.fraud_status
    """)


def load_customers(filters: Filters) -> pd.DataFrame:
    if DATA_MODE == "snapshot":
        base = load_snap("snap_customers_base")
        if not filters.active:
            return base
        act = filters.apply_snapshot(load_snap("snap_customer_activity"))
        if act.empty:
            return base.iloc[0:0].copy()
        agg = act.groupby("customer_key", as_index=False)[["tx_count", "total_spend", "purchase_sum", "purchase_count"]].sum()
        agg["avg_spend"] = np.where(agg["purchase_count"] > 0, agg["purchase_sum"] / agg["purchase_count"], 0.0)
        df = base[CUSTOMER_ATTRS].merge(agg[["customer_key"] + CUSTOMER_METRICS], on="customer_key", how="inner")
        df[CUSTOMER_METRICS] = df[CUSTOMER_METRICS].apply(pd.to_numeric).fillna(0)
        return df

    if not filters.active and has_columns("Agg_Customer_Profile", CUSTOMER_ATTRS + CUSTOMER_METRICS):
        return run_query("SELECT * FROM gold.Agg_Customer_Profile WITH (NOLOCK)")

    attrs = run_query(f"SELECT {', '.join(CUSTOMER_ATTRS)} FROM gold.Dim_Customer WITH (NOLOCK)")
    activity = run_query(f"""
        SELECT f.customer_key,
            COUNT(*) AS tx_count,
            SUM(f.amount) AS total_spend,
            AVG(CASE WHEN f.is_refund = 0 THEN f.amount END) AS avg_spend
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        WHERE {filters.fact_where()}
        GROUP BY f.customer_key
    """)
    df = attrs.merge(activity, on="customer_key", how="inner" if filters.active else "left")
    df[CUSTOMER_METRICS] = df[CUSTOMER_METRICS].apply(pd.to_numeric).fillna(0)
    return df


def add_segments(df: pd.DataFrame, segments: pd.DataFrame | None) -> pd.DataFrame:
    if segments is None or "client_id" not in df.columns or not {"client_id", "segment_name"} <= set(segments.columns):
        return df
    lookup = segments[["client_id", "segment_name"]].copy()
    lookup["client_id"] = lookup["client_id"].astype(str).str.strip()
    lookup = lookup.drop_duplicates("client_id")
    out = df.drop(columns="segment_name", errors="ignore").copy()
    out["client_id"] = out["client_id"].astype(str).str.strip()
    out = out.merge(lookup, on="client_id", how="left")
    out["segment_name"] = out["segment_name"].fillna("Unassigned")
    return out


# ==========================================
# 4. ML Artifacts (Local Folder & 03_Data_Mining Fallbacks)
# ==========================================
OUTPUT_DIR = BASE_DIR / "outputs"
DM_OUTPUT_DIR = BASE_DIR.parent / "03_Data_Mining" / "outputs"
ARTIFACTS = {
    "metrics": ("metrics.json", None),
    "importance": ("permutation_importance.csv", {"feature", "importance_mean"}),
    "rules": ("association_rules_fraud.csv",
              {"antecedent", "support", "confidence", "lift", "train_n", "test_fraud_covered"}),
    "thresholds": ("threshold_cost_table.csv",
                   {"threshold", "precision", "recall", "f1", "alerts_per_10k", "tp", "fp"}),
    "segments": ("customer_segments_complete_2000.csv", {"client_id", "segment_name"}),
}


def find_file(filename):
    search_dirs = [OUTPUT_DIR, BASE_DIR, DM_OUTPUT_DIR]
    for folder in search_dirs:
        candidate = folder / filename
        if candidate.is_file():
            return candidate
    for folder in (OUTPUT_DIR, DM_OUTPUT_DIR):
        if folder.is_dir():
            match = next(iter(sorted(folder.rglob(filename))), None)
            if match is not None:
                return match
    return None


@st.cache_data(ttl=3600, show_spinner=False)
def load_artifacts():
    loaded, problems = {}, []
    for key, (filename, required) in ARTIFACTS.items():
        path = find_file(filename)
        if path is None:
            problems.append(f"`{filename}` not found")
            continue
        try:
            if required is None:
                loaded[key] = json.loads(path.read_text(encoding="utf-8"))
            else:
                df = pd.read_csv(path)
                missing = required - set(df.columns)
                if missing:
                    problems.append(f"`{filename}` lacks columns: {', '.join(sorted(missing))}")
                elif df.empty:
                    problems.append(f"`{filename}` is empty")
                else:
                    loaded[key] = df
        except (OSError, ValueError) as exc:
            problems.append(f"`{filename}` could not be read: {exc}")
    return loaded, problems


@st.cache_resource(show_spinner=False)
def load_fraud_model():
    path = find_file("fraud_model_final.joblib")
    if path is None:
        return None, None, "`fraud_model_final.joblib` not found"
    try:
        bundle = joblib.load(path)
    except Exception as exc:
        return None, None, f"model failed to load ({type(exc).__name__}: {exc})"
    model = bundle.get("model") if isinstance(bundle, dict) else bundle
    isotonic = bundle.get("isotonic") if isinstance(bundle, dict) else None
    if not hasattr(model, "predict_proba"):
        return None, None, "model file has no object with predict_proba"
    return model, isotonic, None


# ==========================================
# 5. Navigation & Global Slicers
# ==========================================
PAGES = {
    "01 | Executive Overview": "Consolidated Transaction Volume, Channel Migration & Net Cash Flow",
    "02 | Fraud & Risk Intelligence": "Anomaly Exposure, High-Risk MCCs & Temporal Attack Vectors",
    "03 | Customers & Segments": "K-Means Portfolio Segmentation, Credit Tiering & Spend Capacity",
    "04 | Geo & Merchant Footprint": "US State Distribution, Cardholder Density & Merchant Concentration",
    "05 | ML Models & Decision Lab": "Temporal Validation Metrics, Association Rules & Live Scoring",
}
QUARTERS = {
    "Full Year (Jan–Dec)": None,
    "Q1 (Jan – Mar)": (1, 2, 3),
    "Q2 (Apr – Jun)": (4, 5, 6),
    "Q3 (Jul – Sep)": (7, 8, 9),
    "Q4 (Oct – Dec)": (10, 11, 12),
}
CHANNELS = ["All Channels", "Swipe Transaction", "Chip Transaction", "Online Transaction"]
CARD_TYPES = ["All Card Types", "Debit", "Credit", "Debit (Prepaid)"]
STATUSES = ["All", "Legit", "Fraud", "Unlabeled"]


def database_error(exc):
    st.error(
        f"**Could not query FinancialDW.** Check that SQL Server (`{SQL_SERVER}`) is running "
        "(or set `BIDM_SQL_SERVER`), ODBC Driver 17 is installed, and your Windows account can read `gold`."
    )
    st.code(str(exc))
    st.stop()


DATA_MODE = detect_data_source()
if DATA_MODE == "error":
    database_error(
        f"SQL Server ({SQL_SERVER}) is unreachable and no fallback snapshots were found in {CACHE_DIR}."
    )

try:
    AGG_COLUMNS = agg_columns()
    cube = load_cube()
except Exception as exc:
    database_error(exc)
if cube.empty:
    st.warning("The warehouse returned no transactions.")
    st.stop()
years_list = sorted(int(y) for y in cube["year"].unique())

st.sidebar.markdown("<hr style='border-color:rgba(255,255,255,0.08); margin:10px 0;'>", unsafe_allow_html=True)
page = st.sidebar.radio("ANALYTICS VIEWS", list(PAGES))
st.sidebar.markdown("<hr style='border-color:rgba(255,255,255,0.08); margin:12px 0;'>", unsafe_allow_html=True)
st.sidebar.markdown("<p style='font-size:0.72rem; font-weight:700; letter-spacing:1px; color:#9CA3AF !important;'>GLOBAL SLICERS</p>", unsafe_allow_html=True)

SLICER_DEFAULTS = {
    "f_years": years_list,
    "f_quarter": next(iter(QUARTERS)),
    "f_channel": CHANNELS[0],
    "f_card": CARD_TYPES[0],
    "f_status": STATUSES[0],
}
for _key, _value in SLICER_DEFAULTS.items():
    st.session_state.setdefault(_key, _value)


def reset_filters():
    st.session_state.update(SLICER_DEFAULTS)


years = st.sidebar.multiselect("Fiscal Years", years_list, key="f_years", placeholder="Select years")
quarter = st.sidebar.selectbox("Quarter", list(QUARTERS), key="f_quarter")
channel = st.sidebar.selectbox("Payment Channel", CHANNELS, key="f_channel")
card = st.sidebar.selectbox("Card Type", CARD_TYPES, key="f_card")
status = st.sidebar.selectbox("Audit Status", STATUSES, key="f_status")
st.sidebar.button("Reset All Filters", on_click=reset_filters, use_container_width=True)

if not years:
    st.warning("Select at least one fiscal year, or press **Reset All Filters**.")
    st.stop()

FILTERS = Filters(
    year=None if len(years) == len(years_list) else tuple(sorted(years)),
    month=QUARTERS[quarter],
    use_chip=None if channel == CHANNELS[0] else (channel,),
    card_type=None if card == CARD_TYPES[0] else (card,),
    fraud_status=None if status == STATUSES[0] else (status,),
)
df_filtered = FILTERS.apply(cube)


# ==========================================
# 6. Top Header Bar
# ==========================================
def ledger_range(df):
    periods = df["year"].astype(int) * 100 + df["month"].astype(int)
    first, last = (pd.Timestamp(year=p // 100, month=p % 100, day=1) for p in (periods.min(), periods.max()))
    return f"{first:%b %Y} – {last:%b %Y}"


conn_badge_style = (
    "background:rgba(63,76,224,0.18); border:1px solid rgba(88,105,230,0.45); color:#818CF8;"
    if IS_DARK else
    f"background:#EEF2FF; border:1px solid #C7D2FE; color:{PALETTE['primary']};"
)

status_label = "● FinancialDW Live" if DATA_MODE == "live" else "● Cloud Snapshot Mode"
st.markdown(
    f'<div style="background:{PALETTE["card"]}; border:1px solid {PALETTE["border"]}; border-radius:12px; padding:14px 22px; margin-bottom:16px; display:flex; flex-wrap:wrap; gap:10px; align-items:center; justify-content:space-between; box-shadow:{CARD_SHADOW};">'
    f'<div style="display:flex; align-items:center; gap:14px;">{get_ftip_svg(38, 40, dark_surface=IS_DARK, is_dark_theme=IS_DARK)}<div>'
    f'<div style="font-size:1.22rem; font-weight:800; color:{PALETTE["text"]}; letter-spacing:-0.3px;">{page.split("|")[1].strip()}</div>'
    f'<div style="font-size:0.8rem; color:{PALETTE["muted"]}; margin-top:2px;">{PAGES[page]}</div>'
    f'</div></div>'
    f'<div style="display:flex; align-items:center; gap:10px;">'
    f'<span class="header-badge" style="background:{PALETTE["bg"]}; border:1px solid {PALETTE["border"]}; color:{PALETTE["muted"]};">Ledger: {ledger_range(cube)}</span>'
    f'<span class="header-badge" style="{conn_badge_style}">{status_label}</span>'
    f'</div></div>',
    unsafe_allow_html=True,
)


# ==========================================
# PAGE 01: Executive Overview
# ==========================================
def render_page_01(df_sub):
    total = df_sub[CUBE_METRICS].sum()
    months = df_sub[["year", "month"]].drop_duplicates().shape[0]
    avg_purchase = ratio(total["purchase_sum"], total["purchase_count"])
    fraud_rate = ratio(total["fraud_cases"] * 100.0, total["labeled_count"])
    refund_rate = ratio(total["refund_count"] * 100.0, total["tx_count"])

    render_kpis([
        ("VOLUME", "primary", compact(total["tx_count"]), "Transactions", f"{months} months in selection"),
        ("NET", "success", compact(total["net_volume"], "$"), "Net Volume", "After refund deductions"),
        ("TICKET", "secondary", show(avg_purchase, "${:,.2f}"), "Avg Ticket", f"{compact(total['purchase_count'])} purchases"),
        ("FRAUD", "danger", show(fraud_rate, "{:.2f}%"), "Fraud Rate", f"{total['fraud_cases']:,.0f} labeled cases"),
        ("REFUND", "warning", show(refund_rate, "{:.2f}%"), "Refund Rate", f"{total['refund_count']:,.0f} negative entries"),
    ])

    col_left, col_right = st.columns([2.1, 1])
    with col_left:
        trend = df_sub.groupby(["year", "month"], as_index=False)[["net_volume", "tx_count"]].sum()
        period = pd.to_datetime(dict(year=trend["year"].astype(int), month=trend["month"].astype(int), day=1))
        labels = period.dt.strftime("%b %Y")
        mode = "lines+markers" if len(trend) <= 24 else "lines"
        fig = make_subplots(specs=[[{"secondary_y": True}]])
        fig.add_trace(go.Scatter(
            x=labels, y=trend["net_volume"], name="Net Volume ($)", mode=mode,
            fill="tozeroy", line=dict(color=PALETTE["primary"], width=2.2),
            fillcolor="rgba(63,76,224,0.16)" if IS_DARK else "rgba(69,73,232,0.09)",
            hovertemplate="$%{y:,.0f}"
        ), secondary_y=False)
        fig.add_trace(go.Scatter(
            x=labels, y=trend["tx_count"], name="Transaction Count", mode=mode,
            line=dict(color=PALETTE["tint_soft"] if IS_DARK else PALETTE["navy"], width=1.9, dash="dot"),
            hovertemplate="%{y:,.0f}"
        ), secondary_y=True)
        fig = style_chart(fig)
        fig.update_layout(title_text="Monthly Net Volume vs. Transaction Count", hovermode="x unified")
        fig.update_xaxes(type="category", nticks=12)
        fig.update_yaxes(title_text="Net Volume ($)", tickprefix="$", tickformat="~s", rangemode="tozero", secondary_y=False)
        fig.update_yaxes(title_text="Transactions", tickformat="~s", rangemode="tozero", showgrid=False,
                         tickmode="auto", secondary_y=True)
        chart("trend", fig)

    with col_right:
        by_card = df_sub.groupby("card_type", as_index=False)["net_volume"].sum()
        fig = px.pie(by_card, names="card_type", values="net_volume", hole=0.62, title="Volume Share by Card Type",
                     color_discrete_sequence=[PALETTE["primary"], PALETTE["secondary"], PALETTE["tint_soft"]])
        fig.update_traces(textinfo="percent", textfont=dict(color="#FFFFFF"),
                          hovertemplate="%{label}<br>$%{value:,.0f}<extra></extra>")
        chart("card_share", style_chart(fig))

    left, right = st.columns([1.4, 1])
    with left:
        shift = df_sub.groupby(["year", "use_chip"], as_index=False)["tx_count"].sum()
        fig = px.bar(shift, x="year", y="tx_count", color="use_chip", barmode="stack",
                     title="Payment Channel Mix by Year", color_discrete_map=CHANNEL_COLORS,
                     labels={"year": "Year", "tx_count": "Transactions", "use_chip": "Channel"})
        fig = style_chart(fig)
        fig.update_xaxes(type="category", categoryorder="category ascending")
        fig.update_yaxes(tickformat="~s")
        chart("channel_mix", fig)

    with right:
        gross, refunds, net = total["gross_sales"], total["total_refunds"], total["net_volume"]
        fig = go.Figure(go.Waterfall(
            measure=["relative", "relative", "total"],
            x=["Gross Purchases", "Refunds", "Net Volume"],
            y=[gross, refunds, net],
            text=[compact(v, "$") for v in (gross, refunds, net)],
            textposition="outside", cliponaxis=False,
            textfont=dict(color=PALETTE["text"]),
            connector=dict(line=dict(color=PALETTE["border"])),
            hovertemplate="%{x}: %{text}<extra></extra>",
            increasing={"marker": {"color": PALETTE["primary"]}},
            decreasing={"marker": {"color": PALETTE["warning"]}},
            totals={"marker": {"color": PALETTE["secondary"] if IS_DARK else PALETTE["navy"]}},
        ))
        fig = style_chart(fig, show_legend=False)
        fig.update_layout(title_text="Gross Sales to Net Volume")
        fig.update_yaxes(tickprefix="$", tickformat="~s", range=[min(0, net * 1.15), max(gross, 1) * 1.15])
        chart("waterfall", fig)


# ==========================================
# PAGE 02: Fraud & Risk Intelligence
# ==========================================
def fraud_by_category():
    if DATA_MODE == "snapshot":
        df = FILTERS.apply_snapshot(load_snap("snap_mcc"))
        if df.empty:
            return pd.DataFrame(columns=["mcc_description", "fraud_rate"])
        grp = df.groupby("mcc_description", as_index=False)[["tx_count", "fraud_cases", "labeled_count"]].sum()
        grp = grp[grp["tx_count"] > 500].copy()
        grp["fraud_rate"] = np.where(grp["labeled_count"] > 0, grp["fraud_cases"] * 100.0 / grp["labeled_count"], np.nan)
        return grp.dropna(subset=["fraud_rate"]).nlargest(10, "fraud_rate")[["mcc_description", "fraud_rate"]]
    where_cols = FILTERS.active
    if has_columns("Agg_Geo_Merchant", where_cols + ["mcc_description", "tx_count", "fraud_cases", "labeled_count"]):
        return run_query(f"""
            SELECT TOP 10 mcc_description,
                SUM(fraud_cases) * 100.0 / NULLIF(SUM(labeled_count), 0) AS fraud_rate
            FROM gold.Agg_Geo_Merchant WITH (NOLOCK)
            WHERE {FILTERS.agg_where()}
            GROUP BY mcc_description
            HAVING SUM(tx_count) > 500
            ORDER BY fraud_rate DESC
        """)
    return run_query(f"""
        SELECT TOP 10 m.mcc_description,
            SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 /
                NULLIF(SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END), 0) AS fraud_rate
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Merchant m WITH (NOLOCK) ON f.merchant_key = m.merchant_key
        WHERE {FILTERS.fact_where()}
        GROUP BY m.mcc_description
        HAVING COUNT(*) > 500
        ORDER BY fraud_rate DESC
    """)


def fraud_heatmap():
    if DATA_MODE == "snapshot":
        df = FILTERS.apply_snapshot(load_snap("snap_heatmap"))
        if df.empty:
            return pd.DataFrame(columns=["day_of_week", "transaction_hour", "fraud_rate"])
        grp = df.groupby(["day_of_week", "transaction_hour"], as_index=False)[["fraud_cases", "labeled_count"]].sum()
        grp["fraud_rate"] = np.where(grp["labeled_count"] > 0, grp["fraud_cases"] * 100.0 / grp["labeled_count"], np.nan)
        return grp[["day_of_week", "transaction_hour", "fraud_rate"]]
    if has_columns("Agg_Fraud_Heatmap", FILTERS.active + ["day_of_week", "transaction_hour", "fraud_cases", "labeled_count"]):
        return run_query(f"""
            SELECT day_of_week, transaction_hour,
                SUM(fraud_cases) * 100.0 / NULLIF(SUM(labeled_count), 0) AS fraud_rate
            FROM gold.Agg_Fraud_Heatmap WITH (NOLOCK)
            WHERE {FILTERS.agg_where()}
            GROUP BY day_of_week, transaction_hour
        """)
    return run_query(f"""
        SELECT d.day_of_week, f.transaction_hour,
            SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 /
                NULLIF(SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END), 0) AS fraud_rate
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Date d WITH (NOLOCK) ON f.date_key = d.date_key
        WHERE {FILTERS.fact_where()}
        GROUP BY d.day_of_week, f.transaction_hour
    """)


def fraud_errors():
    if DATA_MODE == "snapshot":
        df = FILTERS.apply_snapshot(load_snap("snap_errors"))
        if df.empty:
            return pd.DataFrame(columns=["errors", "error_count"])
        return df.groupby("errors", as_index=False)["error_count"].sum().nlargest(8, "error_count")
    return run_query(f"""
        SELECT TOP 8 f.errors, COUNT(*) AS error_count
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        WHERE f.errors <> 'No Error' AND f.errors IS NOT NULL AND f.errors <> ''
          AND {FILTERS.fact_where()}
        GROUP BY f.errors
        ORDER BY error_count DESC
    """)


def fraud_audit():
    if DATA_MODE == "snapshot":
        cols = ["Transaction ID", "Amount", "Channel", "Hour", "Error Flag", "Merchant Category"]
        if FILTERS.fraud_status and "Fraud" not in FILTERS.fraud_status:
            return pd.DataFrame(columns=cols)
        df = FILTERS.apply_snapshot(load_snap("snap_audit_top"))
        if df.empty:
            return pd.DataFrame(columns=cols)
        top = df.nlargest(20, "amount")[
            ["transaction_id", "amount", "use_chip", "transaction_hour", "errors", "mcc_description"]
        ].copy()
        top.columns = cols
        return top
    return run_query(f"""
        SELECT TOP 20 f.transaction_id AS [Transaction ID], f.amount AS [Amount], f.use_chip AS [Channel],
               f.transaction_hour AS [Hour], f.errors AS [Error Flag], m.mcc_description AS [Merchant Category]
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Merchant m WITH (NOLOCK) ON f.merchant_key = m.merchant_key
        WHERE f.is_fraud = 1 AND {FILTERS.fact_where()}
        ORDER BY f.amount DESC
    """)


def weekday_key(day):
    order = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
    if isinstance(day, str):
        return order.index(day[:3].lower()) if day[:3].lower() in order else len(order)
    return day


def render_page_02(df_sub):
    total = df_sub[CUBE_METRICS].sum()
    fraud_rate = ratio(total["fraud_cases"] * 100.0, total["labeled_count"])
    avg_fraud = ratio(total["fraud_loss"], total["fraud_cases"])
    avg_legit = ratio(total["legit_amt_sum"], total["legit_count"])
    multiple = ratio(avg_fraud, avg_legit) if pd.notna(avg_legit) else np.nan

    render_kpis([
        ("CASES", "danger", f"{total['fraud_cases']:,.0f}", "Confirmed Fraud", show(fraud_rate, "{:.2f}% of labeled transactions")),
        ("EXPOSURE", "danger", compact(total["fraud_loss"], "$"), "Fraud Exposure", "Net confirmed fraud amount"),
        ("SEVERITY", "warning", show(avg_fraud, "${:,.2f}"), "Avg Fraud Ticket", show(multiple, "{:.2f}x the legit mean")),
        ("BASELINE", "primary", show(avg_legit, "${:,.2f}"), "Avg Legit Ticket", f"{compact(total['legit_count'])} labeled-legit transactions"),
    ])
    if FILTERS.fraud_status:
        st.info(
            f"Audit Status is **{status}**, so fraud rates below are 100% (Fraud), 0% (Legit) or undefined "
            "(Unlabeled) by definition. Choose **All** to compare risk."
        )

    c1, c2 = st.columns(2)
    with c1:
        by_channel = df_sub.groupby(["use_chip", "card_type"], as_index=False)[["fraud_cases", "labeled_count"]].sum()
        by_channel["fraud_rate"] = by_channel["fraud_cases"] * 100.0 / by_channel["labeled_count"].replace(0, np.nan)
        if by_channel["fraud_rate"].notna().any():
            bar_colors = [PALETTE["tint_soft"], PALETTE["primary"], PALETTE["secondary"]] if IS_DARK else [PALETTE["navy"], PALETTE["primary"], PALETTE["secondary"]]
            fig = px.bar(
                by_channel, x="use_chip", y="fraud_rate", color="card_type", barmode="group",
                title="Fraud Rate by Channel & Card Type",
                labels={"use_chip": "Payment Channel", "fraud_rate": "Fraud Rate", "card_type": "Card Type"},
                color_discrete_sequence=bar_colors,
            )
            fig = style_chart(fig)
            fig.update_yaxes(ticksuffix="%")
            fig.update_traces(hovertemplate="%{x}<br>%{y:.2f}%")
            chart("fraud_channel", fig)
        else:
            empty_card("fraud_channel", "Fraud Rate by Channel & Card Type", "No labeled transactions in this selection.")

    with c2:
        df_mcc = fraud_by_category().dropna(subset=["fraud_rate"])
        if df_mcc.empty:
            empty_card(
                "fraud_mcc", "Highest-Risk Merchant Categories",
                "No category has more than 500 transactions with a labeled fraud rate here. Widen the filters.",
            )
        else:
            df_mcc["fraud_rate"] = df_mcc["fraud_rate"].astype(float)
            fig = px.bar(
                df_mcc, x="fraud_rate", y="mcc_description", orientation="h",
                title="Top 10 High-Risk Merchant Categories",
                labels={"fraud_rate": "Fraud Rate", "mcc_description": ""},
                color="fraud_rate", color_continuous_scale=[PALETTE["secondary"], PALETTE["danger"]],
            )
            fig = style_chart(fig, show_legend=False)
            fig.update_layout(coloraxis_showscale=False)
            fig.update_yaxes(categoryorder="total ascending")
            fig.update_xaxes(ticksuffix="%")
            fig.update_traces(hovertemplate="%{y}<br>%{x:.2f}%<extra></extra>")
            shorten_ticks(fig, df_mcc["mcc_description"])
            chart("fraud_mcc", fig)

    c3, c4 = st.columns([1.2, 1])
    with c3:
        heat = fraud_heatmap()
        if heat.empty or heat["fraud_rate"].isna().all():
            empty_card("heatmap", "Fraud Intensity: Day vs. Hour", "No labeled transactions in this selection.")
        else:
            heat["fraud_rate"] = heat["fraud_rate"].astype(float)
            pivot = heat.pivot(index="day_of_week", columns="transaction_hour", values="fraud_rate")
            pivot = pivot.reindex(index=sorted(pivot.index, key=weekday_key), columns=range(24))
            hm_low = "#161B26" if IS_DARK else "#F8FAFC"
            fig = px.imshow(
                pivot, title="Fraud Intensity: Day of Week vs. Hour", aspect="auto",
                labels=dict(x="Hour of Day", y="", color="Fraud %"),
                color_continuous_scale=[hm_low, PALETTE["secondary"], PALETTE["danger"]],
            )
            fig = style_chart(fig, show_legend=False)
            fig.update_coloraxes(colorbar=dict(ticksuffix="%", thickness=12, title_text="",
                                               tickfont=dict(color=PALETTE["muted"])))
            fig.update_traces(hovertemplate="%{y}, %{x}:00<br>%{z:.2f}%<extra></extra>")
            chart("heatmap", fig)

    with c4:
        errors = fraud_errors()
        if errors.empty:
            empty_card("errors", "Top Decline & Error Reasons", "No errors in this selection.")
        else:
            fig = px.bar(
                errors, x="error_count", y="errors", orientation="h", title="Top Decline & Error Reasons",
                labels={"error_count": "Transactions", "errors": ""},
                color_discrete_sequence=[PALETTE["secondary"] if IS_DARK else PALETTE["slate"]],
            )
            fig = style_chart(fig, show_legend=False)
            fig.update_yaxes(categoryorder="total ascending")
            fig.update_xaxes(tickformat="~s")
            fig.update_traces(hovertemplate="%{y}<br>%{x:,.0f}<extra></extra>")
            shorten_ticks(fig, errors["errors"], width=28)
            chart("errors", fig)

    st.markdown("<div class='section-header'>High-Severity Fraudulent Transactions Audit Log</div>", unsafe_allow_html=True)
    audit = fraud_audit()
    if audit.empty:
        st.info("No confirmed fraud transactions in this selection.")
    else:
        st.dataframe(audit, use_container_width=True, hide_index=True, column_config={
            "Transaction ID": st.column_config.NumberColumn(format="%d"),
            "Amount": st.column_config.NumberColumn("Amount ($)", format="dollar"),
        })


# ==========================================
# PAGE 03: Customers & Segments
# ==========================================
SCORE_LABELS = ["Poor (<580)", "Fair (580–669)", "Good (670–739)", "Very Good (740–799)", "Excellent (800+)"]


def render_page_03(df_c):
    df_c = df_c.copy()
    df_c["score_band"] = pd.cut(
        df_c["credit_score"], bins=[0, 580, 670, 740, 800, np.inf],
        labels=SCORE_LABELS, right=False,
    )
    has_segments = "segment_name" in df_c.columns and (df_c["segment_name"] != "Unassigned").any()
    color_col = "segment_name" if has_segments else "score_band"

    c1, c2 = st.columns(2)
    with c1:
        df_c["debt_size"] = df_c["total_debt"].fillna(0).clip(lower=0)
        scatter_colors = (
            [PALETTE["primary"], PALETTE["secondary"], PALETTE["success"], PALETTE["warning"], "#818CF8", "#38BDF8"]
            if IS_DARK else
            [PALETTE["navy"], PALETTE["primary"], PALETTE["secondary"], PALETTE["success"], PALETTE["slate"], PALETTE["tint_soft"]]
        )
        fig = px.scatter(
            df_c, x="yearly_income", y="total_spend", color=color_col,
            size="debt_size" if df_c["debt_size"].max() > 0 else None,
            hover_data={"current_age": True, "credit_score": True, "tx_count": ":,.0f",
                        "total_debt": ":$,.0f", "debt_size": False},
            title="Annual Income vs. Spend in Selection",
            category_orders={"score_band": SCORE_LABELS},
            labels={"yearly_income": "Annual Income", "total_spend": "Spend", color_col: "",
                    "current_age": "Age", "credit_score": "Credit score", "tx_count": "Transactions",
                    "total_debt": "Total debt"},
            color_discrete_sequence=scatter_colors,
        )
        fig.update_traces(marker=dict(opacity=0.82, line=dict(width=0.6, color=PALETTE["card"])))
        fig = style_chart(fig, height=450)
        fig.update_xaxes(tickprefix="$", tickformat="~s")
        fig.update_yaxes(tickprefix="$", tickformat="~s")
        chart("income_spend", fig)

    with c2:
        fig = px.box(
            df_c.dropna(subset=["score_band"]), x="score_band", y="avg_spend", color="score_band",
            category_orders={"score_band": SCORE_LABELS},
            title="Avg Purchase Ticket by Credit Score Tier",
            labels={"score_band": "Credit Score Tier", "avg_spend": "Avg Purchase Ticket"},
            color_discrete_sequence=MONO_SCALE,
        )
        fig = style_chart(fig, height=450, show_legend=False)
        fig.update_yaxes(tickprefix="$")
        chart("score_box", fig)

    if has_segments:
        st.markdown(
            f"<div class='section-header'>Behavioral Segment Profiles (N = {len(df_c):,} cardholders)</div>",
            unsafe_allow_html=True,
        )
        summary = df_c.groupby("segment_name", as_index=False).agg(
            Cardholders=("customer_key", "count"), Age=("current_age", "mean"),
            Income=("yearly_income", "mean"), Debt=("total_debt", "mean"),
            Score=("credit_score", "mean"), Tx=("tx_count", "mean"), Spend=("total_spend", "mean"),
        )
        money = st.column_config.NumberColumn
        st.dataframe(summary, use_container_width=True, hide_index=True, column_config={
            "segment_name": "Segment",
            "Cardholders": money(format="localized"),
            "Age": money("Avg Age", format="%.1f"),
            "Income": money("Avg Annual Income", format="dollar"),
            "Debt": money("Avg Total Debt", format="dollar"),
            "Score": money("Avg Credit Score", format="%.0f"),
            "Tx": money("Avg Tx Count", format="%.0f"),
            "Spend": money("Avg Spend", format="dollar"),
        })

    c3, c4 = st.columns(2)
    with c3:
        if DATA_MODE == "snapshot":
            age_df = FILTERS.apply_snapshot(load_snap("snap_age_channel"))
            by_age = (
                age_df.groupby(["age_group", "use_chip"], as_index=False)["tx_count"]
                .sum()
                .sort_values("age_group")
            )
        else:
            by_age = run_query(f"""
                SELECT cu.age_group, f.use_chip, COUNT(*) AS tx_count
                FROM gold.Fact_Transactions f WITH (NOLOCK)
                JOIN gold.Dim_Customer cu WITH (NOLOCK) ON f.customer_key = cu.customer_key
                WHERE {FILTERS.fact_where()}
                GROUP BY cu.age_group, f.use_chip
                ORDER BY cu.age_group
            """)
        if by_age.empty:
            empty_card("age_channel", "Channel Adoption by Age Cohort", "No transactions match this selection.")
        else:
            fig = px.bar(
                by_age, x="age_group", y="tx_count", color="use_chip", barmode="group",
                title="Channel Adoption by Age Cohort", color_discrete_map=CHANNEL_COLORS,
                labels={"age_group": "Age Cohort", "tx_count": "Transactions", "use_chip": ""},
            )
            fig = style_chart(fig)
            fig.update_yaxes(tickformat="~s")
            chart("age_channel", fig)

    with c4:
        if DATA_MODE == "snapshot":
            cards_dim = load_snap("snap_cards_dim")
            if FILTERS.card_type:
                cards_dim = cards_dim[cards_dim["card_type"].isin(FILTERS.card_type)]
            if set(FILTERS.active) - {"card_type"}:
                usage = FILTERS.apply_snapshot(load_snap("snap_card_usage"))
                cards_dim = cards_dim[cards_dim["card_key"].isin(usage["card_key"].unique())]
            cards = (
                cards_dim.groupby(["card_type", "has_chip"], as_index=False)
                .size()
                .rename(columns={"size": "card_count"})
            )
        else:
            conds = [sql_in("card_type", FILTERS.card_type)] if FILTERS.card_type else []
            if set(FILTERS.active) - {"card_type"}:
                conds.append(f"card_key IN (SELECT f.card_key FROM gold.Fact_Transactions f WHERE {FILTERS.fact_where()})")
            cards = run_query(f"""
                SELECT card_type, has_chip, COUNT(*) AS card_count
                FROM gold.Dim_Card WITH (NOLOCK)
                WHERE {" AND ".join(conds) or "1=1"}
                GROUP BY card_type, has_chip
            """)
        if cards.empty:
            empty_card("chip", "EMV Chip Coverage", "No cards match this selection.")
        else:
            yes = {"1", "true", "yes", "y"}
            cards["chip_status"] = np.where(
                cards["has_chip"].astype(str).str.lower().isin(yes),
                "EMV Chip Enabled", "Magnetic Stripe Only",
            )
            cards = cards.groupby(["card_type", "chip_status"], as_index=False)["card_count"].sum()
            fig = px.bar(
                cards, x="card_type", y="card_count", color="chip_status", barmode="group",
                title=f"EMV Chip Coverage ({cards['card_count'].sum():,.0f} cards)",
                labels={"card_type": "Card Type", "card_count": "Cards", "chip_status": ""},
                color_discrete_map={"EMV Chip Enabled": PALETTE["primary"],
                                    "Magnetic Stripe Only": PALETTE["tint_soft"]},
            )
            chart("chip", style_chart(fig))


# ==========================================
# PAGE 04: Geo & Merchant Footprint
# ==========================================
def geo_queries():
    geo_cols = ["mcc_description", "merchant_state", "merchant_city", "is_online", "tx_count",
                "total_amt", "sales_amt", "fraud_cases", "labeled_count"]
    if has_columns("Agg_Geo_Merchant", FILTERS.active + geo_cols):
        where = FILTERS.agg_where()
        return (
            f"""
            SELECT merchant_state, is_online,
                SUM(tx_count) AS tx_count, SUM(total_amt) AS total_amt,
                SUM(fraud_cases) * 100.0 / NULLIF(SUM(labeled_count), 0) AS fraud_rate
            FROM gold.Agg_Geo_Merchant WITH (NOLOCK)
            WHERE {where}
            GROUP BY merchant_state, is_online
            """,
            f"""
            SELECT TOP 20 mcc_description, SUM(sales_amt) AS total_amt
            FROM gold.Agg_Geo_Merchant WITH (NOLOCK)
            WHERE {where}
            GROUP BY mcc_description
            ORDER BY total_amt DESC
            """,
            f"""
            SELECT TOP 15 merchant_city, merchant_state, SUM(total_amt) AS total_amt
            FROM gold.Agg_Geo_Merchant WITH (NOLOCK)
            WHERE {where} AND is_online = 0 AND merchant_city IS NOT NULL AND merchant_city <> 'ONLINE'
                AND LEN(merchant_state) = 2
            GROUP BY merchant_city, merchant_state
            ORDER BY total_amt DESC
            """,
        )
    where = FILTERS.fact_where()
    return (
        f"""
        SELECT l.merchant_state, l.is_online,
            COUNT(*) AS tx_count, SUM(f.amount) AS total_amt,
            SUM(CASE WHEN f.is_fraud = 1 THEN 1 ELSE 0 END) * 100.0 /
                NULLIF(SUM(CASE WHEN f.is_fraud IS NOT NULL THEN 1 ELSE 0 END), 0) AS fraud_rate
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Location l WITH (NOLOCK) ON f.location_key = l.location_key
        WHERE {where}
        GROUP BY l.merchant_state, l.is_online
        """,
        f"""
        SELECT TOP 20 m.mcc_description, SUM(f.amount) AS total_amt
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Merchant m WITH (NOLOCK) ON f.merchant_key = m.merchant_key
        WHERE {where} AND f.is_refund = 0
        GROUP BY m.mcc_description
        ORDER BY total_amt DESC
        """,
        f"""
        SELECT TOP 15 l.merchant_city, l.merchant_state, SUM(f.amount) AS total_amt
        FROM gold.Fact_Transactions f WITH (NOLOCK)
        JOIN gold.Dim_Location l WITH (NOLOCK) ON f.location_key = l.location_key
        WHERE {where} AND l.is_online = 0 AND l.merchant_city IS NOT NULL AND l.merchant_city <> 'ONLINE'
            AND LEN(l.merchant_state) = 2
        GROUP BY l.merchant_city, l.merchant_state
        ORDER BY total_amt DESC
        """,
    )


def load_geo_data():
    if DATA_MODE == "snapshot":
        geo_raw = FILTERS.apply_snapshot(load_snap("snap_geo_state"))
        if geo_raw.empty:
            df_geo = pd.DataFrame(columns=["merchant_state", "is_online", "tx_count", "total_amt", "fraud_rate"])
        else:
            df_geo = geo_raw.groupby(["merchant_state", "is_online"], as_index=False)[
                ["tx_count", "total_amt", "fraud_cases", "labeled_count"]
            ].sum()
            df_geo["fraud_rate"] = np.where(
                df_geo["labeled_count"] > 0, df_geo["fraud_cases"] * 100.0 / df_geo["labeled_count"], np.nan
            )
            df_geo = df_geo[["merchant_state", "is_online", "tx_count", "total_amt", "fraud_rate"]]

        mcc_raw = FILTERS.apply_snapshot(load_snap("snap_mcc"))
        tree = (
            mcc_raw.groupby("mcc_description", as_index=False)["sales_amt"]
            .sum()
            .rename(columns={"sales_amt": "total_amt"})
            .nlargest(20, "total_amt")
        )

        city_raw = FILTERS.apply_snapshot(load_snap("snap_geo_city"))
        city = (
            city_raw.groupby(["merchant_city", "merchant_state"], as_index=False)["total_amt"]
            .sum()
            .nlargest(15, "total_amt")
        )
        return df_geo, tree, city

    geo_q, tree_q, city_q = geo_queries()
    return run_query(geo_q), run_query(tree_q), run_query(city_q)


def render_page_04(df_c):
    df_geo, tree, city = load_geo_data()
    online = df_geo[df_geo["is_online"] == 1]
    physical = df_geo[(df_geo["is_online"] == 0) & (df_geo["merchant_state"].str.len() == 2)]
    share = ratio(online["total_amt"].sum() * 100.0, df_geo["total_amt"].sum())

    render_kpis([
        ("DIGITAL", "primary", compact(online["tx_count"].sum()), "Online Transactions", "Borderless e-commerce"),
        ("ONLINE $", "success", compact(online["total_amt"].sum(), "$"), "Online Volume", show(share, "{:.1f}% of volume in selection")),
        ("MARKETS", "secondary", f"{physical['merchant_state'].nunique()}", "US States & Territories", "With physical point-of-sale activity"),
    ])

    g1, g2 = st.columns(2)
    with g1:
        if physical.empty:
            empty_card("state_map", "Physical Volume by US State", "No in-store transactions in this selection.")
        else:
            map_scale = [PALETTE["tint_deep"], PALETTE["secondary"], PALETTE["primary"], "#818CF8"] if IS_DARK else [PALETTE["tint_deep"], PALETTE["secondary"], PALETTE["primary"], PALETTE["navy"]]
            fig = px.choropleth(
                physical, locations="merchant_state", locationmode="USA-states", color="total_amt",
                hover_name="merchant_state", scope="usa", title="Physical Volume by US State",
                hover_data={"merchant_state": False, "total_amt": ":$,.0f", "tx_count": ":,.0f", "fraud_rate": ":.2f"},
                labels={"total_amt": "Volume", "tx_count": "Transactions", "fraud_rate": "Fraud %"},
                color_continuous_scale=map_scale,
            )
            fig = style_geo_map(style_chart(fig, show_legend=False))
            fig.update_coloraxes(colorbar=dict(tickprefix="$", tickformat="~s", thickness=12, title_text="",
                                               tickfont=dict(color=PALETTE["muted"])))
            chart("state_map", fig)

    with g2:
        points = df_c.dropna(subset=["latitude", "longitude"])
        holder_scale = [PALETTE["secondary"], PALETTE["primary"], "#818CF8"] if IS_DARK else [PALETTE["tint_soft"], PALETTE["primary"], PALETTE["navy"]]
        fig = px.scatter_geo(
            points, lat="latitude", lon="longitude", color="yearly_income", scope="usa",
            title=f"Cardholder Locations ({len(points):,} active)",
            hover_data={"credit_score": True, "total_debt": ":$,.0f", "latitude": False, "longitude": False},
            labels={"yearly_income": "Income", "credit_score": "Credit score", "total_debt": "Total debt"},
            color_continuous_scale=holder_scale,
        )
        fig = style_geo_map(style_chart(fig, show_legend=False))
        fig.update_coloraxes(colorbar=dict(tickprefix="$", tickformat="~s", thickness=12, title_text="Income",
                                           tickfont=dict(color=PALETTE["muted"]), title_font=dict(color=PALETTE["muted"])))
        chart("holder_map", fig)

    g3, g4 = st.columns([1.2, 1])
    with g3:
        tree = tree[tree["total_amt"].astype(float) > 0]
        if tree.empty:
            empty_card("treemap", "Top Merchant Categories by Sales", "No sales in this selection.")
        else:
            sales = tree["total_amt"].astype(float)
            spread = (sales.max() - sales.min()) or 1.0
            tree_scale = [PALETTE["tint_deep"], PALETTE["primary"], PALETTE["secondary"]] if IS_DARK else [PALETTE["tint_soft"], PALETTE["primary"], PALETTE["navy"]]
            colors = sample_colorscale(tree_scale, ((sales - sales.min()) / spread).tolist(), colortype="rgb")
            fig = go.Figure(go.Treemap(
                labels=tree["mcc_description"], parents=[""] * len(tree), values=sales,
                marker=dict(colors=colors, line=dict(width=1, color=PALETTE["card"])),
                root_color=PALETTE["card"],
                textfont=dict(color="#FFFFFF"),
                texttemplate="%{label}<br>$%{value:.3s}",
                hovertemplate="%{label}<br>$%{value:,.0f}<extra></extra>",
            ))
            fig = style_chart(fig, show_legend=False)
            fig.update_layout(title_text="Top 20 Merchant Categories by Sales")
            chart("treemap", fig)

    with g4:
        if city.empty:
            empty_card("cities", "Top US Cities by Physical Sales", "No in-store transactions in this selection.")
        else:
            city["place"] = city["merchant_city"].astype(str) + ", " + city["merchant_state"].astype(str)
            fig = px.bar(
                city, x="total_amt", y="place", orientation="h", title="Top 15 US Cities by Physical Sales",
                labels={"total_amt": "Sales Volume", "place": ""},
                color_discrete_sequence=[PALETTE["primary"]],
            )
            fig = style_chart(fig, show_legend=False)
            fig.update_yaxes(categoryorder="total ascending", dtick=1)
            fig.update_xaxes(tickprefix="$", tickformat="~s")
            fig.update_traces(hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>")
            chart("cities", fig)


# ==========================================
# PAGE 05: ML Models & Decision Lab
# ==========================================
def render_metrics(metrics):
    try:
        final = next((r for r in metrics["results"] if r["variant"] == metrics["final_variant"]), metrics["results"][0])
        cal = metrics["calibration"]
        cards = [
            ("PRECISION", "primary", f"{final['precision_2019'] * 100:.2f}%", "2019 Test Precision", f"TP: {final['tp']} • FP: {final['fp']}"),
            ("RECALL@2K", "success", f"{final['recall_at_2000'] * 100:.2f}%", "Recall @ Top 2K", f"Base recall: {final['recall_2019'] * 100:.2f}%"),
            ("ROC-AUC", "secondary", f"{final['roc_auc_2019']:.4f}", "2019 Discrimination", f"PR-AUC: {final['pr_auc_2019']:.4f}"),
            ("BRIER", "success", f"{cal['brier_isotonic_2019']:.5f}", "Calibrated Brier", f"Pred {cal['mean_calibrated_2019'] * 100:.3f}% vs actual {cal['actual_fraud_rate_2019'] * 100:.3f}%"),
        ]
    except (KeyError, IndexError, TypeError) as exc:
        st.warning(f"`metrics.json` does not have the expected structure ({type(exc).__name__}: {exc}).")
        return
    render_kpis(cards)


def heuristic_score(amount, hour, channel_, state, mcc, card_type_):
    score = 0.02
    state = state.strip().upper()
    if state in ["IT", "ITALY", "HT", "NG", "RU"]:
        score += 0.58
    elif state == "ONLINE" or channel_ == "Online Transaction":
        score += 0.24
    if any(k in mcc.lower() for k in ["electronic", "jewelry", "wire", "money", "digital", "computer"]):
        score += 0.22
    if amount > 150:
        score += min(0.25, (amount - 150) / 1200.0)
    if hour in [0, 1, 2, 3, 4, 23]:
        score += 0.12
    if card_type_ == "Debit (Prepaid)":
        score += 0.08
    return min(0.99, score)


def dimension_values(table, column):
    if DATA_MODE == "snapshot":
        return [str(v) for v in load_dim_snapshot().get(column, [])]
    df = run_query(f"SELECT DISTINCT {column} FROM gold.{table} WITH (NOLOCK) WHERE {column} IS NOT NULL ORDER BY {column}")
    return df[column].astype(str).tolist()


def render_scorer():
    st.markdown("<div class='section-header'>Real-Time Transaction Risk Scoring Engine</div>", unsafe_allow_html=True)
    model, isotonic, reason = load_fraud_model()
    if model is None:
        st.warning(
            f"Trained model unavailable: {reason}. Scores below come from a hand-written rule of thumb, "
            "**not** the model, and must not be used for decisions."
        )

    states = dimension_values("Dim_Location", "merchant_state")
    mccs = dimension_values("Dim_Merchant", "mcc_description")

    def index_of(options, *preferred):
        return next((options.index(p) for p in preferred if p in options), 0)

    with st.form("fraud_sim_form"):
        f1, f2, f3, f4 = st.columns(4)
        amount = f1.number_input("Transaction Amount ($)", min_value=0.0, max_value=10000.0, value=240.0, step=10.0)
        hour = f2.slider("Transaction Hour (0–23)", 0, 23, 2)
        channel_ = f3.selectbox("Channel", ["Online Transaction", "Chip Transaction", "Swipe Transaction"])
        state = f4.selectbox("Merchant State / Country", states, index=index_of(states, "IT", "Italy"))

        f5, f6, f7, f8 = st.columns(4)
        brand = f5.selectbox("Card Brand", ["Visa", "Mastercard", "Discover", "Amex"])
        card_type_ = f6.selectbox("Card Type", CARD_TYPES[1:])
        limit = f7.number_input("Credit Limit ($)", min_value=100.0, max_value=50000.0, value=5000.0, step=500.0)
        mcc = f8.selectbox("MCC Description", mccs, index=index_of(mccs, "Electronics Stores"))

        f9, f10 = st.columns(2)
        weekend = f9.checkbox("Weekend transaction")
        has_chip = f10.checkbox("Card has EMV chip", value=True)

        if not st.form_submit_button("Evaluate Transaction Risk"):
            return

    prob = None
    cal_prob = None
    if model is not None:
        sample = pd.DataFrame([{
            "amount": amount,
            "transaction_hour": hour,
            "is_weekend": int(weekend),
            "is_refund": 0,
            "has_chip": int(has_chip),
            "credit_limit": limit,
            "amount_to_limit": amount / max(limit, 1.0),
            "hour_sin": np.sin(2 * np.pi * hour / 24.0),
            "hour_cos": np.cos(2 * np.pi * hour / 24.0),
            "use_chip": channel_,
            "card_brand": brand,
            "card_type": card_type_,
            "mcc_description": mcc,
            "merchant_state": state,
        }])
        try:
            missing = set(getattr(model, "feature_names_in_", [])) - set(sample.columns)
            if missing:
                raise ValueError(f"model expects features the form does not supply: {', '.join(sorted(missing))}")
            prob = float(model.predict_proba(sample)[0][1])
            if isotonic is not None:
                cal_prob = float(isotonic.predict([prob])[0])
        except Exception as exc:
            st.error(f"The model could not score this transaction ({type(exc).__name__}: {exc}).")

    source = "Model risk score"
    if prob is None:
        prob = heuristic_score(amount, hour, channel_, state, mcc, card_type_)
        source = "Rule-of-thumb estimate (not the model)"

    message = f"{source}: {prob * 100:.2f}%"
    if cal_prob is not None:
        message += f" | Calibrated fraud probability (Isotonic): {cal_prob * 100:.2f}%"
    if prob >= 0.50:
        bg = "rgba(239, 68, 68, 0.16)" if IS_DARK else "#FEF2F2"
        border = "rgba(239, 68, 68, 0.45)" if IS_DARK else "#FECACA"
        accent = PALETTE["danger"]
        text_col = "#FCA5A5" if IS_DARK else "#B91C1C"
        label = f"🚨 HIGH FRAUD RISK — {message} (trigger 3DS2 step-up verification)"
    elif prob >= 0.20:
        bg = "rgba(245, 158, 11, 0.16)" if IS_DARK else "#FFFBEB"
        border = "rgba(245, 158, 11, 0.45)" if IS_DARK else "#FDE68A"
        accent = PALETTE["warning"]
        text_col = "#FCD34D" if IS_DARK else "#B45309"
        label = f"⚠️ ELEVATED RISK — {message} (flag for secondary monitoring)"
    else:
        bg = "rgba(16, 185, 129, 0.16)" if IS_DARK else "#ECFDF5"
        border = "rgba(16, 185, 129, 0.45)" if IS_DARK else "#A7F3D0"
        accent = PALETTE["success"]
        text_col = "#6EE7B7" if IS_DARK else "#047857"
        label = f"✅ LOW RISK — {message} (approve frictionlessly)"

    st.markdown(
        f'<div style="background:{bg}; border:1px solid {border}; border-left:4px solid {accent}; '
        f'color:{text_col}; padding:13px 16px; border-radius:10px; font-size:0.88rem; '
        f'font-weight:600; margin-top:10px;">{label}</div>',
        unsafe_allow_html=True,
    )


@st.fragment
def render_page_05(arts, problems):
    banner_bg = "rgba(63, 76, 224, 0.18)" if IS_DARK else "#EEF2FF"
    banner_border = "rgba(88, 105, 230, 0.45)" if IS_DARK else "#C7D2FE"
    st.markdown(
        f'<div style="background:{banner_bg}; border:1px solid {banner_border}; '
        f'border-left:4px solid {PALETTE["primary"]}; color:{PALETTE["text"]}; '
        f'padding:12px 16px; border-radius:10px; font-size:0.86rem; margin-bottom:16px;">'
        f'ℹ️ These are fixed offline evaluation results and a single-transaction simulator, '
        f'so the global slicers do not apply to this page.</div>',
        unsafe_allow_html=True,
    )
    problems = [p for p in problems if "customer_segments" not in p]
    if problems:
        st.warning(
            "Some model artifacts are unavailable (expected in `04_Dashboards/outputs/` or `03_Data_Mining/outputs/`): "
            + "; ".join(problems) + "."
        )

    if "metrics" in arts:
        render_metrics(arts["metrics"])

    c1, c2 = st.columns(2)
    with c1:
        if "importance" in arts:
            top = arts["importance"].nlargest(12, "importance_mean")
            imp_scale = [PALETTE["tint_deep"], PALETTE["primary"], PALETTE["secondary"]] if IS_DARK else [PALETTE["tint_soft"], PALETTE["primary"], PALETTE["navy"]]
            fig = px.bar(
                top, x="importance_mean", y="feature", orientation="h",
                title="Top 12 Fraud Drivers (Permutation Importance)",
                labels={"importance_mean": "Mean PR-AUC Drop", "feature": ""},
                color="importance_mean",
                color_continuous_scale=imp_scale,
            )
            fig = style_chart(fig, show_legend=False)
            fig.update_layout(coloraxis_showscale=False)
            fig.update_yaxes(categoryorder="total ascending", dtick=1)
            chart("importance", fig)

    with c2:
        results = pd.DataFrame(arts.get("metrics", {}).get("results", []))
        scores = ["precision_2019", "recall_2019", "pr_auc_2019"]
        if {"variant", *scores} <= set(results.columns):
            long = results.melt(id_vars="variant", value_vars=scores, var_name="metric", value_name="score")
            long["metric"] = long["metric"].map({"precision_2019": "Precision", "recall_2019": "Recall", "pr_auc_2019": "PR-AUC"})
            ab_colors = [PALETTE["tint_soft"], PALETTE["primary"], PALETTE["secondary"]] if IS_DARK else [PALETTE["navy"], PALETTE["primary"], PALETTE["secondary"]]
            fig = px.bar(
                long, x="variant", y="score", color="metric", barmode="group",
                title="Ablation & Leakage Removal (2019 Test)",
                labels={"variant": "Model Variant", "score": "Score (0–1)", "metric": ""},
                color_discrete_sequence=ab_colors,
            )
            chart("ablation", style_chart(fig))

    if "thresholds" in arts:
        st.markdown("<div class='section-header'>Decision Threshold & Alert Volume Trade-Off Simulator</div>", unsafe_allow_html=True)
        table = arts["thresholds"].sort_values("threshold")
        options = table["threshold"].unique().tolist()
        chosen = st.select_slider(
            "Classification probability threshold (2019 out-of-time validation)",
            options=options, value=options[-2] if len(options) > 2 else options[0],
        )
        row = table[table["threshold"] == chosen].iloc[0]
        t1, t2, t3, t4, t5 = st.columns(5)
        t1.metric("Precision", f"{row['precision'] * 100:.2f}%")
        t2.metric("Recall (Capture Rate)", f"{row['recall'] * 100:.2f}%")
        t3.metric("Alerts / 10k Tx", f"{row['alerts_per_10k']:.1f}")
        t4.metric("True Fraud Caught", f"{int(row['tp']):,}")
        t5.metric("False Alarms", f"{int(row['fp']):,}")

        renamed = table.rename(columns={"precision": "Precision", "recall": "Recall", "f1": "F1"})
        fig = px.line(
            renamed, x="threshold", y=["Precision", "Recall", "F1"], markers=True,
            title="Precision, Recall & F1 by Probability Threshold",
            labels={"threshold": "Probability Threshold", "value": "Metric Value", "variable": ""},
            color_discrete_sequence=[PALETTE["primary"], PALETTE["success"], PALETTE["secondary"] if IS_DARK else PALETTE["slate"]],
        )
        fig.add_vline(x=chosen, line_dash="dot", line_color=PALETTE["danger"])
        chart("thresholds", style_chart(fig, height=380))

    if "rules" in arts:
        st.markdown("<div class='section-header'>High-Lift Fraud Association Rules (Pattern Mining)</div>", unsafe_allow_html=True)
        rules = arts["rules"].head(15).copy()
        rules[["support", "confidence"]] *= 100
        st.dataframe(
            rules[["antecedent", "support", "confidence", "lift", "train_n", "test_fraud_covered"]],
            use_container_width=True, hide_index=True,
            column_config={
                "antecedent": "Rule Antecedent",
                "support": st.column_config.NumberColumn("Support", format="%.4f%%"),
                "confidence": st.column_config.NumberColumn("Confidence", format="%.2f%%"),
                "lift": st.column_config.NumberColumn("Lift", format="%.2f"),
                "train_n": "Train Support Count",
                "test_fraud_covered": "2019 Fraud Hits",
            },
        )

    render_scorer()


# ==========================================
# Route Active Page
# ==========================================
artifacts, artifact_problems = load_artifacts()
page_id = page[:2]
_DB_ERRORS = (pyodbc.Error,) if pyodbc is not None else ()
try:
    if page_id == "05":
        render_page_05(artifacts, artifact_problems)
    elif df_filtered.empty:
        st.info("No transactions match these filters. Widen the selection or press **Reset All Filters**.")
    elif page_id == "01":
        render_page_01(df_filtered)
    elif page_id == "02":
        render_page_02(df_filtered)
    else:
        customers = add_segments(load_customers(FILTERS), artifacts.get("segments"))
        (render_page_03 if page_id == "03" else render_page_04)(customers)
except _DB_ERRORS as exc:
    database_error(exc)