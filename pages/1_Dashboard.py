"""
pages/1_Dashboard.py
EDflow descriptive dashboard — CIHI-inspired design.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
import io

from edflow.kpis import compute_all
from edflow.occupancy import compute_occupancy
from edflow.schema import FIELDS
from edflow.context import compute_context

@st.cache_data(show_spinner=False)
def cached_kpis(df_hash, df):
    return compute_all(df)

@st.cache_data(show_spinner=False)
def cached_occupancy(df_hash, df):
    return compute_occupancy(df)

@st.cache_data(show_spinner=False, ttl=3600)
def cached_context(postal_code, province, radius_km):
    return compute_context(postal_code, province, radius_km)

st.set_page_config(page_title="EDflow — Dashboard", page_icon="🏥", layout="wide", initial_sidebar_state="expanded")

# ── Global CSS (CIHI-inspired) ────────────────────────────────────────────────
st.markdown("""
<style>
/* ── Base font & background ── */
html, body, [class*="css"] {
    font-family: "Segoe UI", Arial, sans-serif;
}
.stApp {
    background-color: #f4f6f9;
}
.block-container {
    padding-top: 1rem;
    padding-bottom: 2rem;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background-color: #003865;
}
[data-testid="stSidebar"] * {
    color: #ffffff !important;
}
[data-testid="stSidebar"] .stMarkdown hr {
    border-color: rgba(255,255,255,0.2) !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background-color: #00497f !important;
    border-color: rgba(255,255,255,0.3) !important;
    color: #fff !important;
}
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea {
    background-color: #00497f !important;
    color: #fff !important;
}
[data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-baseweb="base-input"],
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="select"] > div > div,
[data-testid="stSidebar"] [data-testid="stDateInputField"],
[data-testid="stSidebar"] [data-testid="stMultiSelect"] [role="group"] {
    background-color: #00497f !important;
    border-color: rgba(255,255,255,0.3) !important;
}
[data-testid="stSidebar"] input {
    -webkit-text-fill-color: #fff !important;
}
[data-testid="stSidebar"] .stButton > button {
    background-color: rgba(255,255,255,0.15) !important;
    color: #fff !important;
    border: 1px solid rgba(255,255,255,0.3) !important;
    border-radius: 4px;
}
[data-testid="stSidebar"] .stButton > button:hover {
    background-color: rgba(255,255,255,0.25) !important;
}
[data-testid="stSidebar"] label {
    color: rgba(255,255,255,0.85) !important;
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    letter-spacing: 0.02em !important;
    text-transform: uppercase !important;
}

/* ── Tabs ── */
[data-baseweb="tab-list"] {
    background-color: #fff;
    border-bottom: 2px solid #009cbd;
    gap: 0;
}
[data-baseweb="tab"] {
    font-weight: 600;
    font-size: 0.82rem;
    color: #58595b !important;
    padding: 10px 18px !important;
    border-bottom: 3px solid transparent;
}
[aria-selected="true"][data-baseweb="tab"] {
    color: #003865 !important;
    border-bottom: 3px solid #003865 !important;
}
[data-baseweb="tab-highlight"] {
    background-color: #003865 !important;
}

/* ── Metric cards (native st.metric) ── */
[data-testid="stMetricValue"] {
    font-size: 1.6rem !important;
    font-weight: 700 !important;
    color: #003865 !important;
}
[data-testid="stMetricLabel"] {
    font-size: 0.72rem !important;
    font-weight: 700 !important;
    text-transform: uppercase;
    letter-spacing: 0.04em;
    color: #767676 !important;
}
[data-testid="metric-container"] {
    background: #fff;
    border: 1px solid #e0e4ea;
    border-top: 3px solid #009cbd;
    border-radius: 6px;
    padding: 14px 16px !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}

/* ── Dataframes ── */
[data-testid="stDataFrame"] th {
    background-color: #003865 !important;
    color: #ffffff !important;
    font-weight: 700 !important;
    font-size: 0.78rem !important;
}

/* ── Expanders ── */
[data-testid="stExpander"] summary {
    font-weight: 600;
    color: #003865;
}

/* ── Download button ── */
.stDownloadButton > button {
    background-color: #003865 !important;
    color: #fff !important;
    border: none !important;
    border-radius: 4px !important;
    font-weight: 600 !important;
}
.stDownloadButton > button:hover {
    background-color: #00497f !important;
}

/* ── Info / warning / error / success boxes ── */
[data-testid="stAlert"] {
    border-radius: 6px;
}
/* Force readable dark text regardless of light/dark theme */
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] li,
[data-testid="stAlert"] strong,
[data-testid="stAlert"] a {
    color: #1a1a1a !important;
}
/* ── Hide Streamlit top toolbar ── */
[data-testid="stToolbarActions"],
[data-testid="stMainMenu"],
[data-testid="stAppDeployButton"],
#MainMenu { display: none !important; }
/* keep the header (it holds the sidebar open/close button) but make it invisible */
[data-testid="stHeader"] { background: transparent !important; }
.block-container { padding-top: 0.5rem !important; }
</style>
""", unsafe_allow_html=True)

# ── Guard ─────────────────────────────────────────────────────────────────────
if "edflow_df" not in st.session_state:
    st.warning("No data loaded. Please upload your EDIS file first.")
    if st.button("← Go to Upload"):
        st.switch_page("pages/2_Upload.py")
    st.stop()

# ── CIHI-inspired colour palette ──────────────────────────────────────────────
CIHI_NAVY   = "#003865"
CIHI_TEAL   = "#009CBD"
CIHI_LBLUE  = "#ACD9E8"
CIHI_GOLD   = "#E8A000"
CIHI_RED    = "#C0392B"
CIHI_GREEN  = "#2E7D32"
CIHI_PURPLE = "#6D2077"
CIHI_AMBER  = "#D4860B"

DISPO_CLR = {
    "DC":   "#2E7D32",
    "ADM":  "#003865",
    "TRF":  "#009CBD",
    "AMA":  "#6D2077",
    "LEFT": "#E8A000",
    "EXP":  "#767676",
}
ACU_CLR = {
    1: "#C0392B",
    2: "#E8A000",
    3: "#D4C200",
    4: "#2E7D32",
    5: "#009CBD",
}
ACU_NAMES = {
    1: "Acuity 1 — Resuscitation",
    2: "Acuity 2 — Emergent",
    3: "Acuity 3 — Urgent",
    4: "Acuity 4 — Less Urgent",
    5: "Acuity 5 — Non-Urgent",
}
STAGE_CLR = {
    "q_waiting_triage":    "#E8A000",
    "q_waiting_bed":       "#D4860B",
    "q_waiting_physician": "#C0392B",
    "in_treatment":        "#009CBD",
    "boarding":            "#6D2077",
}
STAGE_LABELS = {
    "q_waiting_triage":    "Waiting Triage",
    "q_waiting_bed":       "Waiting Bed",
    "q_waiting_physician": "Waiting Physician",
    "in_treatment":        "In Treatment",
    "boarding":            "Boarding",
}

# Plotly layout defaults matching CIHI palette
def _chart_layout(**kw):
    base = dict(
        plot_bgcolor="white",
        paper_bgcolor="white",
        font=dict(family="Segoe UI, Arial, sans-serif", color="#404040", size=12),
        xaxis=dict(gridcolor="#E8EDF2", linecolor="#D9D9D9", tickfont=dict(size=11)),
        yaxis=dict(gridcolor="#E8EDF2", linecolor="#D9D9D9", tickfont=dict(size=11)),
        margin=dict(t=44, b=40, l=0, r=0),
    )
    base.update(kw)
    return base


# ════════════════════════════════════════════════════════════════════════════════
# SIDEBAR FILTERS
# ════════════════════════════════════════════════════════════════════════════════
raw_df  = st.session_state["edflow_df"]
is_demo = st.session_state.get("edflow_is_demo", False)

with st.sidebar:
    st.markdown(
        "<div style='font-size:1.1rem;font-weight:800;letter-spacing:0.04em;"
        "padding:8px 0 4px;color:#fff'>⚡ EDflow</div>"
        "<div style='font-size:0.7rem;color:rgba(255,255,255,0.6);"
        "letter-spacing:0.06em;text-transform:uppercase;margin-bottom:12px'>"
        "ED Performance Analytics</div>",
        unsafe_allow_html=True,
    )
    st.markdown("---")
    st.markdown(
        "<div style='font-size:0.7rem;font-weight:700;letter-spacing:0.08em;"
        "text-transform:uppercase;color:rgba(255,255,255,0.7);margin-bottom:6px'>"
        "Filters</div>",
        unsafe_allow_html=True,
    )

    if "arrival_time" in raw_df.columns:
        min_date = raw_df["arrival_time"].min().date()
        max_date = raw_df["arrival_time"].max().date()
        date_range = st.date_input(
            "Date range",
            value=(min_date, max_date),
            min_value=min_date,
            max_value=max_date,
            key="filter_date"
        )
    else:
        date_range = None

    acuity_options = sorted(raw_df["acuity"].dropna().unique().tolist()) \
                     if "acuity" in raw_df.columns else []
    selected_acuity = st.multiselect(
        "Acuity level",
        options=acuity_options,
        default=acuity_options,
        format_func=lambda x: f"Level {x}",
        key="filter_acuity"
    )

    dispo_options = sorted(raw_df["disposition_type"].dropna().unique().tolist()) \
                    if "disposition_type" in raw_df.columns else []
    selected_dispo = st.multiselect(
        "Disposition",
        options=dispo_options,
        default=dispo_options,
        key="filter_dispo"
    )

    mode_options = sorted(raw_df["arrival_mode"].dropna().unique().tolist()) \
                   if "arrival_mode" in raw_df.columns else []
    selected_mode = st.multiselect(
        "Arrival mode",
        options=mode_options,
        default=mode_options,
        key="filter_mode"
    )

    psych_filter = st.radio(
        "Patient type",
        options=["All patients", "Psych only", "Non-psych only"],
        index=0,
        key="filter_psych"
    )

    shift_filter = st.radio(
        "Shift",
        options=["All shifts", "Day (07:00–15:00)",
                 "Evening (15:00–23:00)", "Night (23:00–07:00)"],
        index=0,
        key="filter_shift"
    )

    st.markdown("---")
    if st.button("↺ Reset all filters", use_container_width=True):
        for k in ["filter_date", "filter_acuity", "filter_dispo",
                  "filter_mode", "filter_psych", "filter_shift"]:
            st.session_state.pop(k, None)
        st.rerun()

    st.markdown("---")
    if st.button("⚙️ Facility Settings", use_container_width=True):
        st.switch_page("pages/3_Settings.py")
    if st.button("← Upload New File", use_container_width=True):
        for k in ["edflow_df", "edflow_qc", "edflow_is_demo"]:
            st.session_state.pop(k, None)
        st.switch_page("pages/2_Upload.py")


# ── Apply filters ─────────────────────────────────────────────────────────────
df = raw_df.copy()

if date_range and len(date_range) == 2:
    start, end = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
    df = df[(df["arrival_time"] >= start) & (df["arrival_time"] <= end + pd.Timedelta(days=1))]

if selected_acuity and "acuity" in df.columns:
    df = df[df["acuity"].isin(selected_acuity)]

if selected_dispo and "disposition_type" in df.columns:
    df = df[df["disposition_type"].isin(selected_dispo)]

if selected_mode and "arrival_mode" in df.columns:
    df = df[df["arrival_mode"].isin(selected_mode)]

if psych_filter == "Psych only" and "is_psych" in df.columns:
    df = df[df["is_psych"] == True]
elif psych_filter == "Non-psych only" and "is_psych" in df.columns:
    df = df[df["is_psych"] == False]

if shift_filter != "All shifts" and "arrival_hour" in df.columns:
    if shift_filter == "Day (07:00–15:00)":
        df = df[df["arrival_hour"].between(7, 14)]
    elif shift_filter == "Evening (15:00–23:00)":
        df = df[df["arrival_hour"].between(15, 22)]
    elif shift_filter == "Night (23:00–07:00)":
        df = df[(df["arrival_hour"] >= 23) | (df["arrival_hour"] < 7)]

if len(df) < 30:
    st.warning(f"Only {len(df)} visits match current filters — statistics may not be reliable.")

# ── Compute KPIs ──────────────────────────────────────────────────────────────
df_hash = hash((
    len(df),
    str(selected_acuity),
    str(selected_dispo),
    str(selected_mode),
    psych_filter,
    shift_filter,
    str(date_range),
))

with st.spinner("Updating metrics..."):
    kpis = cached_kpis(df_hash, df)

h    = kpis["headline"]
los  = kpis["los"]
flow = kpis["flow"]
vol  = kpis["volume"]
bm   = kpis["benchmarks"]

# ── Page header ───────────────────────────────────────────────────────────────
active = []
if selected_acuity and len(selected_acuity) < len(acuity_options):
    active.append(f"Acuity: {', '.join(str(a) for a in selected_acuity)}")
if selected_dispo and len(selected_dispo) < len(dispo_options):
    active.append(f"Dispo: {', '.join(selected_dispo)}")
if psych_filter != "All patients":
    active.append(psych_filter)
if shift_filter != "All shifts":
    active.append(shift_filter)

demo_pill = (
    "<span style='background:#E8A000;color:#fff;font-size:0.65rem;font-weight:800;"
    "letter-spacing:0.06em;text-transform:uppercase;padding:2px 8px;"
    "border-radius:3px;margin-left:10px'>SAMPLE DATA</span>"
    if is_demo else ""
)
filter_pills = "".join(
    f"<span style='background:#EEF5FF;color:#003865;font-size:0.7rem;font-weight:600;"
    f"padding:3px 10px;border-radius:12px;border:1px solid #ACD9E8;margin-right:6px'>"
    f"{f}</span>"
    for f in active
) if active else (
    "<span style='color:#9ca3af;font-size:0.75rem'>No active filters</span>"
)

st.markdown(
    f"<div style='display:flex;align-items:baseline;gap:16px;margin-bottom:8px'>"
    f"<span style='font-size:1.1rem;font-weight:700;color:#003865'>"
    f"ED Performance Dashboard{demo_pill}</span>"
    f"<span style='font-size:0.8rem;color:#767676'>"
    f"{h['date_min']} → {h['date_max']} &nbsp;·&nbsp; {h['total_visits']:,} visits"
    f"&nbsp;·&nbsp; {h['date_range_days']} days</span>"
    f"</div>",
    unsafe_allow_html=True,
)

# ── Headline KPI cards ────────────────────────────────────────────────────────
total_n = len(raw_df)
filt_n  = len(df)
delta_n = filt_n - total_n if active else None

k1, k2, k3, k4, k5, k6 = st.columns(6)

k1.metric("Visits",
          f"{filt_n:,}",
          delta=f"{delta_n:,} vs total" if delta_n is not None else None,
          delta_color="off")
k2.metric("Median LOS",
          f"{h['median_los']} min" if h['median_los'] else "N/A")
k3.metric("Door to Physician",
          f"{h['median_door_to_physician']} min" if h['median_door_to_physician'] else "N/A")
k4.metric("Door to Triage",
          f"{h['median_door_to_triage']} min" if h['median_door_to_triage'] else "N/A")
k5.metric("LWBS / AMA",
          f"{h['lwbs_pct']}%",
          delta=f"{h['lwbs_n']} visits",
          delta_color="inverse")
k6.metric("Admission Rate",
          f"{h['admission_pct']}%",
          delta=f"{h['admission_n']} admits",
          delta_color="off")

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
    "LOS Statistics",
    "Flow Metrics",
    "Occupancy & Queues",
    "Volume Patterns",
    "Benchmarks",
    "Neighbourhood Context",
])


# ════════════════════════════════════════════════════════════════════════════════
# TAB 1 — LOS STATISTICS
# ════════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown(
        "<div style='font-size:1rem;font-weight:700;color:#003865;"
        "padding:6px 0 2px;border-bottom:2px solid #009CBD;margin-bottom:12px'>"
        "Length of Stay — Statistics Table</div>",
        unsafe_allow_html=True,
    )
    st.caption("All values in minutes · updates with sidebar filters")

    seg_choice = st.radio(
        "Show columns:",
        ["Core (Disposition + Acuity)", "Extended (Zone + Psych × Dispo)", "All"],
        horizontal=True, key="los_seg"
    )

    COLS_CORE = [
        ("overall",             "Overall LOS",  "#f0f4ff"),
        ("by_disposition.DC",   "DC",           "#e8f5e9"),
        ("by_disposition.ADM",  "ADM",          "#e8edf8"),
        ("by_disposition.TRF",  "TRF",          "#e0f4f9"),
        ("by_disposition.AMA",  "AMA",          "#f3e8ff"),
        ("by_disposition.LEFT", "LEFT",         "#fff8e1"),
        ("by_acuity.1",         "Acuity 1",     "#fdecea"),
        ("by_acuity.2",         "Acuity 2",     "#fff8e1"),
        ("by_acuity.3",         "Acuity 3",     "#fffde7"),
        ("by_acuity.4",         "Acuity 4",     "#e8f5e9"),
        ("by_acuity.5",         "Acuity 5",     "#e0f4f9"),
    ]
    COLS_EXT = [
        ("by_location.horiz",              "Horiz Bed",        "#e8f5e9"),
        ("by_location.vert",               "Vert / Chair",     "#e0f4f9"),
        ("by_psych.psych",                 "Psych",            "#f3e8ff"),
        ("by_psych.non_psych",             "Non-Psych",        "#f0fdf4"),
        ("by_zone.acute",                  "Acute Zone",       "#fdecea"),
        ("by_zone.non_acute",              "Non-Acute Zone",   "#e8f5e9"),
        ("acute_by_disposition.DC",        "Acute DC",         "#e8f5e9"),
        ("acute_by_disposition.ADM",       "Acute ADM",        "#fdecea"),
        ("psych_by_disposition.DC",        "Psych DC",         "#f3e8ff"),
        ("psych_by_disposition.ADM",       "Psych ADM",        "#f3e8ff"),
        ("non_psych_by_disposition.DC",    "Non-Psych DC",     "#f0fdf4"),
        ("non_psych_by_disposition.ADM",   "Non-Psych ADM",    "#f0fdf4"),
    ]

    if seg_choice == "Core (Disposition + Acuity)":
        COLS = COLS_CORE
    elif seg_choice == "Extended (Zone + Psych × Dispo)":
        COLS = [COLS_CORE[0]] + COLS_EXT
    else:
        COLS = COLS_CORE + COLS_EXT

    ROWS = [
        ("avg",     "Average"),
        ("min",     "Minimum"),
        ("p25",     "25th %ile"),
        ("med",     "Median"),
        ("p75",     "75th %ile"),
        ("p90",     "90th %ile"),
        ("max",     "Maximum"),
        ("vol_pct", "% of Volume"),
        ("u2hr",    "Cum % ≤ 2 hr"),
        ("u3hr",    "Cum % ≤ 3 hr"),
        ("u4hr",    "Cum % ≤ 4 hr"),
    ]

    def get_seg(path):
        parts = path.split(".")
        node = los
        for p in parts:
            if node is None:
                return None
            node = node.get(p) if isinstance(node, dict) else None
        return node

    table_data = {"Statistic": [r[1] for r in ROWS]}
    for path, label, _ in COLS:
        seg = get_seg(path)
        col_vals = []
        for field, _ in ROWS:
            if seg is None:
                col_vals.append("—")
            elif field == "vol_pct" and path == "overall":
                col_vals.append("100%")
            else:
                val = seg.get(field)
                if val is None:
                    col_vals.append("—")
                elif field in ("vol_pct", "u2hr", "u3hr", "u4hr"):
                    col_vals.append(f"{val}%")
                else:
                    col_vals.append(str(int(val)) if val == int(val) else str(val))
        table_data[label] = col_vals

    table_df = pd.DataFrame(table_data)

    def style_row(row):
        if row["Statistic"] == "Median":
            return ["font-weight:700;background:#EEF5FF;color:#003865"] * len(row)
        elif row["Statistic"] == "% of Volume":
            return ["background:#FFF8E1;font-weight:600;color:#404040"] * len(row)
        elif "Cum %" in row["Statistic"]:
            return ["background:#F1F8F1;color:#2E7D32"] * len(row)
        return ["color:#404040"] * len(row)

    st.dataframe(
        table_df.style.apply(style_row, axis=1),
        use_container_width=True, hide_index=True, height=430,
    )

    ch1, ch2 = st.columns(2)
    with ch1:
        dispo_data = [
            {"Disposition": d,
             "Median LOS": los["by_disposition"].get(d, {}).get("med", 0) or 0,
             "90th %ile":  los["by_disposition"].get(d, {}).get("p90", 0) or 0}
            for d in ["DC", "ADM", "TRF", "AMA", "LEFT"]
            if los["by_disposition"].get(d)
        ]
        if dispo_data:
            fig = px.bar(
                pd.DataFrame(dispo_data), x="Disposition",
                y=["Median LOS", "90th %ile"], barmode="group",
                title="LOS by Disposition (min)",
                color_discrete_sequence=[CIHI_TEAL, CIHI_LBLUE],
            )
            fig.update_layout(height=310, legend_title="",
                              **_chart_layout())
            st.plotly_chart(fig, use_container_width=True)

    with ch2:
        acu_data = [
            {"Acuity": f"A{a}",
             "Median": los["by_acuity"].get(a, {}).get("med", 0) or 0,
             "90th":   los["by_acuity"].get(a, {}).get("p90", 0) or 0}
            for a in [1, 2, 3, 4, 5] if los["by_acuity"].get(a)
        ]
        if acu_data:
            fig = px.bar(
                pd.DataFrame(acu_data), x="Acuity",
                y=["Median", "90th"], barmode="group",
                title="LOS by Acuity (min)",
                color_discrete_sequence=[CIHI_NAVY, CIHI_LBLUE],
            )
            fig.update_layout(height=310, legend_title="",
                              **_chart_layout())
            st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    ex1, ex2 = st.columns(2)
    with ex1:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            table_df.to_excel(writer, sheet_name="LOS Statistics", index=False)
            if flow:
                pd.DataFrame([
                    {"Interval": v["label"], "Median": v["med"],
                     "90th": v["p90"], "N": v["n"]}
                    for v in flow.values() if isinstance(v, dict) and "label" in v
                ]).to_excel(writer, sheet_name="Flow Metrics", index=False)
            pd.DataFrame([h]).to_excel(writer, sheet_name="Headline KPIs", index=False)
        buf.seek(0)
        st.download_button(
            "⬇ Download Excel", data=buf,
            file_name=f"EDflow_{h['date_min']}_{h['date_max']}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
    with ex2:
        st.markdown(
            """<button onclick="window.print()"
            style="background:#003865;color:white;border:none;padding:8px 20px;
                   border-radius:4px;cursor:pointer;font-size:13px;font-weight:600;">
            🖨 Print / Save as PDF</button>""",
            unsafe_allow_html=True,
        )
        st.caption("Opens browser print dialog → Save as PDF")


# ════════════════════════════════════════════════════════════════════════════════
# TAB 2 — FLOW METRICS
# ════════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown(
        "<div style='font-size:1rem;font-weight:700;color:#003865;"
        "padding:6px 0 2px;border-bottom:2px solid #009CBD;margin-bottom:12px'>"
        "Process Flow Intervals</div>",
        unsafe_allow_html=True,
    )
    st.caption("Door-to-X times in minutes · median values")

    if not flow:
        st.info("Flow metrics require triage, bed, physician eval and departure timestamps.")
    else:
        core_flow = {k: v for k, v in flow.items()
                     if isinstance(v, dict) and "label" in v}
        flow_items = list(core_flow.items())

        cols = st.columns(min(len(flow_items), 4))
        for i, (key, val) in enumerate(flow_items[:4]):
            cols[i].metric(
                val["label"], f"{val['med']} min",
                help=f"90th %ile: {val['p90']} min · N={val['n']:,}",
            )

        show_by_acuity = st.toggle("Break down door-to-physician by acuity", value=False)

        if show_by_acuity and flow.get("door_to_physician_by_acuity"):
            d2p_acu = flow["door_to_physician_by_acuity"]
            acu_flow_data = [
                {"Acuity": f"Acuity {a}",
                 "Median": d2p_acu[a]["med"],
                 "90th %ile": d2p_acu[a]["p90"],
                 "color": ACU_CLR[a]}
                for a in [1, 2, 3, 4, 5] if a in d2p_acu
            ]
            if acu_flow_data:
                fig = go.Figure()
                for row in acu_flow_data:
                    fig.add_trace(go.Bar(
                        name=row["Acuity"], x=[row["Acuity"]],
                        y=[row["Median"]], marker_color=row["color"],
                        text=[row["Median"]], textposition="outside",
                    ))
                fig.update_layout(
                    title="Door to Physician by Acuity (median, min)",
                    height=320, showlegend=False,
                    **_chart_layout(),
                )
                st.plotly_chart(fig, use_container_width=True)
        else:
            labels  = [v["label"] for v in core_flow.values()]
            medians = [v["med"]   for v in core_flow.values()]
            p90s    = [v["p90"]   for v in core_flow.values()]
            fig = go.Figure()
            fig.add_trace(go.Bar(
                name="Median", x=labels, y=medians,
                marker_color=CIHI_TEAL, text=medians, textposition="outside",
            ))
            fig.add_trace(go.Bar(
                name="90th %ile", x=labels, y=p90s,
                marker_color=CIHI_LBLUE, text=p90s, textposition="outside",
            ))
            fig.update_layout(
                barmode="group", height=390,
                title="Process Interval Summary (minutes)",
                xaxis_tickangle=-20,
                **_chart_layout(margin=dict(t=44, b=70, l=0, r=0)),
            )
            st.plotly_chart(fig, use_container_width=True)

        with st.expander("View detailed interval statistics table"):
            stat_labels = [
                ("avg","Avg"), ("min","Min"), ("p25","25th"),
                ("med","Median"), ("p75","75th"), ("p90","90th"),
                ("max","Max"), ("u2hr","≤2hr%"), ("u3hr","≤3hr%"),
            ]
            rows = []
            for key, val in core_flow.items():
                row = {"Interval": val["label"], "N": f"{val['n']:,}"}
                for f, l in stat_labels:
                    v = val.get(f)
                    row[l] = (
                        f"{v}%" if "%" in l and v is not None
                        else (str(v) if v else "—")
                    )
                rows.append(row)
            st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


# ════════════════════════════════════════════════════════════════════════════════
# TAB 3 — OCCUPANCY & QUEUES
# ════════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown(
        "<div style='font-size:1rem;font-weight:700;color:#003865;"
        "padding:6px 0 2px;border-bottom:2px solid #009CBD;margin-bottom:12px'>"
        "ED Occupancy & Queue Analysis</div>",
        unsafe_allow_html=True,
    )
    st.caption("Based on actual patient timestamps — 30-minute resolution")

    with st.spinner("Computing occupancy metrics..."):
        occ  = cached_occupancy(df_hash, df)
    peak = occ["peak"]

    pk1, pk2, pk3, pk4, pk5 = st.columns(5)
    pk1.metric("Peak Census",               peak.get("peak_census", "—"))
    pk2.metric("Avg Census",                peak.get("avg_census",  "—"))
    pk3.metric("Peak Waiting Physician",    peak.get("peak_waiting_physician", "—"))
    pk4.metric("Peak Boarding",             peak.get("peak_boarding", "—"))
    pk5.metric("Total Boarding Hours",
               f"{int(peak.get('total_boarding_hours', 0)):,} hrs")

    st.markdown("<div style='height:4px'></div>", unsafe_allow_html=True)

    census_df = occ["census"]
    if not census_df.empty:
        chart_type = st.radio(
            "Chart type", ["Stacked Area", "Lines"],
            horizontal=True, key="occ_chart",
        )
        available = {k: v for k, v in STAGE_LABELS.items() if k in census_df.columns}

        fig = go.Figure()
        for col, label in available.items():
            if chart_type == "Stacked Area":
                fig.add_trace(go.Scatter(
                    x=census_df["timestamp"], y=census_df[col],
                    name=label, stackgroup="one", mode="none",
                    fillcolor=STAGE_CLR.get(col, "#94a3b8"),
                    hovertemplate=f"{label}: %{{y}}<extra></extra>",
                ))
            else:
                fig.add_trace(go.Scatter(
                    x=census_df["timestamp"], y=census_df[col],
                    name=label, mode="lines",
                    line=dict(color=STAGE_CLR.get(col, "#94a3b8"), width=2),
                    hovertemplate=f"{label}: %{{y}}<extra></extra>",
                ))
        fig.update_layout(
            height=390,
            hovermode="x unified",
            **_chart_layout(
                margin=dict(t=20, b=40, l=0, r=0),
                legend=dict(orientation="h", yanchor="bottom", y=1.02,
                            font=dict(size=11)),
                yaxis=dict(title="Patients in ED",
                           gridcolor="#E8EDF2", linecolor="#D9D9D9"),
            ),
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")
    bh1, bh2 = st.columns(2)
    with bh1:
        by_hour = occ["by_hour"]
        if not by_hour.empty:
            available_hr = {k: v for k, v in STAGE_LABELS.items()
                            if k in by_hour.columns}
            fig2 = go.Figure()
            for col, label in available_hr.items():
                fig2.add_trace(go.Bar(
                    x=by_hour["hour"], y=by_hour[col],
                    name=label, marker_color=STAGE_CLR.get(col, "#94a3b8"),
                ))
            fig2.update_layout(
                barmode="stack", height=320,
                title="Avg Census by Hour of Day",
                **_chart_layout(
                    margin=dict(t=44, b=40, l=0, r=0),
                    legend=dict(orientation="h", yanchor="bottom", y=1.02,
                                font=dict(size=10)),
                    xaxis=dict(title="Hour", tickmode="linear", tick0=0, dtick=2,
                               gridcolor="#E8EDF2"),
                    yaxis=dict(title="Avg Patients", gridcolor="#E8EDF2"),
                ),
            )
            st.plotly_chart(fig2, use_container_width=True)

    with bh2:
        arr = occ["arrivals"]
        if not arr.empty:
            fig3 = go.Figure(go.Bar(
                x=arr["hour"], y=arr["avg_arrivals_per_hour"],
                marker_color=CIHI_TEAL,
                text=arr["avg_arrivals_per_hour"].round(1),
                textposition="outside",
            ))
            fig3.update_layout(
                height=320, title="Avg Arrivals per Hour",
                **_chart_layout(
                    margin=dict(t=44, b=40, l=0, r=0),
                    xaxis=dict(title="Hour", tickmode="linear", tick0=0, dtick=2,
                               gridcolor="#E8EDF2"),
                    yaxis=dict(title="Avg Arrivals", gridcolor="#E8EDF2"),
                ),
            )
            st.plotly_chart(fig3, use_container_width=True)

    with st.expander("View queue summary table by hour"):
        if not occ["by_hour"].empty:
            bh = occ["by_hour"].copy()
            rmap = {
                "hour": "Hour", "total": "Total",
                "q_waiting_triage": "Wait Triage",
                "q_waiting_bed": "Wait Bed",
                "q_waiting_physician": "Wait Physician",
                "in_treatment": "In Treatment",
                "boarding": "Boarding",
            }
            dcols = [c for c in rmap if c in bh.columns]
            tbl = bh[dcols].rename(columns=rmap)
            tbl["Hour"] = tbl["Hour"].apply(lambda h: f"{int(h):02d}:00")
            def hi_peak(row):
                if "Total" in row.index and row["Total"] == tbl["Total"].max():
                    return ["background:#EEF5FF;font-weight:700;color:#003865"] * len(row)
                return [""] * len(row)
            st.dataframe(
                tbl.style.apply(hi_peak, axis=1).format(
                    {c: "{:.1f}" for c in tbl.columns if c != "Hour"}),
                use_container_width=True, hide_index=True, height=420,
            )


# ════════════════════════════════════════════════════════════════════════════════
# TAB 4 — VOLUME PATTERNS
# ════════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown(
        "<div style='font-size:1rem;font-weight:700;color:#003865;"
        "padding:6px 0 2px;border-bottom:2px solid #009CBD;margin-bottom:12px'>"
        "Volume Patterns</div>",
        unsafe_allow_html=True,
    )

    r1c1, r1c2 = st.columns(2)
    with r1c1:
        if vol.get("by_hour"):
            hdf = pd.DataFrame(vol["by_hour"])
            fig = px.bar(
                hdf, x="label", y="n",
                title="Arrivals by Hour of Day",
                labels={"label": "Hour", "n": "Visits"},
                color="n",
                color_continuous_scale=[[0, CIHI_LBLUE], [1, CIHI_NAVY]],
            )
            fig.update_layout(
                height=300, showlegend=False, coloraxis_showscale=False,
                **_chart_layout(margin=dict(t=44, b=50, l=0, r=0)),
            )
            fig.update_xaxes(tickangle=-45, tickfont_size=10)
            st.plotly_chart(fig, use_container_width=True)

    with r1c2:
        if vol.get("by_dow"):
            ddf = pd.DataFrame(vol["by_dow"])
            fig = px.bar(
                ddf, x="day", y="n",
                title="Arrivals by Day of Week",
                labels={"day": "Day", "n": "Visits"},
                color_discrete_sequence=[CIHI_TEAL],
            )
            fig.update_layout(
                height=300,
                **_chart_layout(margin=dict(t=44, b=20, l=0, r=0)),
            )
            st.plotly_chart(fig, use_container_width=True)

    if vol.get("heatmap_hour_dow"):
        st.markdown(
            "<div style='font-size:0.85rem;font-weight:700;color:#003865;"
            "margin:8px 0 4px'>Arrival Heatmap — Hour × Day of Week</div>",
            unsafe_allow_html=True,
        )
        st.caption("Average visits per cell across the period")
        hmap_df = pd.DataFrame(vol["heatmap_hour_dow"])
        dow_order = ["Monday", "Tuesday", "Wednesday", "Thursday",
                     "Friday", "Saturday", "Sunday"]
        pivot = hmap_df.pivot_table(
            index="arrival_dow", columns="arrival_hour", values="n",
            aggfunc="mean",
        ).reindex(dow_order)
        fig = px.imshow(
            pivot,
            labels=dict(x="Hour of Day", y="Day of Week", color="Avg Visits"),
            color_continuous_scale=[[0, "#EEF5FF"], [0.5, CIHI_TEAL], [1, CIHI_NAVY]],
            title="Arrival Intensity — Hour × Day of Week",
            aspect="auto",
        )
        fig.update_layout(height=320, margin=dict(t=44, b=20, l=0, r=0))
        st.plotly_chart(fig, use_container_width=True)

    r2c1, r2c2 = st.columns(2)
    with r2c1:
        if vol.get("by_acuity"):
            adf = pd.DataFrame(vol["by_acuity"])
            adf["label"] = adf["level"].apply(lambda x: f"Acuity {x}")
            fig = px.pie(
                adf, names="label", values="n",
                title="Acuity Mix",
                color="label",
                color_discrete_map={f"Acuity {k}": v for k, v in ACU_CLR.items()},
            )
            fig.update_layout(
                height=300,
                margin=dict(t=44, b=20, l=0, r=0),
                legend=dict(font=dict(size=11)),
            )
            fig.update_traces(textinfo="percent+label", textfont_size=11)
            st.plotly_chart(fig, use_container_width=True)

    with r2c2:
        if vol.get("by_disposition"):
            ddf = pd.DataFrame(vol["by_disposition"])
            fig = px.bar(
                ddf, x="dispo", y="n",
                title="Disposition Mix",
                labels={"dispo": "Disposition", "n": "Visits"},
                color="dispo",
                color_discrete_map=DISPO_CLR,
            )
            fig.update_layout(
                height=300, showlegend=False,
                **_chart_layout(margin=dict(t=44, b=20, l=0, r=0)),
            )
            st.plotly_chart(fig, use_container_width=True)

    if vol.get("by_arrival_mode"):
        mdf = pd.DataFrame(vol["by_arrival_mode"])
        fig = px.bar(
            mdf, x="n", y="mode", orientation="h",
            title="Arrivals by Mode",
            labels={"n": "Visits", "mode": ""},
            color_discrete_sequence=[CIHI_TEAL],
        )
        fig.update_layout(
            height=max(200, len(mdf) * 44),
            **_chart_layout(margin=dict(t=44, b=20, l=0, r=0)),
        )
        st.plotly_chart(fig, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════════
# TAB 5 — BENCHMARKS
# ════════════════════════════════════════════════════════════════════════════════
with tab5:
    st.markdown(
        "<div style='font-size:1rem;font-weight:700;color:#003865;"
        "padding:6px 0 2px;border-bottom:2px solid #009CBD;margin-bottom:12px'>"
        "Performance Benchmarks</div>",
        unsafe_allow_html=True,
    )
    st.caption("% of patients meeting key time targets")

    if not bm:
        st.info("Benchmark metrics require triage, physician eval and departure timestamps.")
    else:
        b_items = [
            ("triage_within_15min",    "Triaged within 15 min",
             CIHI_TEAL,   95,  "CTAS target"),
            ("physician_within_30min", "Physician within 30 min",
             CIHI_GREEN,  80,  "CTAS target"),
            ("physician_within_60min", "Physician within 60 min",
             CIHI_NAVY,   95,  "CTAS target"),
            ("los_within_4hr",         "LOS within 4 hours",
             CIHI_GOLD,   90,  "CIHI standard"),
            ("los_within_6hr",         "LOS within 6 hours",
             CIHI_PURPLE, 98,  "CIHI standard"),
            ("boarding_under_60min",   "Boarding < 60 min",
             CIHI_RED,    80,  "Operational target"),
        ]

        cols = st.columns(3)
        for i, (key, label, color, target, source) in enumerate(b_items):
            if key not in bm:
                continue
            val  = bm[key]
            pct  = val["pct"]
            n    = val["n"]
            met_target = pct >= target

            status_color = CIHI_GREEN if met_target else (
                CIHI_GOLD if pct >= target * 0.9 else CIHI_RED
            )
            status_label = "✓ On target" if met_target else (
                "⚠ Near target" if pct >= target * 0.9 else "✗ Below target"
            )
            bar_fill = min(pct, 100)
            target_pos = min(target, 100)

            cols[i % 3].markdown(
                f"""
                <div style='background:#fff;border:1px solid #e0e4ea;border-radius:8px;
                            padding:18px 16px;margin-bottom:14px;
                            border-top:4px solid {color};
                            box-shadow:0 2px 6px rgba(0,0,0,0.05)'>
                  <div style='font-size:0.68rem;font-weight:700;letter-spacing:0.06em;
                              text-transform:uppercase;color:#767676;margin-bottom:8px'>
                    {label}
                  </div>
                  <div style='display:flex;align-items:baseline;gap:8px'>
                    <span style='font-size:2.1rem;font-weight:800;
                                 color:{color};line-height:1'>{pct}%</span>
                    <span style='font-size:0.7rem;color:{status_color};
                                 font-weight:700'>{status_label}</span>
                  </div>
                  <div style='font-size:0.68rem;color:#9ca3af;margin:4px 0 10px'>
                    {n:,} patients &nbsp;·&nbsp; {source}
                  </div>
                  <div style='position:relative;background:#F4F4F4;
                              border-radius:4px;height:8px;overflow:visible'>
                    <div style='background:{color};width:{bar_fill}%;
                                height:100%;border-radius:4px;
                                transition:width 0.4s'></div>
                    <div style='position:absolute;left:{target_pos}%;top:-4px;
                                width:2px;height:16px;background:#404040;
                                border-radius:1px' title='Target: {target}%'></div>
                  </div>
                  <div style='display:flex;justify-content:flex-end;
                              font-size:0.63rem;color:#9ca3af;margin-top:4px'>
                    Target: {target}%
                  </div>
                </div>
                """,
                unsafe_allow_html=True,
            )

        # Physician within 60 min by acuity
        if bm.get("physician_60min_by_acuity"):
            st.markdown(
                "<div style='font-size:0.85rem;font-weight:700;color:#003865;"
                "margin:16px 0 4px;padding-bottom:4px;border-bottom:1px solid #E8EDF2'>"
                "Physician Contact within 60 min — by Acuity Level</div>",
                unsafe_allow_html=True,
            )
            acu_bm = bm["physician_60min_by_acuity"]
            bm_data = [
                {"Acuity": f"Acuity {a}",
                 "% Met": acu_bm[a]["pct"],
                 "N met": acu_bm[a]["n"],
                 "color": ACU_CLR[a]}
                for a in [1, 2, 3, 4, 5] if a in acu_bm
            ]
            if bm_data:
                fig = go.Figure()
                for row in bm_data:
                    fig.add_trace(go.Bar(
                        name=row["Acuity"], x=[row["Acuity"]],
                        y=[row["% Met"]], marker_color=row["color"],
                        text=[f"{row['% Met']}%"], textposition="outside",
                    ))
                fig.add_hline(
                    y=95, line_dash="dash", line_color="#404040",
                    annotation_text="95% target",
                    annotation_position="right",
                    annotation_font=dict(size=11, color="#404040"),
                )
                fig.update_layout(
                    height=330, showlegend=False,
                    **_chart_layout(
                        margin=dict(t=20, b=20, l=0, r=60),
                        yaxis=dict(title="%", range=[0, 115],
                                   gridcolor="#E8EDF2"),
                    ),
                )
                st.plotly_chart(fig, use_container_width=True)


# ════════════════════════════════════════════════════════════════════════════════
# TAB 6 — NEIGHBOURHOOD CONTEXT
# ════════════════════════════════════════════════════════════════════════════════
with tab6:
    st.markdown(
        "<div style='font-size:1rem;font-weight:700;color:#003865;"
        "padding:6px 0 2px;border-bottom:2px solid #009CBD;margin-bottom:12px'>"
        "Neighbourhood Context</div>",
        unsafe_allow_html=True,
    )

    cfg = st.session_state.get("edflow_config", {})

    if not cfg.get("postal_code"):
        st.info(
            "No facility location configured. "
            "Go to **⚙️ Facility Settings** (sidebar) to enter your ED's postal code."
        )
        if st.button("⚙️ Go to Settings", key="ctx_settings_btn"):
            st.switch_page("pages/3_Settings.py")
    else:
        postal_code    = cfg["postal_code"]
        province       = cfg.get("province", "Manitoba")
        ed_name        = cfg.get("ed_name", postal_code)
        default_radius = float(cfg.get("default_radius_km", 5))

        radius_km = st.slider(
            "Neighbourhood radius (km)",
            min_value=1, max_value=25,
            value=int(default_radius), step=1,
            help="Radius around the ED used to count nearby healthcare facilities",
            key="ctx_radius",
        )

        st.caption(
            f"Facility: **{ed_name}** &nbsp;·&nbsp; "
            f"Postal code: **{postal_code}** &nbsp;·&nbsp; "
            f"Province: **{province}** &nbsp;·&nbsp; "
            f"Radius: **{radius_km} km**",
            unsafe_allow_html=True,
        )

        with st.spinner("Fetching neighbourhood data…"):
            ctx = cached_context(postal_code, province, float(radius_km))

        loc  = ctx.get("location", {})
        fac  = ctx.get("facilities", {})
        demo = ctx.get("demographics", {})

        if "error" in loc:
            st.error(
                f"Could not geocode **{postal_code}**: {loc['error']}. "
                "Check the postal code in Settings."
            )
        else:
            # ── Demographics ──────────────────────────────────────────────────
            st.markdown(
                "<div style='font-size:0.85rem;font-weight:700;color:#003865;"
                "margin:4px 0 8px;padding-bottom:3px;border-bottom:1px solid #E8EDF2'>"
                "Census Demographics — Municipality (Statistics Canada 2021)</div>",
                unsafe_allow_html=True,
            )
            if "error" in demo:
                st.warning(f"Demographics unavailable: {demo['error']}")
            else:
                # Row 1 — population & age
                d1, d2, d3, d4, d5 = st.columns(5)
                pop = demo.get("total_population")
                d1.metric("Total Population",
                          f"{pop:,}" if pop else "—")
                d2.metric("Median Age",
                          f"{demo.get('median_age', '—')} yrs")
                d3.metric("Seniors (65+)",
                          f"{demo.get('pct_seniors', '—')}%" if demo.get('pct_seniors') else "—",
                          delta=f"{demo.get('n_seniors', 0):,} people" if demo.get('n_seniors') else None,
                          delta_color="off")
                d4.metric("Children (0–14)",
                          f"{demo.get('pct_children', '—')}%" if demo.get('pct_children') else "—",
                          delta=f"{demo.get('n_children', 0):,} people" if demo.get('n_children') else None,
                          delta_color="off")
                d5.metric("Dependency Ratio",
                          f"{demo.get('dependency_ratio', '—')}" if demo.get('dependency_ratio') else "—",
                          help="(Seniors + Children) per 100 working-age adults (15–64)")

                st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

                # Row 2 — social determinants
                st.markdown(
                    "<div style='font-size:0.75rem;font-weight:700;color:#767676;"
                    "text-transform:uppercase;letter-spacing:0.05em;"
                    "margin-bottom:6px'>Social Determinants of Health</div>",
                    unsafe_allow_html=True,
                )
                s1, s2, s3, s4 = st.columns(4)

                low_inc = demo.get("pct_low_income")
                s1.metric("Low Income (LIM-AT)",
                          f"{low_inc}%" if low_inc is not None else "—",
                          help="% of persons below the Low-income Measure after tax")

                unemp = demo.get("unemployment_rate")
                s2.metric("Unemployment Rate",
                          f"{unemp}%" if unemp is not None else "—")

                hs = demo.get("pct_housing_stressed")
                s3.metric("Housing Stressed",
                          f"{hs}%" if hs is not None else "—",
                          help="% of households spending 30%+ of income on shelter")

                rent = demo.get("pct_renters")
                s4.metric("Renters",
                          f"{rent}%" if rent is not None else "—",
                          help="% of occupied dwellings that are rented")

                st.caption(demo.get("source", ""))

            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

            # ── Facility counts ───────────────────────────────────────────────
            st.markdown(
                f"<div style='font-size:0.85rem;font-weight:700;color:#003865;"
                f"margin:4px 0 8px;padding-bottom:3px;border-bottom:1px solid #E8EDF2'>"
                f"Nearby Healthcare Facilities — within {radius_km} km "
                f"(OpenStreetMap)</div>",
                unsafe_allow_html=True,
            )
            FACILITY_LABELS = {
                "urgent_care":           ("Urgent Care / Clinics",  CIHI_TEAL),
                "ltc_nursing_home":      ("LTC / Nursing Homes",    CIHI_PURPLE),
                "family_doctor":         ("Family Doctors",         CIHI_GREEN),
                "pharmacy":              ("Pharmacies",             CIHI_GOLD),
                "hospital":              ("Other Hospitals",        CIHI_NAVY),
                "mental_health":         ("Mental Health / Addictions", "#6B7280"),
                "community_health_centre":("Community Health Centres", CIHI_TEAL),
                "dialysis":              ("Dialysis Centres",       "#0891B2"),
                "palliative":            ("Palliative / Hospice",   "#9D174D"),
            }
            if "error" in fac:
                st.warning(f"Facility data unavailable: {fac['error']}")
            else:
                counts = fac.get("counts", {})

                # Row 1 — primary access alternatives (5 cols)
                st.markdown(
                    "<div style='font-size:0.75rem;font-weight:700;color:#767676;"
                    "text-transform:uppercase;letter-spacing:0.05em;"
                    "margin-bottom:6px'>Primary Access & Alternatives</div>",
                    unsafe_allow_html=True,
                )
                row1_keys = ["urgent_care", "ltc_nursing_home", "family_doctor",
                             "pharmacy", "hospital"]
                f1, f2, f3, f4, f5 = st.columns(5)
                for col_widget, key in zip([f1, f2, f3, f4, f5], row1_keys):
                    label, color = FACILITY_LABELS[key]
                    count = counts.get(key, 0)
                    col_widget.markdown(
                        f"<div style='background:#fff;border:1px solid #e0e4ea;"
                        f"border-top:3px solid {color};border-radius:6px;"
                        f"padding:12px 14px;text-align:center;"
                        f"box-shadow:0 1px 4px rgba(0,0,0,0.05)'>"
                        f"<div style='font-size:0.62rem;font-weight:700;"
                        f"letter-spacing:0.04em;text-transform:uppercase;"
                        f"color:#767676;margin-bottom:5px'>{label}</div>"
                        f"<div style='font-size:1.8rem;font-weight:800;"
                        f"color:{color};line-height:1'>{count}</div>"
                        f"<div style='font-size:0.62rem;color:#9ca3af;margin-top:3px'>"
                        f"within {radius_km} km</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

                st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)

                # Row 2 — specialised & deflection services (4 cols)
                st.markdown(
                    "<div style='font-size:0.75rem;font-weight:700;color:#767676;"
                    "text-transform:uppercase;letter-spacing:0.05em;"
                    "margin-bottom:6px'>Specialised & Deflection Services</div>",
                    unsafe_allow_html=True,
                )
                row2_keys = ["mental_health", "community_health_centre",
                             "dialysis", "palliative"]
                g1, g2, g3, g4 = st.columns(4)
                for col_widget, key in zip([g1, g2, g3, g4], row2_keys):
                    label, color = FACILITY_LABELS[key]
                    count = counts.get(key, 0)
                    col_widget.markdown(
                        f"<div style='background:#fff;border:1px solid #e0e4ea;"
                        f"border-top:3px solid {color};border-radius:6px;"
                        f"padding:12px 14px;text-align:center;"
                        f"box-shadow:0 1px 4px rgba(0,0,0,0.05)'>"
                        f"<div style='font-size:0.62rem;font-weight:700;"
                        f"letter-spacing:0.04em;text-transform:uppercase;"
                        f"color:#767676;margin-bottom:5px'>{label}</div>"
                        f"<div style='font-size:1.8rem;font-weight:800;"
                        f"color:{color};line-height:1'>{count}</div>"
                        f"<div style='font-size:0.62rem;color:#9ca3af;margin-top:3px'>"
                        f"within {radius_km} km</div>"
                        f"</div>",
                        unsafe_allow_html=True,
                    )

            # ── Map ───────────────────────────────────────────────────────────
            facilities_list = fac.get("facilities", [])
            if facilities_list:
                st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
                st.markdown(
                    "<div style='font-size:0.85rem;font-weight:700;color:#003865;"
                    "margin:4px 0 8px;padding-bottom:3px;border-bottom:1px solid #E8EDF2'>"
                    "Facility Map</div>",
                    unsafe_allow_html=True,
                )
                MAP_LABELS = {k: v[0] for k, v in FACILITY_LABELS.items()}
                fac_df = pd.DataFrame(facilities_list)
                fac_df["type_label"] = fac_df["category"].map(MAP_LABELS).fillna("Other")
                ed_row = pd.DataFrame([{
                    "name": ed_name, "category": "_ed",
                    "lat": loc["lat"], "lng": loc["lng"],
                    "type_label": "This ED",
                }])
                plot_df = pd.concat([ed_row, fac_df], ignore_index=True)

                fig_map = px.scatter_mapbox(
                    plot_df, lat="lat", lon="lng",
                    color="type_label", hover_name="name",
                    color_discrete_map={
                        "This ED":                    CIHI_RED,
                        "Urgent Care / Clinics":      CIHI_TEAL,
                        "LTC / Nursing Homes":        CIHI_PURPLE,
                        "Family Doctors":             CIHI_GREEN,
                        "Pharmacies":                 CIHI_GOLD,
                        "Other Hospitals":            CIHI_NAVY,
                        "Mental Health / Addictions": "#6B7280",
                        "Community Health Centres":   CIHI_TEAL,
                        "Dialysis Centres":           "#0891B2",
                        "Palliative / Hospice":       "#9D174D",
                    },
                    zoom=11, height=460,
                    mapbox_style="carto-positron",
                )
                fig_map.update_layout(
                    margin=dict(t=0, b=0, l=0, r=0),
                    legend=dict(orientation="h", yanchor="bottom", y=1.01,
                                font=dict(size=11)),
                )
                st.plotly_chart(fig_map, use_container_width=True)

            st.markdown(
                "<div style='font-size:0.68rem;color:#9ca3af;margin-top:8px'>"
                "Demographics: Statistics Canada, Census 2021. &nbsp;"
                "Facility locations: OpenStreetMap contributors (ODbL). &nbsp;"
                "Geocoding: Nominatim / OpenStreetMap."
                "</div>",
                unsafe_allow_html=True,
            )
