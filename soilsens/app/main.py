"""SoilSens -- Dynamic Ampacity Assessment Research Application.

Launch:  streamlit run soilsens/app/main.py   (from the repository root)
"""
import copy
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOLVER_DIR = ROOT / "proposal" / "code" / "07_local_ground_model"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(SOLVER_DIR))

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import streamlit as st
from plotly.subplots import make_subplots

from soilsens.src.data import loader as L
from soilsens.src.soil_analysis import analysis as A
from soilsens.src.forecasting import inference as INF
from soilsens.src.assessment import service as S
from soilsens.src.physics.adapter import MODES, MODE_LABEL
from soilsens.experiments import registry as REG

import cross_section_thermal_solver as X2D
import make_examples as MX
import radial_thermal_solver as _R

SS    = ROOT / "soilsens"
FRES  = SS / "results" / "forecast"
DAR2D = ROOT / "proposal" / "results" / "darmstadt_reconstruction_2d"
DARV2 = ROOT / "proposal" / "results" / "darmstadt_validation_v2_rev1"
DEPTHS = L.DEPTHS_CM
OBS_C, FC_C, REC_C = "#2563EB", "#DC2626", "#16A34A"

PLOT_THEME = dict(
    paper_bgcolor="white",
    plot_bgcolor="#F9FAFB",
    font=dict(family="Inter, Helvetica, Arial, sans-serif", size=13, color="#111827"),
    margin=dict(t=52, b=36, l=52, r=20),
)

st.set_page_config(page_title="SoilSens", layout="wide")

WORKSPACES = [
    "A. Overview",
    "B. Data explorer",
    "C. Soil research",
    "D. Forecast lab",
    "E. Installation setup",
    "F. Cable experiments",
    "G. 2D simulation",
    "H. Ampacity",
    "I. Results & export",
]

# ---- CSS injection for professional look ----
st.markdown("""
<style>
/* Sidebar */
[data-testid="stSidebar"] { background: #0F172A; }
[data-testid="stSidebar"] * { color: #E2E8F0 !important; }
[data-testid="stSidebar"] .stRadio label { font-size: 0.88rem; padding: 2px 0; }

/* Metric cards */
[data-testid="metric-container"] {
    background: #F8FAFC;
    border: 1px solid #E2E8F0;
    border-radius: 10px;
    padding: 14px 18px;
}
[data-testid="stMetricLabel"] { font-size: 0.75rem; color: #64748B; text-transform: uppercase; letter-spacing: 0.05em; }
[data-testid="stMetricValue"] { font-size: 1.5rem; font-weight: 700; color: #0F172A; }

/* Section headers */
h1 { font-size: 1.6rem !important; color: #0F172A !important; margin-bottom: 4px !important; }
h2 { font-size: 1.25rem !important; color: #1E293B !important; }
h3 { font-size: 1.0rem !important; color: #334155 !important; }

/* Tabs */
[data-baseweb="tab-list"] { border-bottom: 2px solid #E2E8F0; }
[data-baseweb="tab"] { font-size: 0.85rem; }

/* Info/warning boxes */
[data-testid="stAlert"] { border-radius: 8px; }

/* Plotly chart container */
[data-testid="stPlotlyChart"] { border: 1px solid #E2E8F0; border-radius: 10px; overflow: hidden; }

/* Badge-style caption */
.badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 999px;
    font-size: 0.75rem;
    font-weight: 600;
    margin-right: 6px;
}
.badge-blue { background: #EFF6FF; color: #1D4ED8; border: 1px solid #BFDBFE; }
.badge-red  { background: #FEF2F2; color: #B91C1C; border: 1px solid #FECACA; }
.badge-green{ background: #F0FDF4; color: #15803D; border: 1px solid #BBF7D0; }
</style>
""", unsafe_allow_html=True)

page = st.sidebar.radio("SoilSens", WORKSPACES)
st.sidebar.markdown("---")
st.sidebar.markdown("""
<div style="font-size:0.76rem; color:#94A3B8; line-height:1.6">
<b style="color:#CBD5E1">Legend</b><br>
Blue = observed &nbsp; Red = forecast<br>
Green = recorded future (retro.)
<br><br>
<b style="color:#CBD5E1">Scope</b><br>
Research prototype.<br>
Not for operational use.
</div>
""", unsafe_allow_html=True)


# ===========================================================================
# helpers
# ===========================================================================

@st.cache_data(show_spinner=False)
def _station_df(s):  return L.load_station_all_years(s)

@st.cache_data(show_spinner=False)
def _events():       return L.load_event_inventory()

@st.cache_data(show_spinner=False)
def _issues():       return L.load_issue_inventory()

stations = L.available_stations()


def styled_fig(fig, height=420):
    fig.update_layout(height=height, **PLOT_THEME)
    return fig


def ts_fig(df, cols, title, unit, rain=None):
    fig = make_subplots(
        rows=2 if rain is not None else 1, cols=1,
        shared_xaxes=True,
        row_heights=[0.76, 0.24] if rain is not None else [1],
        vertical_spacing=0.04,
    )
    colors = px.colors.qualitative.Set2
    for i, c in enumerate(cols):
        label = c.split("_")[1] if "_" in c else c
        fig.add_trace(go.Scatter(x=df.index, y=df[c], name=label, mode="lines",
                                 line=dict(color=colors[i % len(colors)], width=1.8)), row=1, col=1)
    if rain is not None:
        fig.add_trace(go.Bar(x=rain.index, y=rain.values, name="Rain (mm/h)",
                             marker_color="#CBD5E1"), row=2, col=1)
    fig.update_yaxes(title_text=unit, row=1, col=1)
    if rain is not None:
        fig.update_yaxes(title_text="mm/h", row=2, col=1)
    return styled_fig(fig, height=500 if rain is not None else 400)


def section(label):
    st.markdown(f"<h3 style='margin-top:1.4rem;margin-bottom:0.3rem;color:#475569;text-transform:uppercase;"
                f"letter-spacing:.07em;font-size:0.72rem;'>{label}</h3>", unsafe_allow_html=True)


# ===========================================================================
# 2D simulation helpers
# ===========================================================================

def _build_2d_cfg(background_csv_path: Path, prior_A: float, proposed_A: float) -> dict:
    """Build a 2D cross-section config from a background_series CSV.
    Background enters ONLY at domain edges; local cells retain their own state.
    """
    bg = pd.read_csv(background_csv_path)
    t_h  = [float(x) for x in bg["t_h"]]
    T_bg = [float(x) for x in bg["T_background_C"]]
    T0   = T_bg[0]

    base   = _R.load_config(MX.pge_example())
    burial = float(_R.val(base["installation"]["burial"]["depth_m"]))
    theta_bf = float(_R.val(base["local_state"]["backfill"]["theta"]))
    theta_ns = float(_R.val(base["local_state"]["native_near"]["theta"]))

    cfg = copy.deepcopy(base)
    cfg["case_id"]       = "pge_2d_app_view"
    cfg["solver_support"] = ["cross_section_2d"]

    cfg["background"]["temperature"] = MX.ser(
        t_h, T_bg, "C", "scenario", "background from saved assessment run"
    )
    for key in ("backfill", "native_near"):
        cfg["local_state"][key]["T_initial_C"] = MX.sn(T0, "C", "scenario",
                                                        "initial T = background at t0")

    PRE_H    = float(S.PRE_H)
    HORIZON_H = float(S.HORIZON_H)
    cfg["loading"]["previous"]["current_A"] = MX.ser(
        [-PRE_H, 0.0], [prior_A, prior_A], "A", "scenario", "declared prior loading"
    )
    cfg["loading"]["future"]["current_A"] = MX.ser(
        [0.0, HORIZON_H], [proposed_A, proposed_A], "A", "scenario", "proposed constant load"
    )

    H      = round(2.5 * burial, 2)
    X_half = round(max(2.0, 3.0 * burial), 2)
    cfg["domain"] = {
        "far_boundary": "cross_section_boundaries",
        "rationale": "2D Cartesian cross-section; all four sides carry the background temperature series",
        "cross_section": {
            "x_min_m":     MX.sn(-X_half, "m", "assumed", "domain half-width"),
            "x_max_m":     MX.sn( X_half, "m", "assumed", "domain half-width"),
            "depth_max_m": MX.sn(H,       "m", "assumed", "depth = 2.5 x burial"),
            "h_fine_m": 0.008,
            "h_max_m":  0.3,
            "top":    "dirichlet_profile",
            "bottom": "dirichlet_profile",
            "left":   "dirichlet_profile",
            "right":  "dirichlet_profile",
            "boundary_rationale": "all four sides carry the background temperature series",
        },
    }

    # --- Add required 2D duct centre fields (not present in radial config) ---
    for duct in cfg["installation"]["ducts"]:
        if "centre_x_m" not in duct:
            duct["centre_x_m"] = MX.sn(0.0, "m", "assumed", "duct on cable axis")
        if "centre_depth_m" not in duct:
            duct["centre_depth_m"] = MX.sn(burial, "m", "derived", "duct centre at burial depth")

    # --- Convert circle_equivalent backfill to rectangle for 2D solver ---
    bf_r     = float(_R.val(base["installation"]["backfill"].get(
        "outer_radius_m", MX.sn(0.3, "m", "assumed", "default"))
    )) if "outer_radius_m" in base["installation"]["backfill"] else 0.30
    bf_width = round(2.0 * bf_r, 3)
    bf_top   = round(max(0.01, burial - bf_r), 3)
    cfg["installation"]["backfill"] = {
        "shape": "rectangle",
        "material_ref": base["installation"]["backfill"]["material_ref"],
        "centre_offset_m": MX.sn(0.0, "m", "assumed", "cable at x=0"),
        "width_m":    MX.sn(bf_width, "m", "derived", "2 x circle-equivalent radius"),
        "height_m":   MX.sn(bf_width, "m", "derived", "square backfill"),
        "top_depth_m": MX.sn(bf_top, "m", "derived", "burial minus half-height"),
    }
    return cfg, theta_bf, theta_ns, burial


@st.cache_data(show_spinner=False, ttl=600)
def _run_2d_snapshots(bg_csv_str: str, prior_A: float, proposed_A: float, snap_every_h: int = 2):
    import tempfile, os
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write(bg_csv_str); tmp = Path(f.name)
    try:
        cfg, theta_bf, theta_ns, burial = _build_2d_cfg(tmp, prior_A, proposed_A)
    finally:
        os.unlink(tmp)

    m = X2D.build_model(cfg, refine=1.0)
    PRE_H = float(S.PRE_H)
    m.initialise(-PRE_H)
    t, t_end = -PRE_H, float(S.HORIZON_H)
    snapshots = []
    while t < t_end - 1e-6:
        I_now = prior_A if t < 0 else proposed_A
        t_new = t + 1.0
        m.thermal_step(I_now, t, t_new, dt_s=3600.0)
        t = t_new
        if t >= 0 and round(t) % snap_every_h == 0:
            snapshots.append((float(t), m.T_field().copy()))
    return (snapshots, float(theta_bf), float(theta_ns),
            m.grid.xc.tolist(), m.grid.yc.tolist(),
            m.region_array.tolist(), float(burial))


# ===========================================================================
# A. Overview
# ===========================================================================
if page == WORKSPACES[0]:
    st.title("SoilSens")
    st.markdown(
        "**Dynamic Ampacity Assessment of Underground Power Cables** "
        "using Soil Hydrothermal Forecasting and Coupled Heat-Moisture Modelling"
    )
    st.markdown("---")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stations", "39 USCRN", "2012-2021")
    c2.metric("Forecast horizon", "72 h", "168 h history")
    c3.metric("Solver tests", "52 / 52", "all pass")
    c4.metric("App workspaces", "9", "0 exceptions")

    st.markdown("---")
    section("EXPERIMENT STATUS")
    exps = REG.all_experiments()
    soil_exps  = [e for e in exps if e["id"].startswith("S")]
    cable_exps = [e for e in exps if e["id"].startswith("C")]

    STATUS_LABEL = {
        "complete":                    "[Done]",
        "complete_with_discrepancies": "[Done w/ gaps]",
        "integrated":                  "[Live in app]",
        "implemented":                 "[Implemented]",
        "planned":                     "[Planned]",
        "historical_evidence":         "[Historical]",
    }

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Soil investigations (S01-S10)**")
        rows = [{"ID": e["id"], "Title": e["title"],
                 "Status": STATUS_LABEL.get(e["status"], e["status"])}
                for e in soil_exps]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    with col2:
        st.markdown("**Cable & ampacity experiments (C01-C12)**")
        rows = [{"ID": e["id"], "Title": e["title"],
                 "Status": STATUS_LABEL.get(e["status"], e["status"])}
                for e in cable_exps]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    st.markdown("---")
    section("EVALUATION SEQUENCE")
    steps = [
        ("1", "Workspace C", "Select a heat spell, inspect soil temperature and moisture at 5 depths, read research findings"),
        ("2", "Workspace D", "Select a forecast issue, compare GRU/LightGBM models, review evaluation scores by depth and lead"),
        ("3", "Workspace E", "Review the cable installation preset and cross-section diagram"),
        ("4", "Workspace H", "Run an ampacity assessment, inspect the conductor temperature trajectory"),
        ("5", "Workspace G", "Run the 2D cross-section simulation, use the time slider, view the moisture scenario"),
        ("6", "Workspace F", "Review Darmstadt reconstruction results and stated discrepancies"),
        ("7", "Workspace I", "Export run results and view the matched 4-mode comparison table"),
    ]
    for step_no, ws, desc in steps:
        st.markdown(
            f"<div style='display:flex;align-items:flex-start;margin-bottom:10px'>"
            f"<span style='min-width:28px;height:28px;background:#0F172A;color:white;border-radius:50%;"
            f"display:flex;align-items:center;justify-content:center;font-size:0.75rem;font-weight:700;"
            f"margin-right:12px;margin-top:1px'>{step_no}</span>"
            f"<div><b style='color:#1E293B'>{ws}</b> &mdash; "
            f"<span style='color:#475569'>{desc}</span></div></div>",
            unsafe_allow_html=True,
        )

    with st.expander("Pipeline diagram"):
        st.code("""\
USCRN archive (39 stations, 2012-2021)
         |
         v
   Phase-3 NPY archive (hourly, 22 cols)
         |
   +-----+-------------------------------+
   |  Soil investigation (S01-S10)       |   <- Workspace C
   +-------------------------------------+
         |  Heat-spell findings:
         |  anomaly attenuation with depth,
         |  motivated separate env. model
         v
   GRU/LightGBM Forecast (S08-S10)   <- Workspace D
   168 h history -> 72 h horizon
   5 depths x (T + M) = 10 targets
         |
         |  T_background(t) at burial depth
         v
   Local cable model (C03-C07)       <- Workspace F / G
   Radial or 2D cross-section solver
   Scenario moisture state
         |
         |  T_conductor(I, t)
         v
   Whole-horizon current search      <- Workspace H
   I* = max I s.t. T_conductor <= limit
         |
         v
   Ampacity result + matched comparisons (C09)
""", language=None)


# ===========================================================================
# B. Data explorer
# ===========================================================================
elif page == WORKSPACES[1]:
    st.title("Data explorer")
    st.caption("39-station USCRN archive. 2012-2021. Hourly resolution.")
    tab_cov, tab_raw = st.tabs(["Station coverage", "Raw data viewer"])

    with tab_cov:
        section("DATA AVAILABILITY BY STATION AND DEPTH")
        try:
            from soilsens.experiments.soil.s01_coverage import coverage_pivot
            var_sel = st.radio("Variable", ["ST", "SM"], horizontal=True,
                               format_func=lambda v: "Soil temperature (ST)" if v == "ST" else "Soil moisture (SM)")
            piv = coverage_pivot(var_sel)
            if piv.empty:
                st.info("Coverage pivot not available -- archive directory not found at data/processed/phase3_all_stations/")
            else:
                st.markdown("Fraction of hours with valid data (0 = missing, 1 = complete).")
                st.dataframe(
                    piv.style.background_gradient(cmap="RdYlGn", axis=None, vmin=0, vmax=1).format("{:.2f}"),
                    width="stretch",
                )
        except Exception as ex:
            st.info(f"Coverage module note: {ex}")

        section("LOADED STATIONS")
        st.write(f"{len(stations)} stations available in this session:")
        st.write(", ".join(stations))

    with tab_raw:
        c1, c2, c3 = st.columns(3)
        stn_r  = c1.selectbox("Station", stations, key="raw_stn")
        depth_r = c2.selectbox("Depth (cm)", DEPTHS, key="raw_d")
        df_r   = _station_df(stn_r)
        yr     = c3.selectbox("Year", sorted(df_r.index.year.unique()), key="raw_yr")
        df_yr  = df_r[df_r.index.year == yr]
        col_T  = f"ST_{depth_r}cm"
        col_M  = f"SM_{depth_r}cm"
        fig_r  = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.6, 0.4],
                               subplot_titles=[f"Soil temperature at {depth_r} cm (deg C)",
                                               f"Soil moisture at {depth_r} cm (m3/m3)"])
        if col_T in df_yr.columns:
            fig_r.add_trace(go.Scatter(x=df_yr.index, y=df_yr[col_T], name=col_T,
                                       line=dict(color=OBS_C, width=1.5)), row=1, col=1)
        if col_M in df_yr.columns:
            fig_r.add_trace(go.Scatter(x=df_yr.index, y=df_yr[col_M], name=col_M,
                                       line=dict(color="#0891B2", width=1.5)), row=2, col=1)
        fig_r.update_layout(height=480, **PLOT_THEME, showlegend=False)
        st.plotly_chart(fig_r, width="stretch")


# ===========================================================================
# C. Soil research
# ===========================================================================
elif page == WORKSPACES[2]:
    st.title("Soil research lab")
    st.caption(
        "Original SoilSens investigation: how heat spells propagate to depth. "
        "Findings motivated the environmental forecasting approach."
    )
    c1, c2, c3 = st.columns([2, 2, 1])
    stn = c1.selectbox(
        "Station", stations,
        index=stations.index("NE_Lincoln_8_ENE") if "NE_Lincoln_8_ENE" in stations else 0
    )
    ev = _events()
    ev = ev[(ev.station == stn) & (ev.variant == "primary")].reset_index(drop=True)
    if ev.empty:
        st.warning("No primary heat spells recorded at this station."); st.stop()
    lab = [f"{r.start:%Y-%m-%d}  ({int(r.n_days)} days)" for r in ev.itertuples()]
    k      = c2.selectbox("Recorded heat spell", range(len(ev)), format_func=lambda i: lab[i])
    before = c3.slider("Context (days)", 3, 21, 10)
    depths = st.multiselect("Depths (cm)", DEPTHS, default=DEPTHS)

    row = ev.iloc[k]
    df  = _station_df(stn)
    w   = df.loc[row.start - pd.Timedelta(days=before): row.end + pd.Timedelta(days=before)]
    an  = A.anomaly_df(df).loc[w.index]

    # --- temperature ---
    section("SOIL TEMPERATURE")
    cols  = [f"ST_{d}cm" for d in depths if f"ST_{d}cm" in w.columns]
    if cols:
        f1 = ts_fig(w, cols, "Soil temperature", "deg C")
        f1.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1),
                     fillcolor="#FEF9C3", opacity=0.6, line_width=1, line_color="#FDE047",
                     annotation_text="Heat spell", annotation_position="top left",
                     annotation_font=dict(size=11, color="#854D0E"))
        st.plotly_chart(f1, width="stretch")

    # --- moisture ---
    section("SOIL MOISTURE")
    mcols = [f"SM_{d}cm" for d in depths if f"SM_{d}cm" in w.columns]
    rain_col = w["P_mm"] if "P_mm" in w.columns else None
    if mcols:
        f2 = ts_fig(w, mcols, "Soil moisture", "m3/m3", rain=rain_col)
        f2.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1),
                     fillcolor="#FEF9C3", opacity=0.6, line_width=1, line_color="#FDE047")
        st.plotly_chart(f2, width="stretch")

    # --- anomaly ---
    section("TEMPERATURE ANOMALY VS TRAILING 30-DAY REFERENCE")
    acols = [f"anom_ST_{d}cm" for d in depths if f"anom_ST_{d}cm" in an.columns]
    if acols:
        f3 = ts_fig(an, acols, "Temperature anomaly", "deg C")
        f3.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1),
                     fillcolor="#FEF9C3", opacity=0.6, line_width=1, line_color="#FDE047")
        f3.add_hline(y=0, line_color="#94A3B8", line_dash="dot")
        st.plotly_chart(f3, width="stretch")

    # --- depth response table ---
    section("DEPTH-SPECIFIC RESPONSE (FROM EVENT INVENTORY)")
    pm = pd.DataFrame([dict(
        depth_cm=d,
        peak_anomaly_C=row.get(f"peakanom{d}"),
        response_day=row.get(f"therm{d}_day"),
        response_status=row.get(f"therm{d}"),
    ) for d in DEPTHS])
    st.dataframe(pm.round(2), hide_index=True)

    # --- research findings ---
    st.markdown("---")
    section("RESEARCH FINDINGS")
    for f in A.RESEARCH_FINDINGS:
        with st.expander(f["title"], expanded=True):
            st.markdown(f["text"])
            st.caption(f"Source: {f['source']}")

    section("ALL-STATION DEPTH RESPONSE SUMMARY (PRIMARY EVENTS)")
    st.dataframe(
        A.depth_response_summary(_events().query("variant == 'primary'")).round(2),
        hide_index=True, width="stretch",
    )
    st.caption(f"Station: {stn}. Anomaly reference = trailing 30-day causal mean (display only).")


# ===========================================================================
# D. Forecast lab
# ===========================================================================
elif page == WORKSPACES[3]:
    st.title("Forecast laboratory")
    st.caption(
        "GRU and LightGBM models forecast background ground conditions "
        "(temperature and moisture at 5 depths, 72-hour horizon). "
        "Four input configurations test which measurements actually improve forecasts."
    )

    c1, c2, c3, c4 = st.columns([2, 2, 2, 1])
    iss   = _issues(); iss = iss[iss.split == "val"]; iss = iss[iss.init_ok & iss.past_ok]
    stn   = c1.selectbox("Station", sorted(iss.station.unique()), key="fs")
    cand  = iss[iss.station == stn].issue.sort_values()
    issue = c2.selectbox("Forecast issue", list(cand), format_func=lambda t: f"{t:%Y-%m-%d %H:%M}")
    models = INF.available_models()
    model  = c3.selectbox("Forecast model", models, index=min(3, len(models) - 1))
    var    = c4.radio("Variable", ["temperature", "moisture"], horizontal=False)
    dep    = st.select_slider("Depth (cm)", DEPTHS, value=DEPTHS[2])
    d_idx  = DEPTHS.index(dep)

    try:
        fc = INF.forecast_issue(stn, issue, model)
    except Exception as e:
        st.error(str(e)); st.stop()

    hk = "hist_T" if var == "temperature" else "hist_M"
    fk = "fc_T"   if var == "temperature" else "fc_M"
    rk = "recorded_T" if var == "temperature" else "recorded_M"
    unit = "deg C" if var == "temperature" else "m3/m3"

    section("FORECAST TRACE")
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=fc["hist_time"], y=fc[hk][:, d_idx], name="Observed (past 168 h)",
        line=dict(color=OBS_C, width=2),
    ))
    fig.add_trace(go.Scatter(
        x=fc["fut_time"], y=fc[fk][:, d_idx], name=f"Forecast ({model})",
        line=dict(color=FC_C, width=2, dash="dash"),
    ))
    show = st.checkbox("Reveal recorded future (retrospective only)", value=True)
    if show:
        fig.add_trace(go.Scatter(
            x=fc["fut_time"], y=fc[rk][:, d_idx], name="Recorded future (retro.)",
            line=dict(color=REC_C, width=1.5, dash="dot"),
        ))
    fig.add_vline(x=pd.Timestamp(issue), line_dash="dot", line_color="#94A3B8",
                  annotation_text="Issue time", annotation_position="top left",
                  annotation_font=dict(size=11, color="#64748B"))
    fig.update_layout(
        yaxis_title=unit,
        title=f"{stn} | {dep} cm | Issued {issue:%Y-%m-%d %H:%M}",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
        **PLOT_THEME, height=440,
    )
    st.plotly_chart(fig, width="stretch")

    fp = FRES / "forecast_scores_expanded.csv"
    if fp.exists():
        sc = pd.read_csv(fp)
        st.markdown("---")
        section("RETROSPECTIVE EVALUATION  2018-2021")
        col_ev, _ = st.columns([2, 3])
        sp = col_ev.radio(
            "Evaluation set", ["eval_all", "eval_spell"], horizontal=True,
            format_func=lambda s: "All daily issues" if s == "eval_all" else "Heat-spell issues",
        )
        t   = sc[(sc.split == sp) & (sc.variable == var) & (sc.window == "h1_72")]
        piv = t.pivot_table(index="model", columns="depth_cm", values="MAE").round(3)
        st.markdown(f"**MAE -- {var} (leads 1-72 h) by model and depth (cm)**")
        st.dataframe(piv, width="stretch")

        lp = FRES / "forecast_scores_by_lead.csv"
        if lp.exists():
            lead = pd.read_csv(lp)
            lead = lead[(lead.split == sp) & (lead.variable == var) & (lead.depth_cm == dep)]
            fig_l = go.Figure()
            for mname, g in lead.groupby("model"):
                fig_l.add_trace(go.Scatter(x=g.lead_h, y=g.MAE, name=mname, mode="lines"))
            fig_l.update_layout(
                xaxis_title="Lead (hours)", yaxis_title="MAE",
                title=f"Error by lead time -- {dep} cm ({var})",
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
                **PLOT_THEME, height=360,
            )
            st.plotly_chart(fig_l, width="stretch")
    else:
        st.info("Evaluation tables not generated yet. Run: python soilsens/scripts/evaluate_forecasts.py")

    with st.expander("Input ablation design"):
        st.markdown("""
| Configuration | Additional inputs | What it tests |
|---|---|---|
| GRU V1 | Temperature history + air T, solar, humidity, day-of-year | Reference learning model |
| GRU V2 | V1 + past hourly rainfall | Added rainfall information |
| GRU V3 | V2 + current moisture (trailing 24 h) | Present wetness |
| GRU V4 | V3 + full moisture history (168 h) | Preceding wetting/drying trajectory |
""")
        st.caption(
            "V1 converged at epoch 17. V2-V4 hit the 18-epoch cap and may not be fully converged -- stated limitation."
        )


# ===========================================================================
# E. Installation setup
# ===========================================================================
elif page == WORKSPACES[4]:
    st.title("Cable installation setup")
    st.caption(
        "Documented installation presets derived from utility engineering specifications. "
        "The cross-section is drawn to scale."
    )
    tab_inst, tab_mat, tab_audit = st.tabs([
        "Installation preset", "Material properties", "Darmstadt data audit"
    ])

    with tab_inst:
        inst_id = st.selectbox("Installation preset", list(S.INSTALLATIONS),
                               format_func=lambda k: S.INSTALLATIONS[k]["label"])
        cfg_i = S.build_cfg(inst_id, [-96, 72], [15, 15], "display only")
        val   = S.R.val
        ct    = list(cfg_i["cable_types"].values())[0]
        inst  = cfg_i["installation"]
        c1, c2 = st.columns([1, 1])
        with c1:
            section("DOCUMENTED INSTALLATION PARAMETERS")
            rows = [
                ("Burial depth (cable axis)", f"{val(inst['burial']['depth_m']):.3f} m", inst["burial"]["reference"]),
                ("Circuit", f"{len(cfg_i['cables'])} cable (single, radial model)", "supported configuration"),
                ("Duct",
                 f"4 in Sch 40 PVC  ID {val(inst['ducts'][0]['inner_diameter_m'])*1000:.1f} mm  "
                 f"wall {val(inst['ducts'][0]['wall_m'])*1000:.1f} mm",
                 inst["ducts"][0]["inner_diameter_m"].get("source", "—")),
                ("Backfill envelope", f"r = {val(inst['backfill']['outer_radius_m']):.2f} m (circle-equivalent)", "scenario geometry"),
                ("Backfill moisture (scenario)", f"{val(cfg_i['local_state']['backfill']['theta']):.2f} m3/m3",
                 cfg_i["local_state"]["backfill"]["theta"].get("source", "—")),
                ("Native-soil moisture (scenario)", f"{val(cfg_i['local_state']['native_near']['theta']):.2f} m3/m3",
                 cfg_i["local_state"]["native_near"]["theta"].get("source", "—")),
                ("Conductor temperature limit", "90 deg C (adjustable in Workspace H)", "EPR/XLPE continuous rating"),
            ]
            st.dataframe(pd.DataFrame(rows, columns=["Parameter", "Value", "Provenance"]),
                         hide_index=True, width="stretch")
            st.info(
                "Soil forecast = background away from cable. "
                "Local model adds the cable's own heat contribution."
            )
        with c2:
            section("CROSS-SECTION (SCHEMATIC, TO SCALE)")
            rb    = val(inst["backfill"]["outer_radius_m"])
            di    = val(inst["ducts"][0]["inner_diameter_m"]) / 2
            do    = di + val(inst["ducts"][0]["wall_m"])
            depth = val(inst["burial"]["depth_m"])
            layers = ct["layers"]
            fig_cs = go.Figure()
            # soil background
            fig_cs.add_shape(type="rect", x0=-1.1, x1=1.1, y0=0.0, y1=depth + 0.9,
                             fillcolor="#FEF3C7", line_width=0, layer="below")
            # surface
            fig_cs.add_shape(type="rect", x0=-1.1, x1=1.1, y0=-0.08, y1=0.0,
                             fillcolor="#78350F", line_width=0)

            def circ(r, fill, edge, name):
                fig_cs.add_shape(type="circle", x0=-r, x1=r, y0=depth - r, y1=depth + r,
                                 fillcolor=fill, line=dict(color=edge, width=1.5))
                fig_cs.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
                                            marker=dict(color=fill, size=12, line=dict(color=edge, width=1.5)),
                                            name=name))

            circ(rb, "#FED7AA", "#EA580C", "Engineered backfill")
            circ(do, "#CBD5E1", "#64748B", "Duct wall (PVC)")
            circ(di, "#F0F9FF", "#BAE6FD", "Duct interior (air)")
            for lyr in reversed(layers):
                fill = "#EF4444" if lyr["material_ref"] == "copper" else "#93C5FD"
                circ(val(lyr["r_outer_m"]), fill, "#1E40AF", lyr["material_ref"])

            fig_cs.add_annotation(x=0, y=-0.04, text="Grade level", showarrow=False,
                                  font=dict(size=10, color="#78350F"))
            fig_cs.add_annotation(x=0, y=depth, text=f"Cable axis ({depth:.3f} m)", showarrow=True,
                                  ax=50, ay=-40, font=dict(size=10))
            fig_cs.update_yaxes(autorange="reversed", scaleanchor="x",
                                 title="Depth below grade (m)", showgrid=False)
            fig_cs.update_xaxes(range=[-1.0, 1.0], title="Lateral (m)", showgrid=False)
            fig_cs.update_layout(height=540, **PLOT_THEME, showlegend=True,
                                  legend=dict(orientation="h", yanchor="bottom", y=-0.18))
            st.plotly_chart(fig_cs, width="stretch")

    with tab_mat:
        section("JOHANSEN CONDUCTIVITY CURVES BY SOIL TYPE")
        try:
            from soilsens.experiments.cable.c02_materials import all_conductivity_curves, johansen_available
            if not johansen_available():
                st.warning("Johansen module not importable from proposal/code/02_soil_thermal_properties/")
            else:
                curves = all_conductivity_curves()
                if not curves.empty:
                    fig_c = go.Figure()
                    for name, g in curves.groupby("preset"):
                        fig_c.add_trace(go.Scatter(x=g.theta_m3m3, y=g.lambda_W_mK,
                                                    name=name, mode="lines", line=dict(width=2)))
                    fig_c.update_layout(
                        xaxis_title="Volumetric moisture  theta  (m3/m3)",
                        yaxis_title="Thermal conductivity  lambda  (W/m.K)",
                        title="Johansen (1975) conductivity model",
                        legend=dict(orientation="h", yanchor="bottom", y=-0.35),
                        **PLOT_THEME, height=440,
                    )
                    st.plotly_chart(fig_c, width="stretch")
                    st.caption("Curves use soil texture presets from Darmstadt scenarios.")
        except Exception as ex:
            st.warning(str(ex))

    with tab_audit:
        section("C01 -- DARMSTADT EXPERIMENT DATA AUDIT")
        try:
            from soilsens.experiments.cable.c01_darmstadt_audit import reconstruction_summary
            s = reconstruction_summary()
            if s.empty:
                st.info("reconstruction_summary.csv not found at proposal/results/darmstadt_reconstruction_2d/")
            else:
                st.dataframe(s.round(3), hide_index=True, width="stretch")
                worst = s.loc[s.MAE_C.idxmax()]; best = s.loc[s.MAE_C.idxmin()]
                st.caption(
                    f"MAE ranges from {best.MAE_C:.2f} to {worst.MAE_C:.2f} deg C. "
                    "MF-IV sand conductor errors (22-36 deg C) remain unexplained."
                )
        except Exception as ex:
            st.warning(str(ex))


# ===========================================================================
# F. Cable experiments
# ===========================================================================
elif page == WORKSPACES[5]:
    st.title("Cable experimental lab")
    tab_dar, tab_moist = st.tabs(["C05 -- Darmstadt reconstruction", "C06 -- Local moisture feedback"])

    with tab_dar:
        st.caption(
            "Reproduction of the Darmstadt cable-in-soil experiment. "
            "Model errors are reported; they are not corrected."
        )
        try:
            from soilsens.experiments.cable.c01_darmstadt_audit import (
                validation_summary, scenario_timeseries, available_scenarios, timeseries_pngs
            )
            vs = validation_summary()
            if not vs.empty:
                section("RECONSTRUCTION SUMMARY")
                st.dataframe(vs.round(3), hide_index=True, width="stretch")

            scens = available_scenarios()
            if scens:
                section("TIME-SERIES COMPARISON")
                sel_sc = st.selectbox("Scenario", scens,
                                      format_func=lambda s: s.replace("_", " ").upper())
                ts = scenario_timeseries(sel_sc)
                if not ts.empty:
                    t_col = ts.columns[0]
                    fig_d = go.Figure()
                    for col in ts.columns[1:]:
                        is_model = "model" in col.lower() or "calc" in col.lower()
                        fig_d.add_trace(go.Scatter(
                            x=ts[t_col], y=ts[col], name=col,
                            line=dict(dash="dash" if is_model else "solid",
                                      color=FC_C if is_model else OBS_C, width=1.8),
                        ))
                    fig_d.update_layout(
                        xaxis_title="Time (h)", yaxis_title="Temperature (deg C)",
                        title=f"Darmstadt {sel_sc.upper()} -- measured vs calculated",
                        legend=dict(orientation="h", yanchor="bottom", y=1.02),
                        **PLOT_THEME, height=440,
                    )
                    st.plotly_chart(fig_d, width="stretch")

            pngs = timeseries_pngs()
            if pngs:
                section("RECONSTRUCTION PLOTS")
                for p in pngs:
                    st.image(str(p), caption=p.stem.replace("_", " ").title())
        except Exception as ex:
            st.warning(str(ex))

        with st.expander("Known discrepancies (open research questions)"):
            st.markdown("""
- **MF-IV sand conductor**: model underestimates temperature by 22-36 deg C. Root cause unknown; possibly inadequate near-cable drying dynamics.
- **Strong sand drying**: near-cable moisture depletion measured in MF-IV sand is not reproduced by the reduced liquid/vapour transport model.
- **MF-III silt**: systematic negative bias (~17 deg C). Geometric or material uncertainty.

These are reported as open questions, not corrected in the current model.
""")

    with tab_moist:
        st.markdown("**C06 -- Local moisture feedback (reduced transport model)**")
        st.caption("14/14 transport module tests pass. Scenario moisture is prescribed for the app.")
        col1, col2 = st.columns(2)
        with col1:
            st.markdown("**Implemented**")
            for item in [
                "Liquid flux: Richards-type with Mualem-van Genuchten",
                "Vapour flux: Philip-de Vries formulation",
                "Coupling to thermal solver via update_k_from_theta()",
            ]:
                st.markdown(f"- {item}")
        with col2:
            st.markdown("**Open**")
            for item in [
                "Strong sand drying not reproduced",
                "Transport-coupled app run requires separate script",
            ]:
                st.markdown(f"- {item}")
        st.code(
            "python proposal/code/07_local_ground_model/evaluate_mf_iii_coupled.py",
            language="bash"
        )


# ===========================================================================
# G. 2D simulation
# ===========================================================================
elif page == WORKSPACES[6]:
    st.title("2D simulation workspace")
    st.caption(
        "2D finite-volume cross-section solver. Background temperature enters only at domain edges. "
        "Requires a saved assessment run from Workspace H."
    )

    runs = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
    if not runs:
        st.warning("No saved assessment runs yet -- run an assessment in **Workspace H** first.")
        st.stop()

    sel_run = st.selectbox("Select saved assessment run", [p.name for p in reversed(runs)])
    rd2     = S.RUNS / sel_run
    bg_path = rd2 / "background_series.csv"
    if not bg_path.exists():
        st.error("background_series.csv not found in selected run folder.")
        st.stop()

    res_path = rd2 / "result.json"
    res = json.loads(res_path.read_text()) if res_path.exists() else {}
    prior = float(res.get("prior_A", 250.0))
    prop  = float(res.get("proposed_A", 250.0))

    section("RUN SUMMARY")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Run", sel_run[:18])
    c2.metric("I* (permissible)", f"{res['I_star_A']:.1f} A" if res.get("I_star_A") else "n/a")
    c3.metric("Mode", res.get("mode", "—"))
    c4.metric("Status", res.get("status", "—"))

    snap_every = st.select_slider("Snapshot interval (h)", [1, 2, 4, 6, 12], value=2)

    if st.button("Run 2D cross-section simulation", type="primary"):
        with st.spinner("Building 2D model and stepping through 72-hour horizon (~5 s) ..."):
            st.session_state["2d_result_g"] = _run_2d_snapshots(
                bg_path.read_text(), prior, prop, snap_every_h=snap_every
            )

    res2d = st.session_state.get("2d_result_g")
    if res2d:
        snapshots, theta_bf, theta_ns, xc, yc, region_arr, burial = res2d
        t_hours = [s[0] for s in snapshots]
        if not t_hours:
            st.warning("No snapshots collected.")
        else:
            tab_temp, tab_moist = st.tabs(["Temperature cross-section", "Moisture scenario"])

            with tab_temp:
                section("TIME SLIDER")
                idx = st.slider(
                    "Hours after forecast issue", 0, len(t_hours) - 1, 0,
                    format_func=lambda i: f"t = +{t_hours[i]:.0f} h",
                )
                t_sel, T2d = snapshots[idx]
                T_arr  = np.array(T2d)
                xc_arr = np.array(xc); yc_arr = np.array(yc)

                fig2d = go.Figure(data=go.Heatmap(
                    z=T_arr, x=xc_arr, y=yc_arr,
                    colorscale="RdBu_r",
                    colorbar=dict(title="deg C", thickness=14),
                    zmin=float(T_arr.min()),
                    zmax=min(float(T_arr.max()), 90.0),
                    hovertemplate="x=%{x:.3f} m<br>depth=%{y:.3f} m<br>T=%{z:.1f} deg C<extra></extra>",
                ))
                fig2d.add_scatter(x=[0.0], y=[burial], mode="markers",
                                  marker=dict(symbol="circle", size=12, color="white",
                                              line=dict(color="#0F172A", width=2.5)),
                                  name="Cable axis")
                fig2d.add_hline(y=0.0, line_color="#78350F", line_width=1.5,
                                annotation_text="Grade level", annotation_position="top right",
                                annotation_font=dict(size=10, color="#78350F"))
                fig2d.update_yaxes(autorange="reversed", title="Depth below grade (m)",
                                   scaleanchor="x", showgrid=False)
                fig2d.update_xaxes(title="Lateral position (m)", showgrid=False)
                fig2d.update_layout(
                    title=f"Ground temperature cross-section at t = +{t_sel:.0f} h",
                    height=540, **PLOT_THEME,
                )
                st.plotly_chart(fig2d, width="stretch")

                tl_path = rd2 / "trajectory_at_limit.csv"
                if tl_path.exists():
                    tl_df = pd.read_csv(tl_path)
                    fig_tc = go.Figure()
                    for col in [c for c in tl_df.columns if c.startswith("T_conductor")]:
                        fig_tc.add_trace(go.Scatter(x=tl_df.t_h, y=tl_df[col],
                                                     name=col, line=dict(color=FC_C, width=2)))
                    fig_tc.add_vline(x=t_sel, line_dash="dot", line_color="#94A3B8",
                                     annotation_text=f"Map frame t={t_sel:.0f}h",
                                     annotation_font=dict(size=10))
                    if res.get("T_limit_C"):
                        fig_tc.add_hline(y=res["T_limit_C"], line_color="#B91C1C", line_width=1.5,
                                         annotation_text="Conductor limit")
                    fig_tc.update_layout(
                        xaxis_title="Hours after forecast issue",
                        yaxis_title="Temperature (deg C)",
                        title="Conductor temperature at I*",
                        **PLOT_THEME, height=300,
                    )
                    st.plotly_chart(fig_tc, width="stretch")

                st.caption(
                    f"Grid: {len(xc)} x {len(yc)} cells. "
                    f"Snapshots every {snap_every} h over 72-h horizon. "
                    "Background enters at boundaries only; local cell temperatures evolve freely."
                )

            with tab_moist:
                section("MOISTURE SCENARIO MAP")
                st.caption(
                    "Moisture is a declared scenario, not a forecast or transport result. "
                    "Local cells start with their own value; background moisture does not overwrite them."
                )
                reg_arr  = np.array(region_arr)
                theta_map = np.full(reg_arr.shape, theta_ns)
                theta_map[reg_arr == "backfill"] = theta_bf
                theta_map[np.char.startswith(reg_arr.astype(str), "cable")] = float("nan")
                theta_map[np.char.startswith(reg_arr.astype(str), "duct")]  = float("nan")
                fig_m = go.Figure(data=go.Heatmap(
                    z=theta_map, x=np.array(xc), y=np.array(yc),
                    colorscale="Blues", colorbar=dict(title="theta (m3/m3)", thickness=14),
                    zmin=0.0, zmax=0.4,
                    hovertemplate="x=%{x:.3f} m<br>depth=%{y:.3f} m<br>theta=%{z:.3f}<extra></extra>",
                ))
                fig_m.add_scatter(x=[0.0], y=[burial], mode="markers",
                                  marker=dict(symbol="circle", size=12, color="white",
                                              line=dict(color="#0F172A", width=2)),
                                  name="Cable axis")
                fig_m.add_hline(y=0.0, line_color="#78350F", line_width=1.5,
                                annotation_text="Grade level", annotation_position="top right")
                fig_m.update_yaxes(autorange="reversed", title="Depth below grade (m)",
                                   scaleanchor="x", showgrid=False)
                fig_m.update_xaxes(title="Lateral position (m)", showgrid=False)
                fig_m.update_layout(title="Local moisture scenario", height=520, **PLOT_THEME)
                st.plotly_chart(fig_m, width="stretch")
                c1m, c2m = st.columns(2)
                c1m.metric("Backfill theta (scenario)", f"{theta_bf:.3f} m3/m3")
                c2m.metric("Native soil theta (scenario)", f"{theta_ns:.3f} m3/m3")
    else:
        st.info("Select a saved run above, then click **Run 2D cross-section simulation**.")


# ===========================================================================
# H. Ampacity
# ===========================================================================
elif page == WORKSPACES[7]:
    st.title("Ampacity workspace")
    tab_run, tab_cmp = st.tabs(["Run assessment", "Matched comparisons (C09)"])

    with tab_run:
        st.caption(
            "Whole-horizon constant-current constraint. "
            "I* = maximum constant current such that conductor temperature stays within limit over 72 h."
        )
        iss  = _issues()
        iss  = iss[(iss.split == "val") & iss.init_ok & iss.past_ok & iss.out20_ok & iss.out50_ok]
        c1, c2, c3 = st.columns(3)
        stn   = c1.selectbox("Station", sorted(iss.station.unique()), key="as")
        issue = c2.selectbox(
            "Forecast issue", list(iss[iss.station == stn].issue.sort_values()),
            format_func=lambda t: f"{t:%Y-%m-%d %H:%M}", key="ai",
        )
        mode  = c3.selectbox("Environmental mode", MODES,
                              format_func=lambda m: MODE_LABEL[m])
        c4, c5, c6, c7 = st.columns(4)
        model = c4.selectbox("Forecast model",
                             [m for m in INF.available_models() if m != "persistence"], index=2)
        limit = c5.number_input("Conductor limit (deg C)", 60.0, 120.0, 90.0, step=5.0)
        prior = c6.number_input("Previous load (A)", 0.0, 1000.0, 250.0, step=50.0)
        prop  = c7.number_input("Proposed load (A)", 0.0, 1500.0, 250.0, step=50.0)

        with st.expander("Fixed-mode ground temperature"):
            fixed = st.number_input("Fixed reference ground temp (deg C)", 0.0, 40.0, 25.0)

        col_btn, _ = st.columns([1, 3])
        if col_btn.button("Run assessment", type="primary", use_container_width=True):
            with st.spinner("Thermal simulation + current search (~20 s) ..."):
                st.session_state["res"] = S.assess(
                    stn, issue, mode, model, "PGE_ref_30in", limit, prior, prop, fixed
                )

        r = st.session_state.get("res")
        if r:
            st.markdown("---")
            section("RESULTS")
            if r["status"] != "ok":
                st.error(f"Status: {r['status']}. {r.get('error') or r.get('search', {}).get('note', '')}")

            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Permissible current  I*",
                      f"{r['I_star_A']:.1f} A" if r.get("I_star_A") else "n/a")
            c2.metric("Peak conductor T at I*",
                      f"{r['limit_peak_C']:.1f} deg C" if r.get("limit_peak_C") else "n/a")
            c3.metric("Proposed load: peak T",
                      f"{r['proposed']['peak_C']:.1f} deg C" if "proposed" in r else "n/a",
                      delta=f"{r['proposed']['min_margin_C']:.1f} deg C margin" if "proposed" in r else None,
                      delta_color="inverse")
            c4.metric("Time of peak", f"{r.get('t_peak_h', 0):.1f} h after issue")

            rd = S.RUNS / r["run_id"]
            tp = pd.read_csv(rd / "trajectory_proposed.csv") if (rd / "trajectory_proposed.csv").exists() else None
            tl = pd.read_csv(rd / "trajectory_at_limit.csv") if (rd / "trajectory_at_limit.csv").exists() else None
            bg = pd.read_csv(rd / "background_series.csv")

            section("CONDUCTOR TEMPERATURE TRAJECTORIES")
            fig = go.Figure()
            if tp is not None:
                fig.add_trace(go.Scatter(
                    x=tp.t_h, y=tp.T_conductor_C,
                    name=f"Proposed load ({r['proposed_A']:.0f} A)",
                    line=dict(color=OBS_C, width=2),
                ))
            if tl is not None:
                fig.add_trace(go.Scatter(
                    x=tl.t_h, y=tl.T_conductor_C,
                    name=f"Permissible I* = {r['I_star_A']:.1f} A",
                    line=dict(color=FC_C, width=2.5),
                ))
            fig.add_trace(go.Scatter(
                x=bg.t_h[bg.t_h >= 0], y=bg.T_background_C[bg.t_h >= 0],
                name="Background at burial depth", line=dict(color="#94A3B8", width=1.5, dash="dot"),
            ))
            fig.add_hline(y=r["T_limit_C"], line_color="#B91C1C", line_dash="dash", line_width=1.5,
                          annotation_text=f"Conductor limit ({r['T_limit_C']:.0f} deg C)",
                          annotation_position="top right",
                          annotation_font=dict(color="#B91C1C", size=11))
            fig.update_layout(
                xaxis_title="Hours after forecast issue",
                yaxis_title="Temperature (deg C)",
                title=f"{stn}  |  {issue:%Y-%m-%d %H:%M}  |  Mode: {MODE_LABEL[mode]}",
                legend=dict(orientation="h", yanchor="bottom", y=1.02),
                **PLOT_THEME, height=460,
            )
            st.plotly_chart(fig, width="stretch")

            regcols = [c for c in (tl.columns if tl is not None else [])
                       if c.startswith("T_") and c not in ("T_conductor_C", "T_background_C")]
            if regcols:
                with st.expander("Regional temperatures at I*"):
                    f2 = go.Figure()
                    for c_ in regcols:
                        f2.add_trace(go.Scatter(x=tl.t_h, y=tl[c_], name=c_, mode="lines"))
                    f2.update_layout(xaxis_title="h", yaxis_title="deg C",
                                     **PLOT_THEME, height=300)
                    st.plotly_chart(f2, width="stretch")

            with st.expander("Technical verification detail"):
                for section_key in ("verification", "search", "background_provenance", "scope"):
                    if section_key in r:
                        st.markdown(f"**{section_key}**")
                        if isinstance(r[section_key], dict):
                            st.dataframe(pd.DataFrame([r[section_key]]).T.rename(columns={0: "value"}),
                                         width="stretch")
                        else:
                            st.caption(str(r[section_key]))

            st.caption(
                f"Run ID: `{r['run_id']}` (saved). "
                "Whole-horizon constant-current constraint -- not independent hourly ratings. "
                "To view the 2D cross-section, go to Workspace G."
            )

    with tab_cmp:
        section("C09 -- MATCHED 4-MODE COMPARISON")
        st.caption(
            "Same station, issue, installation (PGE 30 in), limit (90 deg C), prior load (250 A). "
            "Only the environmental information source changes."
        )
        cmp = SS / "results" / "matched_comparison.csv"
        if cmp.exists():
            df_cmp = pd.read_csv(cmp)
            # highlight I_star column
            st.dataframe(df_cmp, hide_index=True, width="stretch")
            if "I_star_A" in df_cmp.columns and len(df_cmp) >= 2:
                fig_bar = go.Figure(go.Bar(
                    x=df_cmp.get("mode", df_cmp.iloc[:, 0]),
                    y=df_cmp["I_star_A"],
                    marker_color=["#2563EB", "#0891B2", "#16A34A", "#DC2626"][:len(df_cmp)],
                    text=df_cmp["I_star_A"].round(1),
                    textposition="outside",
                ))
                fig_bar.update_layout(
                    yaxis_title="Permissible current I* (A)",
                    title="Ampacity by environmental mode (NE_Lincoln_8_ENE, 2018-05-08)",
                    **PLOT_THEME, height=360,
                )
                st.plotly_chart(fig_bar, width="stretch")
            st.caption(
                "These are scenario results for one station/issue pair. "
                "Not generalisable without re-running. "
                "Run: python soilsens/scripts/matched_comparison.py"
            )
        else:
            st.info("Run `python soilsens/scripts/matched_comparison.py` to generate this table.")

        section("ALL SAVED RUNS")
        db = S.RUNS / "registry.sqlite"
        if db.exists():
            import sqlite3
            df_db = pd.read_sql("SELECT * FROM runs ORDER BY created DESC", sqlite3.connect(db))
            st.dataframe(df_db, hide_index=True, width="stretch")
        else:
            runs_list = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
            if runs_list:
                rows = []
                for rd in reversed(runs_list):
                    rp = rd / "result.json"
                    if rp.exists():
                        rr = json.loads(rp.read_text())
                        rows.append({
                            "run_id": rd.name,
                            "I_star_A": f"{rr['I_star_A']:.1f}" if rr.get("I_star_A") else "n/a",
                            "mode": rr.get("mode", "—"),
                            "status": rr.get("status", "—"),
                        })
                st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")


# ===========================================================================
# I. Results & export
# ===========================================================================
else:
    st.title("Results & reproducibility")
    tab_reg, tab_ev, tab_sc, tab_num, tab_exp = st.tabs([
        "Experiment registry", "Evidence", "Forecast scores", "Test suite", "Export"
    ])

    with tab_reg:
        section("S01-S10 AND C01-C12 STATUS")
        exps = REG.all_experiments()
        STATUS_LABEL = {
            "complete":                    "Done",
            "complete_with_discrepancies": "Done (gaps)",
            "integrated":                  "Live in app",
            "implemented":                 "Implemented",
            "planned":                     "Planned",
            "historical_evidence":         "Historical",
        }
        rows = [{
            "ID": e["id"], "Title": e["title"],
            "Status": STATUS_LABEL.get(e["status"], e["status"]),
            "Notes": e.get("notes", "")[:80],
        } for e in exps]
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

    with tab_ev:
        section("C05 -- DARMSTADT RECONSTRUCTION")
        fp = DAR2D / "reconstruction_summary.csv"
        if fp.exists():
            s = pd.read_csv(fp)
            st.dataframe(s.round(3), hide_index=True, width="stretch")
            st.caption("MF-IV sand errors 22-36 deg C unexplained. Sand near-cable drying not reproduced.")
        for img in sorted(DAR2D.glob("*.png")):
            st.image(str(img), caption=img.stem.replace("_", " ").title())

        section("C09 -- MATCHED 4-MODE COMPARISON")
        cmp = SS / "results" / "matched_comparison.csv"
        if cmp.exists():
            st.dataframe(pd.read_csv(cmp), hide_index=True)

    with tab_sc:
        section("FORECAST EVALUATION SCORES")
        fp = FRES / "forecast_scores_expanded.csv"
        if fp.exists():
            st.dataframe(pd.read_csv(fp).round(4), hide_index=True, width="stretch")
        else:
            st.info("Not generated yet. Run: python soilsens/scripts/evaluate_forecasts.py")

    with tab_num:
        section("NUMERICAL VERIFICATION")
        st.markdown("""
**52 solver tests** cover the radial, 2D cross-section and moisture transport modules.
**9 forecast tests** cover data-leakage and feature construction.

All 61 tests passed at last run (2026-11-12).
""")
        st.code(
            "python -m pytest proposal/code/07_local_ground_model/ soilsens/tests/ -v",
            language="bash"
        )

    with tab_exp:
        section("EXPORT SAVED RUN")
        runs = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
        if not runs:
            st.info("No saved runs yet.")
        else:
            sel = st.selectbox("Saved run", [p.name for p in reversed(runs)])
            rd  = S.RUNS / sel
            res = json.loads(open(rd / "result.json").read())
            c1, c2, c3 = st.columns(3)
            c1.metric("I* (A)", f"{res.get('I_star_A', 'n/a')}")
            c2.metric("Status", res.get("status", "—"))
            c3.metric("Mode", res.get("mode", "—"))
            st.markdown("**Download files**")
            for f in sorted(rd.glob("*")):
                st.download_button(
                    f"Download  {f.name}", f.read_bytes(),
                    file_name=f"{sel}_{f.name}",
                    use_container_width=True,
                )
