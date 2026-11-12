"""SoilSens â€” Dynamic Ampacity Assessment Research Application.

Launch:  streamlit run soilsens/app/main.py   (from the repository root)

Workspaces
----------
A  Project overview and experiment status
B  Data explorer (coverage, station map, properties)
C  Soil research lab (heat-spell investigation, S01-S10)
D  Forecast laboratory (GRU/LightGBM, ablations, evaluation)
E  Materials & installation lab (C01-C04, property curves, Darmstadt audit)
F  Cable experimental lab (C05 Darmstadt validation, C06 moisture feedback)
G  Simulation workspace (2D cross-section, time-slider, moisture scenario)
H  Ampacity workspace (C09-C12 assessment, mode comparison, matched runs)
I  Results & reproducibility (experiment registry, export, manuscript)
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
OBS_C, FC_C, REC_C = "#1f77b4", "#d62728", "#2ca02c"

st.set_page_config(page_title="SoilSens", layout="wide", page_icon="ðŸŒ±")

WORKSPACES = [
    "A Â· Overview",
    "B Â· Data explorer",
    "C Â· Soil research",
    "D Â· Forecast lab",
    "E Â· Materials & installation",
    "F Â· Cable experiments",
    "G Â· 2D simulation",
    "H Â· Ampacity",
    "I Â· Results & export",
]
page = st.sidebar.radio("SoilSens workspaces", WORKSPACES)
st.sidebar.markdown("---")
st.sidebar.caption(
    "ðŸ”µ = observed  ðŸ”´ = forecast  ðŸŸ¢ = recorded future (retrospective)  \n"
    "Previously computed results are labelled as such."
)
st.sidebar.markdown("---")
st.sidebar.caption(
    "**Scope:** Research prototype. Not for operational use or utility certification."
)


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• helpers â•â•â•


@st.cache_data(show_spinner=False)
def _station_df(s):
    return L.load_station_all_years(s)


@st.cache_data(show_spinner=False)
def _events():
    return L.load_event_inventory()


@st.cache_data(show_spinner=False)
def _issues():
    return L.load_issue_inventory()


stations = L.available_stations()


def ts_fig(df, cols, title, unit, vline=None, rain=None):
    fig = make_subplots(
        rows=2 if rain is not None else 1, cols=1, shared_xaxes=True,
        row_heights=[0.78, 0.22] if rain is not None else [1],
        vertical_spacing=0.04
    )
    for c in cols:
        fig.add_trace(go.Scatter(x=df.index, y=df[c], name=c.split("_")[1], mode="lines"), row=1, col=1)
    if rain is not None:
        fig.add_trace(go.Bar(x=rain.index, y=rain.values, name="rain (mm/h)", marker_color="#7f7f7f"), row=2, col=1)
    fig.update_layout(title=title, yaxis_title=unit, height=520 if rain is not None else 400, margin=dict(t=40))
    return fig


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• 2D helpers


def _build_2d_cfg(background_csv_path: Path, prior_A: float, proposed_A: float) -> dict:
    """Build a 2D cross-section config from an assessment background_series CSV.

    Background rule: boundary values only enter through domain edges; local cells keep
    their own initial state.
    """
    bg = pd.read_csv(background_csv_path)
    t_h = [float(x) for x in bg["t_h"]]
    T_bg = [float(x) for x in bg["T_background_C"]]
    T0 = T_bg[0]

    base = _R.load_config(MX.pge_example())
    burial = float(_R.val(base["installation"]["burial"]["depth_m"]))
    theta_bf = float(_R.val(base["local_state"]["backfill"]["theta"]))
    theta_ns = float(_R.val(base["local_state"]["native_near"]["theta"]))

    cfg = copy.deepcopy(base)
    cfg["case_id"] = "pge_2d_app_view"
    cfg["solver_support"] = ["cross_section_2d"]

    cfg["background"]["temperature"] = MX.ser(t_h, T_bg, "C", "scenario",
                                               "background series from saved assessment run")
    for key in ("backfill", "native_near"):
        cfg["local_state"][key]["T_initial_C"] = MX.sn(T0, "C", "scenario",
                                                        "initial local T set to background at t0")

    PRE_H = float(S.PRE_H)
    HORIZON_H = float(S.HORIZON_H)
    cfg["loading"]["previous"]["current_A"] = MX.ser([-PRE_H, 0.0], [prior_A, prior_A],
                                                      "A", "scenario", "declared prior loading")
    cfg["loading"]["future"]["current_A"] = MX.ser([0.0, HORIZON_H], [proposed_A, proposed_A],
                                                    "A", "scenario", "proposed constant load")

    H = round(2.5 * burial, 2)
    X_half = round(max(2.0, 3.0 * burial), 2)
    cfg["domain"] = {
        "far_boundary": "cross_section_boundaries",
        "rationale": "2D Cartesian cross-section; all four sides carry the background temperature series from the forecast adapter",
        "cross_section": {
            "x_min_m": MX.sn(-X_half, "m", "assumed", "domain half-width for 2D view"),
            "x_max_m": MX.sn( X_half, "m", "assumed", "domain half-width for 2D view"),
            "depth_max_m": MX.sn(H, "m", "assumed", "domain depth = 2.5 x burial depth"),
            "h_fine_m": 0.008,
            "h_max_m": 0.3,
            "top":    "dirichlet_profile",
            "bottom": "dirichlet_profile",
            "left":   "dirichlet_profile",
            "right":  "dirichlet_profile",
            "boundary_rationale": "all four sides carry the background temperature series from the forecast adapter",
        }
    }

    bf_r = float(_R.val(base["installation"]["backfill"].get(
        "outer_radius_m", MX.sn(0.3, "m", "assumed", "default"))
    )) if "outer_radius_m" in base["installation"]["backfill"] else 0.30
    bf_width = round(2.0 * bf_r, 3)
    bf_top = round(burial - bf_r, 3)
    cfg["installation"]["backfill"] = {
        "shape": "rectangle",
        "material_ref": base["installation"]["backfill"]["material_ref"],
        "centre_offset_m": MX.sn(0.0, "m", "assumed", "cable at x=0"),
        "width_m":   MX.sn(bf_width, "m", "derived", "2 Ã— circle-equivalent radius"),
        "height_m":  MX.sn(bf_width, "m", "derived", "square backfill, same width"),
        "top_depth_m": MX.sn(max(0.01, bf_top), "m", "derived", "burial âˆ’ backfill half-height"),
    }
    return cfg, theta_bf, theta_ns, burial


@st.cache_data(show_spinner=False, ttl=600)
def _run_2d_snapshots(bg_csv_str: str, prior_A: float, proposed_A: float, snap_every_h: int = 2):
    """Run the 2D cross-section simulation and return time-indexed T_field snapshots."""
    import tempfile, os
    with tempfile.NamedTemporaryFile(mode="w", suffix=".csv", delete=False) as f:
        f.write(bg_csv_str)
        tmp = Path(f.name)
    try:
        cfg, theta_bf, theta_ns, burial = _build_2d_cfg(tmp, prior_A, proposed_A)
    finally:
        os.unlink(tmp)

    m = X2D.build_model(cfg, refine=1.0)
    PRE_H = float(S.PRE_H)
    m.initialise(-PRE_H)
    dt_s = 3600.0
    t = -PRE_H
    HORIZON_H = float(S.HORIZON_H)
    t_end = HORIZON_H

    snapshots = []
    while t < t_end - 1e-6:
        I_now = prior_A if t < 0 else proposed_A
        t_new = t + 1.0
        m.thermal_step(I_now, t, t_new, dt_s=dt_s)
        t = t_new
        if t >= 0 and round(t) % snap_every_h == 0:
            snapshots.append((float(t), m.T_field().copy()))

    xc = m.grid.xc.tolist()
    yc = m.grid.yc.tolist()
    region_arr = m.region_array.tolist()
    return snapshots, float(theta_bf), float(theta_ns), xc, yc, region_arr, float(burial)


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• A Â· Project Overview


if page == WORKSPACES[0]:
    st.title("SoilSens â€” Dynamic Ampacity Assessment")
    st.markdown(
        "**Research project:** Dynamic Ampacity Assessment of Underground Power Cables "
        "Using Soil Hydrothermal Forecasting and Coupled Heatâ€“Moisture Modelling of the "
        "Cableâ€“Backfillâ€“Soil System"
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Stations", "39 USCRN")
    c2.metric("Archive", "2012â€“2021")
    c3.metric("Solver tests", "52/52 âœ…")
    c4.metric("App pages", "0 exceptions")

    st.markdown("---")
    st.subheader("Experiment Status")
    exps = REG.all_experiments()
    soil_exps  = [e for e in exps if e["id"].startswith("S")]
    cable_exps = [e for e in exps if e["id"].startswith("C")]

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("**Soil investigations (S01â€“S10)**")
        rows = []
        for e in soil_exps:
            emoji = REG.STATUS_EMOJI.get(e["status"], "â“")
            rows.append({"ID": e["id"], "Title": e["title"], "Status": f"{emoji} {e['status']}"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')
    with col2:
        st.markdown("**Cable & ampacity experiments (C01â€“C12)**")
        rows = []
        for e in cable_exps:
            emoji = REG.STATUS_EMOJI.get(e["status"], "â“")
            rows.append({"ID": e["id"], "Title": e["title"], "Status": f"{emoji} {e['status']}"})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')

    st.markdown("---")
    st.subheader("Demonstration sequence")
    st.markdown(
        "1. **Workspace C** â†’ Select a heat spell â†’ inspect soil observations â†’ read research findings\n"
        "2. **Workspace D** â†’ Select a forecast issue â†’ compare models â†’ check evaluation scores\n"
        "3. **Workspace E** â†’ Review the cable installation preset and cross-section diagram\n"
        "4. **Workspace H** â†’ Run an ampacity assessment â†’ inspect the conductor temperature trajectory\n"
        "5. **Workspace G** â†’ Run the 2D ground simulation â†’ use the time slider â†’ view moisture scenario\n"
        "6. **Workspace F** â†’ Review Darmstadt reconstruction results and discrepancies\n"
        "7. **Workspace I** â†’ Export run results and view the matched comparison table"
    )

    with st.expander("Pipeline diagram"):
        st.markdown("""
```
USCRN archive (39 stations, 2012-2021)
        â”‚
        â–¼
  Phase-3 NPY archive (hourly, 22 cols)
        â”‚
   â”Œâ”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
   â”‚ Soil investigation (S01-S10) â”‚   â—„â”€â”€ Workspace C
   â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
        â”‚  Heat-spell findings
        â”‚  Motivated separate
        â”‚  environmental model
        â–¼
  GRU/LightGBM Forecast (S08-S10)   â—„â”€â”€ Workspace D
  168 h history â†’ 72 h horizon
  5 depths Ã— T + M = 10 targets
        â”‚
        â”‚  T_background(t) at burial depth
        â–¼
  Local cable model (C03-C07)        â—„â”€â”€ Workspace F/G
  Radial or 2D cross-section
  Scenario moisture state
        â”‚
        â”‚  T_conductor(I, t)
        â–¼
  Whole-horizon current search        â—„â”€â”€ Workspace H
  I* = max I s.t. T_conductor â‰¤ limit
        â”‚
        â–¼
  Ampacity assessment result
  Matched comparisons (C07-C12)
```
""")


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• B Â· Data explorer


elif page == WORKSPACES[1]:
    st.header("B Â· Data explorer")
    tab_cov, tab_meta, tab_raw = st.tabs(["Station coverage", "Metadata", "Raw data viewer"])

    with tab_cov:
        st.markdown("**39-station USCRN archive â€” data availability by station and depth (2012â€“2021)**")
        try:
            from soilsens.experiments.soil.s01_coverage import coverage_pivot
            var = st.radio("Variable", ["ST", "SM"], horizontal=True)
            piv = coverage_pivot(var)
            if piv.empty:
                st.info("Coverage pivot not available â€” archive directory not found.")
            else:
                st.dataframe(piv.style.background_gradient(cmap="RdYlGn", axis=None, vmin=0, vmax=1),
                             width='stretch')
                st.caption("Values = fraction of hours with valid data. Green = good; red = sparse.")
        except Exception as ex:
            st.warning(f"Coverage module: {ex}")
            st.info("Archive at data/processed/phase3_all_stations/ needed for live coverage pivot.")

        st.markdown("---")
        st.markdown("**Available stations in loaded archive**")
        st.write(f"{len(stations)} stations: {', '.join(stations[:10])}{'...' if len(stations) > 10 else ''}")

    with tab_meta:
        try:
            meta = L.load_station_metadata()
            st.dataframe(meta, width='stretch')
        except Exception as ex:
            st.info(f"Station metadata: {ex}")

    with tab_raw:
        stn_r = st.selectbox("Station", stations, key="raw_stn")
        df_r = _station_df(stn_r)
        yr = st.selectbox("Year", sorted(df_r.index.year.unique()), key="raw_yr")
        df_yr = df_r[df_r.index.year == yr]
        depth_r = st.selectbox("Depth (cm)", DEPTHS, key="raw_d")
        col_T = f"ST_{depth_r}cm"
        col_M = f"SM_{depth_r}cm"
        fig_r = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.6, 0.4],
                              subplot_titles=["Soil temperature (Â°C)", "Soil moisture (mÂ³/mÂ³)"])
        if col_T in df_yr.columns:
            fig_r.add_trace(go.Scatter(x=df_yr.index, y=df_yr[col_T], name=col_T, line=dict(color=OBS_C)), row=1, col=1)
        if col_M in df_yr.columns:
            fig_r.add_trace(go.Scatter(x=df_yr.index, y=df_yr[col_M], name=col_M, line=dict(color="#17becf")), row=2, col=1)
        fig_r.update_layout(height=480, margin=dict(t=40))
        st.plotly_chart(fig_r, width='stretch')


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• C Â· Soil research lab


elif page == WORKSPACES[2]:
    st.header("C Â· Soil research lab")
    st.markdown(
        "This workspace demonstrates the original SoilSens soil investigation. "
        "We examine how individual heat-spell episodes appear at different depths, "
        "motivating the environmental forecasting approach."
    )
    c1, c2, c3 = st.columns(3)
    stn = c1.selectbox("Station", stations, index=stations.index("NE_Lincoln_8_ENE") if "NE_Lincoln_8_ENE" in stations else 0)
    ev = _events(); ev = ev[(ev.station == stn) & (ev.variant == "primary")].reset_index(drop=True)
    if ev.empty:
        st.warning("No primary-definition heat spells at this station."); st.stop()
    lab = [f"{r.start:%Y-%m-%d} to {r.end:%Y-%m-%d} ({int(r.n_days)} d)" for r in ev.itertuples()]
    k = c2.selectbox("Recorded heat spell", range(len(ev)), format_func=lambda i: lab[i])
    before = c3.slider("Context window (days before/after)", 3, 30, 10)
    depths = st.multiselect("Depths (cm)", DEPTHS, default=DEPTHS)
    row = ev.iloc[k]
    df = _station_df(stn)
    w = df.loc[row.start - pd.Timedelta(days=before): row.end + pd.Timedelta(days=before)]
    an = A.anomaly_df(df).loc[w.index]
    cols  = [f"ST_{d}cm" for d in depths]
    mcols = [f"SM_{d}cm" for d in depths]

    f1 = ts_fig(w, cols, "Soil temperature (Â°C)", "Â°C")
    f1.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1), fillcolor="orange", opacity=0.2, line_width=0)
    st.plotly_chart(f1, width='stretch')

    f2 = ts_fig(w, mcols, "Soil moisture (mÂ³/mÂ³)", "mÂ³/mÂ³", rain=w["P_mm"] if "P_mm" in w.columns else None)
    f2.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1), fillcolor="orange", opacity=0.2, line_width=0)
    st.plotly_chart(f2, width='stretch')

    f3 = ts_fig(an, [f"anom_ST_{d}cm" for d in depths if f"anom_ST_{d}cm" in an.columns],
                "Temperature anomaly vs trailing 30-day mean", "Â°C")
    f3.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1), fillcolor="orange", opacity=0.2, line_width=0)
    st.plotly_chart(f3, width='stretch')

    pm = pd.DataFrame([dict(depth_cm=d,
                            peak_anomaly_C=row.get(f"peakanom{d}"),
                            response_day=row.get(f"therm{d}_day"),
                            response_status=row.get(f"therm{d}")) for d in DEPTHS])
    st.subheader("Depth-specific response (from saved event inventory)")
    st.dataframe(pm, hide_index=True)

    with st.expander("ðŸ“‹ Research findings", expanded=True):
        for f in A.RESEARCH_FINDINGS:
            st.markdown(f"**{f['title']}**  \n{f['text']}  \n*Source: {f['source']}*")

    st.subheader("Depth response across all stations (primary events)")
    st.dataframe(A.depth_response_summary(_events().query("variant == 'primary'")).round(2), hide_index=True)

    st.caption(
        f"Station {stn}. Heat-spell definition and metrics from the saved Phase-3 event inventory. "
        "Anomaly curves use a trailing 30-day causal reference (display only)."
    )


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• D Â· Forecast lab


elif page == WORKSPACES[3]:
    st.header("D Â· Forecast laboratory")
    st.markdown(
        "The model forecasts background ground conditions (temperature and moisture at 5 depths). "
        "We also test which measurements actually improve those forecasts."
    )
    iss = _issues(); iss = iss[iss.split == "val"]
    iss = iss[iss.init_ok & iss.past_ok]
    c1, c2, c3, c4 = st.columns(4)
    stn = c1.selectbox("Station", sorted(iss.station.unique()), key="fs")
    cand = iss[iss.station == stn].issue.sort_values()
    issue = c2.selectbox("Forecast issue", list(cand), format_func=lambda t: f"{t:%Y-%m-%d %H:%M}")
    models = INF.available_models()
    model = c3.selectbox("Forecast model", models, index=min(3, len(models) - 1))
    var = c4.radio("Variable", ["temperature", "moisture"], horizontal=True)
    dep = st.selectbox("Depth (cm)", DEPTHS, index=2)
    d = DEPTHS.index(dep)
    try:
        fc = INF.forecast_issue(stn, issue, model)
    except Exception as e:
        st.error(str(e)); st.stop()
    hk, fk, rk = ("hist_T", "fc_T", "recorded_T") if var == "temperature" else ("hist_M", "fc_M", "recorded_M")
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fc["hist_time"], y=fc[hk][:, d], name="observed (past 168 h)", line=dict(color=OBS_C)))
    fig.add_trace(go.Scatter(x=fc["fut_time"],  y=fc[fk][:, d], name=f"forecast ({model})", line=dict(color=FC_C, dash="dash")))
    show = st.checkbox("Reveal recorded future (retrospective evaluation only)", value=True)
    if show:
        fig.add_trace(go.Scatter(x=fc["fut_time"], y=fc[rk][:, d], name="recorded future", line=dict(color=REC_C)))
    fig.add_vline(x=pd.Timestamp(issue), line_dash="dot")
    fig.update_layout(height=420, yaxis_title="Â°C" if var == "temperature" else "mÂ³/mÂ³",
                      title=f"{stn}, {dep} cm, issue {issue}")
    st.plotly_chart(fig, width='stretch')

    fp = FRES / "forecast_scores_expanded.csv"
    if fp.exists():
        sc = pd.read_csv(fp)
        st.subheader("Retrospective evaluation 2018â€“2021 (previously computed; all stations)")
        sp = st.radio("Evaluation set", ["eval_all", "eval_spell"], horizontal=True,
                      format_func=lambda s: "all daily 08:00 issues" if s == "eval_all" else "heat-spell issues")
        t = sc[(sc.split == sp) & (sc.variable == var) & (sc.window == "h1_72")]
        piv = t.pivot_table(index="model", columns="depth_cm", values="MAE").round(3)
        st.markdown(f"**MAE of {var} (leads 1â€“72 h) by model and depth**")
        st.dataframe(piv)
        tw = sc[(sc.split == sp) & (sc.variable == var) & (sc.depth_cm == dep)].pivot_table(
            index="model", columns="window", values="MAE").round(3)
        st.markdown(f"**MAE at {dep} cm by lead window**"); st.dataframe(tw)
        lp = FRES / "forecast_scores_by_lead.csv"
        if lp.exists():
            lead = pd.read_csv(lp)
            lead = lead[(lead.split == sp) & (lead.variable == var) & (lead.depth_cm == dep)]
            lf = go.Figure()
            for mname, g in lead.groupby("model"):
                lf.add_trace(go.Scatter(x=g.lead_h, y=g.MAE, name=mname))
            lf.update_layout(height=320, xaxis_title="lead (h)", yaxis_title="MAE",
                             title=f"Error by lead, {dep} cm")
            st.plotly_chart(lf, width='stretch')
        pp = FRES / "forecast_paired_differences.csv"
        if pp.exists():
            st.markdown("**Paired MAE differences (positive = first model better)**")
            st.dataframe(pd.read_csv(pp).query("variable == @var").round(4), hide_index=True)
    else:
        st.info("Evaluation tables not generated yet â€” run `soilsens/scripts/evaluate_forecasts.py`.")

    st.markdown("""| Forecast configuration | What it tests |
|---|---|
| GRU_V1 â€” temperature history + met | Reference learning model |
| GRU_V2 â€” + past rainfall | Added rainfall information |
| GRU_V3 â€” + current moisture (trailing 24 h) | Present wetness |
| GRU_V4 â€” + moisture history | Preceding wetting/drying trajectory |""")
    st.caption(
        "V1 converged at epoch 17. V2â€“V4 hit the 18-epoch cap and may not be fully converged (stated limitation). "
        "Retrospective evaluation uses 2018â€“2021 data; not a live forecast."
    )


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• E Â· Materials & installation lab


elif page == WORKSPACES[4]:
    st.header("E Â· Materials & installation lab")
    tab_inst, tab_mat, tab_audit = st.tabs(["Cable installation setup", "Material property curves", "Darmstadt data audit"])

    # --- Installation tab (former Page 3) ---
    with tab_inst:
        inst_id = st.selectbox("Supported installation preset", list(S.INSTALLATIONS),
                               format_func=lambda k: S.INSTALLATIONS[k]["label"])
        cfg = S.build_cfg(inst_id, [-96, 72], [15, 15], "display only")
        val = S.R.val
        ct = list(cfg["cable_types"].values())[0]; inst = cfg["installation"]
        c1, c2 = st.columns([1, 1])
        with c1:
            st.subheader("Documented inputs")
            rows = [
                ("Burial depth (cable axis below grade)", f"{val(inst['burial']['depth_m']):.3f} m", inst["burial"]["reference"]),
                ("Cables", f"{len(cfg['cables'])} (single cable, radial model)", "supported configuration"),
                ("Duct", f"4 in Sch 40 PVC, ID {val(inst['ducts'][0]['inner_diameter_m'])*1000:.1f} mm",
                 inst["ducts"][0]["inner_diameter_m"].get("source")),
                ("Backfill", f"circle-equivalent, outer radius {val(inst['backfill']['outer_radius_m']):.2f} m", "scenario geometry"),
                ("Backfill moisture (scenario)", f"{val(cfg['local_state']['backfill']['theta']):.2f} mÂ³/mÂ³",
                 cfg['local_state']['backfill']['theta'].get("source")),
                ("Native-soil moisture (scenario)", f"{val(cfg['local_state']['native_near']['theta']):.2f} mÂ³/mÂ³",
                 cfg['local_state']['native_near']['theta'].get("source")),
                ("Conductor temperature limit", "90 Â°C (adjustable in Workspace H)", "EPR/XLPE normal rating"),
            ]
            st.dataframe(pd.DataFrame(rows, columns=["Item", "Value", "Provenance"]), hide_index=True)
            st.caption(
                "Unsupported: trefoils, multicore cables, multiple circuits. "
                "These require the 2D solver in a future configuration."
            )
        with c2:
            st.subheader("Cross-section (schematic, to scale)")
            rb = val(inst["backfill"]["outer_radius_m"]); di = val(inst["ducts"][0]["inner_diameter_m"]) / 2
            do = di + val(inst["ducts"][0]["wall_m"]); depth = val(inst["burial"]["depth_m"])
            layers = ct["layers"]; fig = go.Figure()
            def circ(r, col, name, fill=None):
                fig.add_shape(type="circle", x0=-r, x1=r, y0=depth - r, y1=depth + r,
                              line=dict(color=col), fillcolor=fill)
                fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers",
                                         marker=dict(color=fill or col), name=name))
            fig.add_shape(type="rect", x0=-1.2, x1=1.2, y0=-0.05, y1=0.0, fillcolor="#8c564b", line_width=0)
            fig.add_shape(type="rect", x0=-1.2, x1=1.2, y0=0.0, y1=depth + 0.8,
                          fillcolor="rgba(205,170,125,0.35)", line_width=0)
            circ(rb, "#ff7f0e", "backfill", "rgba(255,200,120,0.6)")
            circ(do, "#555", "duct wall", "#999")
            circ(di, "#333", "duct interior", "#eee")
            for L_ in reversed(layers):
                circ(val(L_["r_outer_m"]), "#444", L_["material_ref"],
                     "#d62728" if L_["material_ref"] == "copper" else None)
            fig.update_yaxes(autorange="reversed", scaleanchor="x", title="depth below grade (m)")
            fig.update_xaxes(range=[-1.0, 1.0], title="lateral (m)")
            fig.add_annotation(x=0, y=0.0, text="ground surface", showarrow=False, yshift=12)
            fig.add_annotation(x=0.0, y=depth + 0.75,
                               text="far boundary at R = 2 Ã— burial depth (steady-resistance approx.)",
                               showarrow=False, font=dict(size=10))
            fig.update_layout(height=520)
            st.plotly_chart(fig, width='stretch')
        st.info("The soil forecast describes conditions away from cable heating. The installation model adds the cable's local heating.")

    # --- Material curves tab (C02) ---
    with tab_mat:
        try:
            from soilsens.experiments.cable.c02_materials import all_conductivity_curves, SOIL_PRESETS, johansen_available
            if not johansen_available():
                st.warning("Johansen module not importable from proposal/code/02_soil_thermal_properties/.")
            else:
                curves = all_conductivity_curves()
                if curves.empty:
                    st.info("No conductivity curves generated.")
                else:
                    fig_c = go.Figure()
                    for name, g in curves.groupby("preset"):
                        fig_c.add_trace(go.Scatter(x=g.theta_m3m3, y=g.lambda_W_mK, name=name))
                    fig_c.update_layout(xaxis_title="Volumetric moisture Î¸ (mÂ³/mÂ³)",
                                        yaxis_title="Thermal conductivity Î» (W/mÂ·K)",
                                        title="Johansen conductivity curves by soil type",
                                        height=440)
                    st.plotly_chart(fig_c, width='stretch')
                    st.caption("Source: Johansen (1975). Curves use soil texture presets from Darmstadt scenarios and standard backfill materials.")
        except Exception as ex:
            st.warning(f"Material curves: {ex}")

    # --- Darmstadt data audit tab (C01) ---
    with tab_audit:
        st.markdown("**C01 â€” Darmstadt experiment data audit**")
        try:
            from soilsens.experiments.cable.c01_darmstadt_audit import reconstruction_summary
            s = reconstruction_summary()
            if s.empty:
                st.info("reconstruction_summary.csv not found.")
            else:
                st.dataframe(s, hide_index=True, width='stretch')
                worst = s.loc[s.MAE_C.idxmax()]; best = s.loc[s.MAE_C.idxmin()]
                st.caption(
                    f"MAE ranges from {best.MAE_C:.2f} Â°C to {worst.MAE_C:.2f} Â°C. "
                    "Sand and loam MF_IV conductor errors (22-36 Â°C) remain unexplained. "
                    "Strong near-cable sand drying is not reproduced."
                )
        except Exception as ex:
            st.warning(str(ex))


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• F Â· Cable experiments


elif page == WORKSPACES[5]:
    st.header("F Â· Cable experimental lab")
    tab_dar, tab_moist = st.tabs(["C05 Â· Darmstadt reconstruction", "C06 Â· Local moisture feedback"])

    with tab_dar:
        st.markdown(
            "**C05 â€” Darmstadt reconstruction (v2-rev1)**  \n"
            "Previously computed model-vs-measurement comparison for all Darmstadt scenarios. "
            "Mismatches are reported, not tuned away."
        )
        try:
            from soilsens.experiments.cable.c01_darmstadt_audit import (
                validation_summary, scenario_timeseries, available_scenarios, timeseries_pngs
            )
            vs = validation_summary()
            if not vs.empty:
                st.dataframe(vs.round(3), hide_index=True, width='stretch')

            scens = available_scenarios()
            if scens:
                sel_sc = st.selectbox("Scenario time-series", scens)
                ts = scenario_timeseries(sel_sc)
                if not ts.empty:
                    fig_d = go.Figure()
                    for col in ts.columns:
                        if col.lower() not in ("t_h", "time_h", "hour"):
                            style = dict(dash="dash") if "model" in col.lower() or "calc" in col.lower() else {}
                            fig_d.add_trace(go.Scatter(x=ts.iloc[:, 0], y=ts[col], name=col, line=style))
                    fig_d.update_layout(xaxis_title="Time (h)", yaxis_title="Temperature (Â°C)",
                                        title=f"Darmstadt {sel_sc} â€” measured vs calculated",
                                        height=440)
                    st.plotly_chart(fig_d, width='stretch')

            # static PNGs from reconstruction_2d
            pngs = timeseries_pngs()
            if pngs:
                st.markdown("**Reconstruction plots (from 2D reconstruction run)**")
                for p in pngs:
                    st.image(str(p), caption=p.name)
        except Exception as ex:
            st.warning(str(ex))

        with st.expander("Known discrepancies"):
            st.markdown(
                "- **MF_IV sand conductor**: model underestimates temperature by 22-36 Â°C. "
                "Root cause unknown; possibly inadequate near-cable drying dynamics.\n"
                "- **Strong sand drying**: the near-cable moisture depletion measured in MF_IV sand "
                "is not reproduced by the current reduced liquid/vapour transport model.\n"
                "- **MF_III silt**: systematic negative bias (~17 Â°C). Geometric or material uncertainty.\n\n"
                "These are reported as open research questions, not corrected."
            )

    with tab_moist:
        st.markdown(
            "**C06 â€” Local moisture feedback (reduced transport)**  \n"
            "The local moisture model uses a reduced liquid + vapour transport formulation. "
            "14/14 transport module tests pass. Scenario moisture is prescribed for the app; "
            "transport-coupled runs require the separate evaluation script."
        )
        st.info("Full coupled assessment (C06): run `python proposal/code/07_local_ground_model/evaluate_mf_iii_coupled.py`")
        st.markdown("""
**Transport model status:**
- Liquid flux: Richards-type with Mualem-van Genuchten (implemented, tested)
- Vapour flux: Philip-de Vries formulation (implemented, tested)
- Coupling to thermal solver: via `update_k_from_theta()` â†’ conductivity update
- Strong drying (sandy soils): not yet reproduced â€” open discrepancy

**14/14 moisture transport tests** (`test_local_moisture_transport.py`) âœ…
""")


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• G Â· 2D simulation


elif page == WORKSPACES[6]:
    st.header("G Â· 2D simulation workspace")
    st.markdown(
        "Run the 2D finite-volume cross-section solver to visualise ground temperature evolution. "
        "This requires a saved assessment run from Workspace H."
    )

    # Pick a saved run
    runs = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
    if not runs:
        st.warning("No saved assessment runs yet. Run an assessment in **Workspace H** first.")
        st.stop()

    run_names = [p.name for p in reversed(runs)]
    sel_run = st.selectbox("Select saved assessment run", run_names)
    rd2 = S.RUNS / sel_run
    bg_path = rd2 / "background_series.csv"

    if not bg_path.exists():
        st.error("background_series.csv not found in this run folder.")
        st.stop()

    # Show run summary
    res_path = rd2 / "result.json"
    if res_path.exists():
        res = json.loads(res_path.read_text())
        c1, c2, c3 = st.columns(3)
        c1.metric("Run ID", sel_run[:20])
        c2.metric("I* (permissible)", f"{res.get('I_star_A', 'n/a'):.1f} A" if res.get("I_star_A") else "n/a")
        c3.metric("Mode", res.get("mode", "â€”"))

    prior = float(json.loads(res_path.read_text()).get("prior_A", 250.0)) if res_path.exists() else 250.0
    prop  = float(json.loads(res_path.read_text()).get("proposed_A", 300.0)) if res_path.exists() else 300.0

    bg_csv_str = bg_path.read_text()
    snap_every = st.select_slider("Snapshot interval (hours)", [1, 2, 4, 6, 12], value=2)

    if st.button("â–¶  Run 2D ground simulation"):
        with st.spinner("Building 2D model and running cross-section simulation (~5 s) â€¦"):
            st.session_state["2d_result_g"] = _run_2d_snapshots(
                bg_csv_str, prior, prop, snap_every_h=snap_every
            )

    res2d = st.session_state.get("2d_result_g")
    if res2d:
        snapshots, theta_bf, theta_ns, xc, yc, region_arr, burial = res2d
        t_hours = [s[0] for s in snapshots]
        if not t_hours:
            st.warning("No snapshots collected.")
        else:
            tab_temp, tab_moist = st.tabs(["ðŸŒ¡ï¸ Temperature cross-section", "ðŸ’§ Moisture scenario"])

            with tab_temp:
                idx = st.slider("Time (hours after forecast issue)", 0, len(t_hours) - 1, 0,
                                format_func=lambda i: f"t = +{t_hours[i]:.0f} h")
                t_sel, T2d = snapshots[idx]
                T_arr = np.array(T2d)
                xc_arr = np.array(xc); yc_arr = np.array(yc)

                fig2d = go.Figure(data=go.Heatmap(
                    z=T_arr, x=xc_arr, y=yc_arr, colorscale="RdBu_r",
                    colorbar=dict(title="Â°C", thickness=14),
                    zmin=float(T_arr.min()), zmax=min(float(T_arr.max()), 90.0),
                    hovertemplate="x=%{x:.3f} m<br>depth=%{y:.3f} m<br>T=%{z:.1f} Â°C<extra></extra>",
                ))
                fig2d.add_scatter(x=[0.0], y=[burial], mode="markers",
                                  marker=dict(symbol="circle", size=10, color="white",
                                              line=dict(color="black", width=2)), name="cable axis")
                fig2d.add_hline(y=0.0, line_color="saddlebrown", line_width=1,
                                annotation_text="ground surface", annotation_position="top right")
                fig2d.update_yaxes(autorange="reversed", title="depth below grade (m)", scaleanchor="x")
                fig2d.update_xaxes(title="lateral position (m)")
                fig2d.update_layout(title=f"Ground temperature at t = +{t_sel:.0f} h (Â°C)",
                                    height=520, margin=dict(t=48, b=20))
                st.plotly_chart(fig2d, width='stretch')

                tl_path = rd2 / "trajectory_at_limit.csv"
                if tl_path.exists():
                    tl_df = pd.read_csv(tl_path)
                    fig_tc = go.Figure()
                    for col in [c for c in tl_df.columns if c.startswith("T_conductor")]:
                        fig_tc.add_trace(go.Scatter(x=tl_df.t_h, y=tl_df[col], name=col))
                    fig_tc.add_vline(x=t_sel, line_dash="dash", line_color="gray",
                                     annotation_text=f"map shows t={t_sel:.0f}h")
                    fig_tc.update_layout(height=280, xaxis_title="hours after issue",
                                         yaxis_title="Â°C", title="Conductor temperature reference")
                    st.plotly_chart(fig_tc, width='stretch')
                st.caption(
                    f"Grid: {len(xc)} Ã— {len(yc)} cells. Snapshots every {snap_every} h over 72-h horizon. "
                    "Background enters at boundaries only."
                )

            with tab_moist:
                xc_arr = np.array(xc); yc_arr = np.array(yc)
                reg_arr = np.array(region_arr)
                theta_map = np.full(reg_arr.shape, theta_ns)
                theta_map[reg_arr == "backfill"] = theta_bf
                theta_map[np.char.startswith(reg_arr.astype(str), "cable")] = float("nan")
                theta_map[np.char.startswith(reg_arr.astype(str), "duct")]  = float("nan")
                fig_m = go.Figure(data=go.Heatmap(
                    z=theta_map, x=xc_arr, y=yc_arr, colorscale="Blues",
                    colorbar=dict(title="Î¸ (mÂ³/mÂ³)", thickness=14), zmin=0.0, zmax=0.4,
                    hovertemplate="x=%{x:.3f} m<br>depth=%{y:.3f} m<br>Î¸=%{z:.3f}<extra></extra>",
                ))
                fig_m.add_scatter(x=[0.0], y=[burial], mode="markers",
                                  marker=dict(symbol="circle", size=10, color="white",
                                              line=dict(color="black", width=2)), name="cable axis")
                fig_m.add_hline(y=0.0, line_color="saddlebrown", line_width=1,
                                annotation_text="ground surface", annotation_position="top right")
                fig_m.update_yaxes(autorange="reversed", title="depth below grade (m)", scaleanchor="x")
                fig_m.update_xaxes(title="lateral position (m)")
                fig_m.update_layout(title="Local moisture scenario â€” Î¸ (mÂ³/mÂ³)", height=480, margin=dict(t=48, b=20))
                st.plotly_chart(fig_m, width='stretch')
                c1m, c2m = st.columns(2)
                c1m.metric("Backfill Î¸ (scenario)", f"{theta_bf:.3f} mÂ³/mÂ³")
                c2m.metric("Native soil Î¸ (scenario)", f"{theta_ns:.3f} mÂ³/mÂ³")
                st.caption(
                    "Moisture is a declared scenario. Local cells start with their own Î¸; "
                    "background moisture does not overwrite them. "
                    "NaN cells = cable or duct interior."
                )
    else:
        st.info("Click **â–¶ Run 2D ground simulation** to start.")


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• H Â· Ampacity


elif page == WORKSPACES[7]:
    st.header("H Â· Ampacity workspace")
    tab_run, tab_cmp = st.tabs(["Run assessment", "Matched comparisons"])

    with tab_run:
        iss = _issues()
        iss = iss[(iss.split == "val") & iss.init_ok & iss.past_ok & iss.out20_ok & iss.out50_ok]
        c1, c2, c3 = st.columns(3)
        stn = c1.selectbox("Station", sorted(iss.station.unique()), key="as")
        issue = c2.selectbox("Forecast issue", list(iss[iss.station == stn].issue.sort_values()),
                             format_func=lambda t: f"{t:%Y-%m-%d %H:%M}", key="ai")
        mode = c3.selectbox("Environmental information", MODES, format_func=lambda m: MODE_LABEL[m])
        c4, c5, c6, c7 = st.columns(4)
        model = c4.selectbox("Forecast model", [m for m in INF.available_models() if m != "persistence"], index=2)
        limit = c5.number_input("Conductor limit (Â°C)", 60.0, 120.0, 90.0)
        prior = c6.number_input("Previous load (A)", 0.0, 1000.0, 250.0)
        prop  = c7.number_input("Proposed constant load (A)", 0.0, 1500.0, 250.0)
        fixed = st.number_input("Fixed reference ground temp (Â°C) â€” fixed mode only", 0.0, 40.0, 25.0)

        if st.button("ðŸ”´ Run assessment (thermal simulation + whole-horizon current search)"):
            with st.spinner("Running (about 15â€“25 s) â€¦"):
                st.session_state["res"] = S.assess(stn, issue, mode, model, "PGE_ref_30in", limit, prior, prop, fixed)

        r = st.session_state.get("res")
        if r:
            if r["status"] != "ok":
                st.error(f"Run status: {r['status']}. {r.get('error') or r.get('search', {}).get('note', '')}")
            a, b, c, d = st.columns(4)
            a.metric("Permissible constant current I*", f"{r['I_star_A']:.1f} A" if r.get("I_star_A") else "n/a")
            b.metric("Peak conductor T at I*", f"{r['limit_peak_C']:.2f} Â°C" if r.get("limit_peak_C") else "n/a")
            c.metric("Proposed load: peak / margin",
                     f"{r['proposed']['peak_C']:.1f} Â°C / {r['proposed']['min_margin_C']:.1f} Â°C"
                     if "proposed" in r else "n/a")
            d.metric("Time of maximum", f"{r.get('t_peak_h', float('nan')):.1f} h after issue")

            rd = S.RUNS / r["run_id"]
            tp = pd.read_csv(rd / "trajectory_proposed.csv") if (rd / "trajectory_proposed.csv").exists() else None
            tl = pd.read_csv(rd / "trajectory_at_limit.csv") if (rd / "trajectory_at_limit.csv").exists() else None
            bg = pd.read_csv(rd / "background_series.csv")

            fig = go.Figure()
            if tp is not None:
                fig.add_trace(go.Scatter(x=tp.t_h, y=tp.T_conductor_C,
                                         name=f"conductor at proposed {r['proposed_A']:.0f} A"))
            if tl is not None:
                fig.add_trace(go.Scatter(x=tl.t_h, y=tl.T_conductor_C,
                                         name=f"conductor at limit I* = {r['I_star_A']:.0f} A"))
            fig.add_trace(go.Scatter(x=bg.t_h[bg.t_h >= 0], y=bg.T_background_C[bg.t_h >= 0],
                                     name="background at burial depth", line=dict(dash="dot")))
            fig.add_hline(y=r["T_limit_C"], line_color="red", annotation_text="conductor limit")
            fig.update_layout(height=430, xaxis_title="hours after issue", yaxis_title="Â°C")
            st.plotly_chart(fig, width='stretch')

            regcols = [c for c in (tl.columns if tl is not None else [])
                       if c.startswith("T_") and c not in ("T_conductor_C", "T_background_C")]
            if regcols:
                f2 = go.Figure()
                for c_ in regcols:
                    f2.add_trace(go.Scatter(x=tl.t_h, y=tl[c_], name=c_))
                f2.update_layout(height=320, title="Regional temperatures at I*",
                                 xaxis_title="h", yaxis_title="Â°C")
                st.plotly_chart(f2, width='stretch')

            st.json({k: r[k] for k in ("verification", "search", "background_provenance", "scope") if k in r})
            st.caption(
                f"Run {r['run_id']} (saved to soilsens/results/runs/). "
                "Current search = whole-horizon constant-current constraint. "
                "â†’ Workspace G to view the 2D cross-section for this run."
            )

    with tab_cmp:
        st.markdown("**C09 â€” Matched 4-mode comparison**")
        cmp = SS / "results" / "matched_comparison.csv"
        if cmp.exists():
            st.dataframe(pd.read_csv(cmp), hide_index=True, width='stretch')
            st.caption(
                "NE_Lincoln_8_ENE, 2018-05-08. Same station, issue, installation (PGE_ref_30in), "
                "limit (90 Â°C), prior load (250 A). I* varies by mode: "
                "fixed_reference â‰ˆ 517.7 A vs persistence/forecast â‰ˆ 573 A. "
                "These are scenario results, not operational recommendations."
            )
        else:
            st.info("Run `python soilsens/scripts/matched_comparison.py` to generate this table.")

        st.markdown("**All saved assessment runs**")
        db = S.RUNS / "registry.sqlite"
        if db.exists():
            import sqlite3
            df_db = pd.read_sql("SELECT * FROM runs ORDER BY created DESC", sqlite3.connect(db))
            st.dataframe(df_db, hide_index=True, width='stretch')
        else:
            runs = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
            if runs:
                rows = []
                for rd in reversed(runs):
                    rp = rd / "result.json"
                    if rp.exists():
                        rr = json.loads(rp.read_text())
                        rows.append({"run_id": rd.name, "I_star_A": rr.get("I_star_A"),
                                     "mode": rr.get("mode"), "status": rr.get("status")})
                st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')


# â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â•â• I Â· Results & export


else:
    st.header("I Â· Results & reproducibility")
    tab_reg, tab_exp, tab_scores, tab_num, tab_export = st.tabs([
        "Experiment registry", "Evidence", "Forecast scores", "Numerical checks", "Export"
    ])

    with tab_reg:
        exps = REG.all_experiments()
        rows = []
        for e in exps:
            emoji = REG.STATUS_EMOJI.get(e["status"], "â“")
            rows.append({
                "ID": e["id"], "Title": e["title"],
                "Status": f"{emoji} {e['status']}",
                "Notes": e.get("notes", ""),
                "Reproduce": e.get("reproduction_command") or "â€”",
            })
        st.dataframe(pd.DataFrame(rows), hide_index=True, width='stretch')

    with tab_exp:
        st.markdown("**C05 â€” Darmstadt reconstruction summary (previously computed)**")
        fp = DAR2D / "reconstruction_summary.csv"
        if fp.exists():
            s = pd.read_csv(fp)
            st.dataframe(s, hide_index=True, width='stretch')
            worst = s.loc[s.MAE_C.idxmax()]; best = s.loc[s.MAE_C.idxmin()]
            st.caption(f"MAE ranges {best.MAE_C:.2f} to {worst.MAE_C:.2f} Â°C. "
                       "MF_IV sand conductor errors (22-36 Â°C) unexplained. "
                       "Near-cable drying not reproduced.")
        for img in sorted(DAR2D.glob("*.png")):
            st.image(str(img), caption=img.name)
        st.markdown("---")
        st.markdown("**C09 â€” Matched 4-mode assessment comparison**")
        cmp = SS / "results" / "matched_comparison.csv"
        if cmp.exists():
            st.dataframe(pd.read_csv(cmp), hide_index=True)

    with tab_scores:
        fp = FRES / "forecast_scores_expanded.csv"
        st.dataframe(pd.read_csv(fp).round(4), hide_index=True) if fp.exists() else st.info("Not generated yet.")

    with tab_num:
        st.markdown(
            "**52 numerical tests** cover the radial, 2D cross-section and moisture transport modules "
            "(`proposal/code/07_local_ground_model/`) plus 9 forecast data-leakage tests (`soilsens/tests/`)."
        )
        st.code("python -m pytest proposal/code/07_local_ground_model/ soilsens/tests/ -v", language="bash")
        st.markdown("All 52 + 9 = 61 tests passed at last run (2026-11-12).")

    with tab_export:
        runs = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
        if not runs:
            st.info("No saved runs yet.")
        else:
            sel = st.selectbox("Saved run", [p.name for p in reversed(runs)])
            rd = S.RUNS / sel
            res = json.loads(open(rd / "result.json").read())
            st.json(res)
            for f in sorted(rd.glob("*")):
                st.download_button(f"â¬‡ {f.name}", f.read_bytes(), file_name=f"{sel}_{f.name}")

