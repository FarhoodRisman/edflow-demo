"""
pages/3_Settings.py
EDflow — ED facility configuration.
Stores location settings in session state and a local JSON config file
so they survive page navigation within a session.
"""

import json
import streamlit as st
from pathlib import Path

from edflow.context import PROVINCE_CODES, compute_context

st.set_page_config(
    page_title="EDflow — Settings",
    page_icon="⚙️",
    layout="wide",
)

st.markdown("""
<style>
html, body, [class*="css"] { font-family: "Segoe UI", Arial, sans-serif; }
.stApp { background-color: #f4f6f9; }
.block-container { padding-top: 1rem; }
[data-testid="stSidebar"] { background-color: #003865; }
[data-testid="stSidebar"] * { color: #fff !important; }
[data-testid="stSidebar"] .stButton > button {
    background-color: rgba(255,255,255,0.15) !important;
    color: #fff !important;
    border: 1px solid rgba(255,255,255,0.3) !important;
}
.stButton > button[kind="primary"] {
    background-color: #003865 !important;
    border: none !important;
    font-weight: 700 !important;
}
.stButton > button[kind="primary"]:hover { background-color: #00497f !important; }
[data-testid="metric-container"] {
    background: #fff;
    border: 1px solid #e0e4ea;
    border-top: 3px solid #009CBD;
    border-radius: 6px;
    padding: 14px 16px !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.06);
}
[data-testid="stMetricValue"] {
    font-size: 1.4rem !important;
    font-weight: 700 !important;
    color: #003865 !important;
}
[data-testid="stAlert"] p,
[data-testid="stAlert"] span,
[data-testid="stAlert"] li,
[data-testid="stAlert"] strong {
    color: #1a1a1a !important;
}
.stApp .block-container p,
.stApp .block-container span,
.stApp .block-container li {
    color: #1a1a1a;
}
</style>
""", unsafe_allow_html=True)

# ── Config file path ──────────────────────────────────────────────────────────
CONFIG_PATH = Path(".edflow_config.json")

def load_config() -> dict:
    if CONFIG_PATH.exists():
        try:
            return json.loads(CONFIG_PATH.read_text())
        except Exception:
            pass
    return {}

def save_config(cfg: dict):
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2))
    except Exception:
        pass

# ── Initialise from file if session empty ─────────────────────────────────────
if "edflow_config" not in st.session_state:
    st.session_state["edflow_config"] = load_config()

cfg = st.session_state["edflow_config"]

# ── Sidebar nav ───────────────────────────────────────────────────────────────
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
    if st.button("← Dashboard", use_container_width=True):
        st.switch_page("pages/1_Dashboard.py")
    if st.button("← Upload / Data", use_container_width=True):
        st.switch_page("pages/2_Upload.py")

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='background:#003865;border-radius:8px;padding:18px 24px;"
    "margin-bottom:20px'>"
    "<div style='color:#fff;font-size:1.2rem;font-weight:800;"
    "letter-spacing:0.01em'>⚙️ Facility Settings</div>"
    "<div style='color:rgba(255,255,255,0.65);font-size:0.78rem;margin-top:3px'>"
    "Configure your ED's location for neighbourhood context analysis</div>"
    "</div>",
    unsafe_allow_html=True,
)

# ── Form ──────────────────────────────────────────────────────────────────────
st.markdown(
    "<div style='font-size:0.9rem;font-weight:700;color:#003865;"
    "border-bottom:2px solid #009CBD;padding-bottom:4px;margin-bottom:16px'>"
    "Emergency Department Location</div>",
    unsafe_allow_html=True,
)

col_a, col_b = st.columns(2)

with col_a:
    ed_name = st.text_input(
        "Facility name",
        value=cfg.get("ed_name", ""),
        placeholder="e.g. Health Sciences Centre — Winnipeg",
    )
    postal_code = st.text_input(
        "Postal code",
        value=cfg.get("postal_code", ""),
        placeholder="e.g. R3A 1R9",
        help="Canadian postal code for the ED building. Used to geocode the facility "
             "and pull neighbourhood data.",
    )

with col_b:
    province = st.selectbox(
        "Province / Territory",
        options=sorted(PROVINCE_CODES.keys()),
        index=sorted(PROVINCE_CODES.keys()).index(cfg.get("province", "Manitoba"))
              if cfg.get("province") in PROVINCE_CODES else
              sorted(PROVINCE_CODES.keys()).index("Manitoba"),
    )
    default_radius = st.slider(
        "Default neighbourhood radius (km)",
        min_value=1, max_value=25,
        value=cfg.get("default_radius_km", 5),
        step=1,
        help="Radius used to count nearby healthcare facilities. "
             "Can also be adjusted on the Dashboard.",
    )

st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)

save_col, test_col, _ = st.columns([1, 1, 3])

with save_col:
    save_clicked = st.button("💾 Save settings", type="primary",
                             use_container_width=True)
with test_col:
    test_clicked = st.button("🔍 Test & preview", use_container_width=True)

# ── Save ──────────────────────────────────────────────────────────────────────
if save_clicked:
    if not postal_code.strip():
        st.error("Please enter a postal code before saving.")
    else:
        new_cfg = {
            "ed_name":          ed_name.strip(),
            "postal_code":      postal_code.strip().upper(),
            "province":         province,
            "default_radius_km": default_radius,
        }
        st.session_state["edflow_config"] = new_cfg
        # Clear cached context so dashboard re-fetches with new location
        st.session_state.pop("edflow_context_cache", None)
        save_config(new_cfg)
        st.success(f"Settings saved — {postal_code.strip().upper()}, {province}")

# ── Test & Preview ────────────────────────────────────────────────────────────
if test_clicked:
    if not postal_code.strip():
        st.error("Enter a postal code first.")
    else:
        with st.spinner("Geocoding and fetching neighbourhood data…"):
            ctx = compute_context(
                postal_code.strip(), province, radius_km=float(default_radius)
            )

        loc   = ctx.get("location", {})
        fac   = ctx.get("facilities", {})
        demo  = ctx.get("demographics", {})

        # ── Location result ───────────────────────────────────────────────────
        st.markdown(
            "<div style='font-size:0.9rem;font-weight:700;color:#003865;"
            "border-bottom:2px solid #009CBD;padding-bottom:4px;margin:20px 0 12px'>"
            "Location Preview</div>",
            unsafe_allow_html=True,
        )

        if "error" in loc:
            st.error(f"Geocoding failed: {loc['error']}")
        else:
            lc1, lc2, lc3 = st.columns(3)
            lc1.metric("Latitude",  f"{loc['lat']:.5f}")
            lc2.metric("Longitude", f"{loc['lng']:.5f}")
            lc3.metric("City",      loc.get("city") or "—")
            st.caption(loc.get("display_name", ""))

        # ── Facility counts ───────────────────────────────────────────────────
        st.markdown(
            f"<div style='font-size:0.9rem;font-weight:700;color:#003865;"
            f"border-bottom:2px solid #009CBD;padding-bottom:4px;margin:20px 0 12px'>"
            f"Nearby Facilities (within {default_radius} km)</div>",
            unsafe_allow_html=True,
        )

        if "error" in fac:
            st.warning(f"Facility data unavailable: {fac['error']}")
        else:
            counts = fac.get("counts", {})
            fc1, fc2, fc3, fc4, fc5 = st.columns(5)
            fc1.metric("Urgent Care / Clinics", counts.get("urgent_care",    0))
            fc2.metric("LTC / Nursing Homes",   counts.get("ltc_nursing_home", 0))
            fc3.metric("Family Doctors",         counts.get("family_doctor",  0))
            fc4.metric("Pharmacies",             counts.get("pharmacy",       0))
            fc5.metric("Other Hospitals",        counts.get("hospital",       0))

        # ── Demographics ──────────────────────────────────────────────────────
        st.markdown(
            "<div style='font-size:0.9rem;font-weight:700;color:#003865;"
            "border-bottom:2px solid #009CBD;padding-bottom:4px;margin:20px 0 12px'>"
            "Census Demographics — Municipality</div>",
            unsafe_allow_html=True,
        )

        if "error" in demo:
            st.warning(f"Demographics unavailable: {demo['error']}")
            if "dguid" in demo:
                st.caption(f"DGUID found: {demo['dguid']} — but Census Profile parse failed.")
        else:
            dc1, dc2, dc3, dc4, dc5 = st.columns(5)
            pop = demo.get("total_population")
            dc1.metric("Total Population",   f"{pop:,}" if pop else "—")
            dc2.metric("Median Age",         f"{demo.get('median_age', '—')} yrs")
            dc3.metric("Seniors (65+)",
                       f"{demo.get('pct_seniors', '—')}%" if demo.get('pct_seniors') else "—",
                       delta=f"{demo.get('n_seniors', 0):,} people" if demo.get('n_seniors') else None,
                       delta_color="off")
            dc4.metric("Children (0–14)",
                       f"{demo.get('pct_children', '—')}%" if demo.get('pct_children') else "—",
                       delta=f"{demo.get('n_children', 0):,} people" if demo.get('n_children') else None,
                       delta_color="off")
            dc5.metric("Dependency Ratio",
                       f"{demo.get('dependency_ratio', '—')}" if demo.get('dependency_ratio') else "—")

            st.markdown("<div style='height:6px'></div>", unsafe_allow_html=True)
            s1, s2, s3, s4 = st.columns(4)
            low = demo.get("pct_low_income")
            s1.metric("Low Income (LIM-AT)",  f"{low}%"  if low  is not None else "—")
            unemp = demo.get("unemployment_rate")
            s2.metric("Unemployment Rate",    f"{unemp}%" if unemp is not None else "—")
            hs = demo.get("pct_housing_stressed")
            s3.metric("Housing Stressed",     f"{hs}%"   if hs   is not None else "—")
            rent = demo.get("pct_renters")
            s4.metric("Renters",              f"{rent}%" if rent  is not None else "—")
            st.caption(demo.get("source", ""))

# ── Current saved config summary ─────────────────────────────────────────────
if cfg:
    st.markdown("---")
    st.markdown(
        "<div style='font-size:0.75rem;color:#767676'>"
        f"<strong>Current saved configuration:</strong> "
        f"{cfg.get('ed_name') or 'Unnamed facility'} &nbsp;·&nbsp; "
        f"{cfg.get('postal_code', '—')} &nbsp;·&nbsp; "
        f"{cfg.get('province', '—')} &nbsp;·&nbsp; "
        f"Radius: {cfg.get('default_radius_km', 5)} km"
        "</div>",
        unsafe_allow_html=True,
    )
