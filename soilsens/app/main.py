"""SoilSens Phase 2 prototype. Launch:  streamlit run soilsens/app/main.py   (from the repository root)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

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

SS = ROOT / "soilsens"
FRES = SS / "results" / "forecast"
DAR = ROOT / "proposal" / "results" / "darmstadt_reconstruction_2d"
DEPTHS = L.DEPTHS_CM
OBS_C, FC_C, REC_C = "#1f77b4", "#d62728", "#2ca02c"

st.set_page_config(page_title="SoilSens", layout="wide")
page = st.sidebar.radio("SoilSens", ["1 Soil observations", "2 Forecasts", "3 Installation", "4 Simulation & ampacity",
                                    "5 Evidence", "6 Export"])
st.sidebar.caption("Blue = observed, red = forecast, green = recorded future (retrospective). "
                   "Previously computed results are labelled as such.")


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
    fig = make_subplots(rows=2 if rain is not None else 1, cols=1, shared_xaxes=True,
                        row_heights=[0.78, 0.22] if rain is not None else [1], vertical_spacing=0.04)
    for c in cols:
        fig.add_trace(go.Scatter(x=df.index, y=df[c], name=c.split("_")[1], mode="lines"), row=1, col=1)
    if rain is not None:
        fig.add_trace(go.Bar(x=rain.index, y=rain.values, name="rain (mm/h)", marker_color="#7f7f7f"), row=2, col=1)
    fig.update_layout(title=title, yaxis_title=unit, height=520 if rain is not None else 400, margin=dict(t=40))
    return fig


# ------------------------------------------------------------------------------------------------ page 1
if page.startswith("1"):
    st.header("Soil observations and heat-spell analysis")
    c1, c2, c3 = st.columns(3)
    stn = c1.selectbox("Station", stations, index=stations.index("NE_Lincoln_8_ENE") if "NE_Lincoln_8_ENE" in stations else 0)
    ev = _events(); ev = ev[(ev.station == stn) & (ev.variant == "primary")].reset_index(drop=True)
    if ev.empty:
        st.warning("No primary-definition heat spells at this station."); st.stop()
    lab = [f"{r.start:%Y-%m-%d} to {r.end:%Y-%m-%d} ({int(r.n_days)} d)" for r in ev.itertuples()]
    k = c2.selectbox("Recorded heat spell", range(len(ev)), format_func=lambda i: lab[i])
    before = c3.slider("Days before / after", 3, 30, 10)
    depths = st.multiselect("Depths (cm)", DEPTHS, default=DEPTHS)
    row = ev.iloc[k]; df = _station_df(stn)
    w = df.loc[row.start - pd.Timedelta(days=before): row.end + pd.Timedelta(days=before)]
    an = A.anomaly_df(df).loc[w.index]
    cols = [f"ST_{d}cm" for d in depths]; mcols = [f"SM_{d}cm" for d in depths]
    f1 = ts_fig(w, cols, "Soil temperature", "deg C")
    f1.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1), fillcolor="orange", opacity=0.2, line_width=0)
    st.plotly_chart(f1, width='stretch')
    f2 = ts_fig(w, mcols, "Soil moisture (volumetric)", "m3/m3", rain=w["P_mm"])
    f2.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1), fillcolor="orange", opacity=0.2, line_width=0)
    st.plotly_chart(f2, width='stretch')
    f3 = ts_fig(an, [f"anom_ST_{d}cm" for d in depths], "Temperature anomaly vs trailing 30-day mean (causal reference)", "deg C")
    f3.add_vrect(x0=row.start, x1=row.end + pd.Timedelta(days=1), fillcolor="orange", opacity=0.2, line_width=0)
    st.plotly_chart(f3, width='stretch')
    pm = pd.DataFrame([dict(depth_cm=d, peak_anomaly_C=row.get(f"peakanom{d}"), response_day=row.get(f"therm{d}_day"),
                            response_status=row.get(f"therm{d}")) for d in DEPTHS])
    st.subheader("Depth-specific response for this event (saved event inventory)")
    st.dataframe(pm, hide_index=True)
    m = L.load_station_metadata()
    st.caption(f"Station {stn}. Heat-spell definition and metrics come from the saved Phase-3 event inventory "
               f"(results/03_phase3_events_and_pilotA/event_inventory.csv). Anomaly curves above use a trailing 30-day mean, "
               f"which is a display reference and not the inventory's own anomaly definition.")
    with st.expander("Research findings", expanded=True):
        for f in A.RESEARCH_FINDINGS:
            st.markdown(f"**{f['title']}**  \n{f['text']}  \n*Source: {f['source']}*")
    st.subheader("Depth response across all stations (primary events)")
    st.dataframe(A.depth_response_summary(_events().query("variant == 'primary'")).round(2), hide_index=True)

# ------------------------------------------------------------------------------------------------ page 2
elif page.startswith("2"):
    st.header("Soil temperature and moisture forecasts")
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
    fig.add_trace(go.Scatter(x=fc["fut_time"], y=fc[fk][:, d], name=f"forecast ({model})", line=dict(color=FC_C, dash="dash")))
    show = st.checkbox("Reveal recorded future (retrospective evaluation only)", value=True)
    if show:
        fig.add_trace(go.Scatter(x=fc["fut_time"], y=fc[rk][:, d], name="recorded future", line=dict(color=REC_C)))
    fig.add_vline(x=pd.Timestamp(issue), line_dash="dot")
    fig.update_layout(height=420, yaxis_title="deg C" if var == "temperature" else "m3/m3", title=f"{stn}, {dep} cm, issue {issue}")
    st.plotly_chart(fig, width='stretch')
    fp = FRES / "forecast_scores_expanded.csv"
    if fp.exists():
        sc = pd.read_csv(fp)
        st.subheader("Retrospective evaluation 2018-2021 (previously computed; all stations)")
        sp = st.radio("Evaluation set", ["eval_all", "eval_spell"], horizontal=True,
                      format_func=lambda s: "all daily 08:00 issues (stride 3)" if s == "eval_all" else "heat-spell issues")
        t = sc[(sc.split == sp) & (sc.variable == var) & (sc.window == "h1_72")]
        piv = t.pivot_table(index="model", columns="depth_cm", values="MAE").round(3)
        st.markdown(f"**MAE of {var} (leads 1-72 h) by model and depth**")
        st.dataframe(piv)
        tw = sc[(sc.split == sp) & (sc.variable == var) & (sc.depth_cm == dep)].pivot_table(index="model", columns="window", values="MAE").round(3)
        st.markdown(f"**MAE at {dep} cm by lead window**"); st.dataframe(tw)
        lp = FRES / "forecast_scores_by_lead.csv"
        if lp.exists():
            lead = pd.read_csv(lp); lead = lead[(lead.split == sp) & (lead.variable == var) & (lead.depth_cm == dep)]
            lf = go.Figure()
            for mname, g in lead.groupby("model"):
                lf.add_trace(go.Scatter(x=g.lead_h, y=g.MAE, name=mname))
            lf.update_layout(height=320, xaxis_title="lead (h)", yaxis_title="MAE", title=f"Error by lead, {dep} cm")
            st.plotly_chart(lf, width='stretch')
        pp = FRES / "forecast_paired_differences.csv"
        if pp.exists():
            st.markdown("**Paired MAE differences (positive = first model better), 95% station-block bootstrap interval**")
            st.dataframe(pd.read_csv(pp).query("variable == @var").round(4), hide_index=True)
    else:
        st.info("Evaluation tables are not yet generated (run soilsens/scripts/evaluate_forecasts.py).")
    st.markdown("""| Forecast configuration | What it tests |
|---|---|
| GRU_V1 temperature history (+ air temperature, solar, humidity, calendar) | Reference learning model |
| GRU_V2 + past rainfall | Added rainfall information |
| GRU_V3 + current moisture (trailing 24 h) | Present wetness |
| GRU_V4 + moisture history | Preceding wetting/drying trajectory |""")
    st.caption("The model forecasts background ground conditions. The 2018-2021 evaluation is retrospective; the earlier "
               "benchmark scores in results/06_forecast_benchmark apply to the original temperature-only targets.")

# ------------------------------------------------------------------------------------------------ page 3
elif page.startswith("3"):
    st.header("Cable installation setup")
    inst_id = st.selectbox("Supported installation preset", list(S.INSTALLATIONS), format_func=lambda k: S.INSTALLATIONS[k]["label"])
    cfg = S.build_cfg(inst_id, [-96, 72], [15, 15], "display only")
    val = S.R.val
    ct = list(cfg["cable_types"].values())[0]; inst = cfg["installation"]
    c1, c2 = st.columns([1, 1])
    with c1:
        st.subheader("Documented inputs")
        rows = [("Burial depth (cable axis below grade)", f"{val(inst['burial']['depth_m']):.3f} m", inst["burial"]["reference"]),
                ("Cables", f"{len(cfg['cables'])} (single cable, radial model)", "supported configuration"),
                ("Duct", f"4 in Sch 40 PVC, ID {val(inst['ducts'][0]['inner_diameter_m'])*1000:.1f} mm, wall {val(inst['ducts'][0]['wall_m'])*1000:.2f} mm",
                 inst["ducts"][0]["inner_diameter_m"].get("source")),
                ("Backfill", f"circle-equivalent, outer radius {val(inst['backfill']['outer_radius_m']):.2f} m", "scenario geometry"),
                ("Backfill moisture (scenario)", f"{val(cfg['local_state']['backfill']['theta']):.2f} m3/m3", cfg['local_state']['backfill']['theta'].get("source")),
                ("Native-soil moisture (scenario)", f"{val(cfg['local_state']['native_near']['theta']):.2f} m3/m3", cfg['local_state']['native_near']['theta'].get("source")),
                ("Previous loading", "250 A reference profile, 96 h", cfg["loading"]["previous"]["current_A"]["source"]),
                ("Conductor temperature limit", "90 C (user adjustable on the next page)", "EPR/XLPE normal rating")]
        st.dataframe(pd.DataFrame(rows, columns=["Item", "Value", "Provenance"]), hide_index=True)
        st.caption("Unsupported here: trefoils, multicore cables, multiple circuits, rectangular trenches (they need the 2D solver). "
                   "The catalogue holds more cables than this demonstration can simulate reliably.")
    with c2:
        st.subheader("Cross-section (schematic, to scale)")
        rb = val(inst["backfill"]["outer_radius_m"]); di = val(inst["ducts"][0]["inner_diameter_m"]) / 2
        do = di + val(inst["ducts"][0]["wall_m"]); depth = val(inst["burial"]["depth_m"])
        layers = ct["layers"]; fig = go.Figure()
        def circ(r, col, name, fill=None):
            fig.add_shape(type="circle", x0=-r, x1=r, y0=depth - r, y1=depth + r, line=dict(color=col), fillcolor=fill)
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(color=fill or col), name=name))
        fig.add_shape(type="rect", x0=-1.2, x1=1.2, y0=-0.05, y1=0.0, fillcolor="#8c564b", line_width=0)
        fig.add_shape(type="rect", x0=-1.2, x1=1.2, y0=0.0, y1=depth + 0.8, fillcolor="rgba(205,170,125,0.35)", line_width=0)
        circ(rb, "#ff7f0e", "backfill", "rgba(255,200,120,0.6)"); circ(do, "#555", "duct wall", "#999"); circ(di, "#333", "duct interior", "#eee")
        for L_ in reversed(layers):
            circ(val(L_["r_outer_m"]), "#444", L_["material_ref"], "#d62728" if L_["material_ref"] == "copper" else None)
        fig.update_yaxes(autorange="reversed", scaleanchor="x", title="depth below grade (m)"); fig.update_xaxes(range=[-1.0, 1.0], title="lateral (m)")
        fig.add_annotation(x=0, y=0.0, text="ground surface", showarrow=False, yshift=12)
        fig.add_annotation(x=0.0, y=depth + 0.75, text="far boundary at radius 2 x burial depth (steady-resistance approximation)", showarrow=False, font=dict(size=10))
        fig.update_layout(height=520)
        st.plotly_chart(fig, width='stretch')
    st.info("The soil forecast describes conditions away from cable heating. The installation model adds the cable's own local heating.")

# ------------------------------------------------------------------------------------------------ page 4
elif page.startswith("4"):
    st.header("Thermal simulation and ampacity assessment")
    iss = _issues(); iss = iss[(iss.split == "val") & iss.init_ok & iss.past_ok & iss.out20_ok & iss.out50_ok]
    c1, c2, c3 = st.columns(3)
    stn = c1.selectbox("Station", sorted(iss.station.unique()), key="as")
    issue = c2.selectbox("Forecast issue", list(iss[iss.station == stn].issue.sort_values()), format_func=lambda t: f"{t:%Y-%m-%d %H:%M}", key="ai")
    mode = c3.selectbox("Environmental information", MODES, format_func=lambda m: MODE_LABEL[m])
    c4, c5, c6, c7 = st.columns(4)
    model = c4.selectbox("Forecast model", [m for m in INF.available_models() if m != "persistence"], index=2)
    limit = c5.number_input("Conductor limit (C)", 60.0, 120.0, 90.0)
    prior = c6.number_input("Previous load (A)", 0.0, 1000.0, 250.0)
    prop = c7.number_input("Proposed constant load (A)", 0.0, 1500.0, 250.0)
    fixed = st.number_input("Fixed reference ground temperature (C), used only for the fixed mode", 0.0, 40.0, 25.0)
    if st.button("Run assessment (thermal simulation + whole-horizon current search)"):
        with st.spinner("Running (about 15-25 s) ..."):
            st.session_state["res"] = S.assess(stn, issue, mode, model, "PGE_ref_30in", limit, prior, prop, fixed)
    r = st.session_state.get("res")
    if r:
        if r["status"] != "ok":
            st.error(f"Run status: {r['status']}. {r.get('error') or r.get('search', {}).get('note', '')}")
        a, b, c, d = st.columns(4)
        a.metric("Permissible constant current", f"{r['I_star_A']:.1f} A" if r.get("I_star_A") else "n/a")
        b.metric("Peak conductor T at limit", f"{r['limit_peak_C']:.2f} C" if r.get("limit_peak_C") else "n/a")
        c.metric("Proposed load: peak / margin", f"{r['proposed']['peak_C']:.1f} C / {r['proposed']['min_margin_C']:.1f} C" if "proposed" in r else "n/a")
        d.metric("Time of maximum", f"{r.get('t_peak_h', float('nan')):.1f} h after issue")
        rd = S.RUNS / r["run_id"]
        tp = pd.read_csv(rd / "trajectory_proposed.csv") if (rd / "trajectory_proposed.csv").exists() else None
        tl = pd.read_csv(rd / "trajectory_at_limit.csv") if (rd / "trajectory_at_limit.csv").exists() else None
        bg = pd.read_csv(rd / "background_series.csv")
        fig = go.Figure()
        if tp is not None: fig.add_trace(go.Scatter(x=tp.t_h, y=tp.T_conductor_C, name=f"conductor, proposed {r['proposed_A']:.0f} A"))
        if tl is not None: fig.add_trace(go.Scatter(x=tl.t_h, y=tl.T_conductor_C, name=f"conductor at limit {r['I_star_A']:.0f} A"))
        fig.add_trace(go.Scatter(x=bg.t_h[bg.t_h >= 0], y=bg.T_background_C[bg.t_h >= 0], name="background at burial depth", line=dict(dash="dot")))
        fig.add_hline(y=r["T_limit_C"], line_color="red", annotation_text="limit")
        fig.update_layout(height=430, xaxis_title="hours after issue", yaxis_title="deg C"); st.plotly_chart(fig, width='stretch')
        regcols = [c for c in (tl.columns if tl is not None else []) if c.startswith("T_") and c not in ("T_conductor_C", "T_background_C")]
        if regcols:
            f2 = go.Figure()
            for c_ in regcols: f2.add_trace(go.Scatter(x=tl.t_h, y=tl[c_], name=c_))
            f2.update_layout(height=320, title="Other regional temperatures at the limit current", xaxis_title="h", yaxis_title="deg C")
            st.plotly_chart(f2, width='stretch')
        st.json({k: r[k] for k in ("verification", "search", "background_provenance", "scope") if k in r})
        st.caption(f"Run {r['run_id']} (saved). The current search is a whole-horizon constant-current constraint, "
                   "not independent hourly ratings.")
    st.warning("Not available in this integrated path (not faked): 2D temperature map with time slider and local moisture "
               "maps. They need the 2D/coupled solver, whose step interface and evaluation are still in progress; the "
               "radial model used here is thermal-only with scenario local moisture.")

# ------------------------------------------------------------------------------------------------ page 5
elif page.startswith("5"):
    st.header("Experimental evidence and comparisons")
    tab = st.tabs(["A. Darmstadt reconstruction", "B. Reference comparisons", "C. Forecast evaluation", "D. Numerical checks"])
    with tab[0]:
        st.markdown("**Previously computed** reconstruction of the Darmstadt experiments (sheath/pipe and conductor "
                    "temperatures, same-run moisture). These are model-minus-measurement errors; mismatches are reported, not tuned away.")
        fp = DAR / "reconstruction_summary.csv"
        if fp.exists():
            s = pd.read_csv(fp)
            st.dataframe(s, hide_index=True)
            worst = s.loc[s.MAE_C.idxmax()]; best = s.loc[s.MAE_C.idxmin()]
            st.caption(f"MAE ranges from {best.MAE_C:.2f} C to {worst.MAE_C:.2f} C across rows. Sand and loam MF_IV conductor "
                       "errors of 22-36 C remain unexplained, and the strong near-cable sand drying is not reproduced.")
        for img in sorted(DAR.glob("*.png")):
            st.image(str(img), caption=img.name)
    with tab[1]:
        runs = S.RUNS / "registry.sqlite"
        if runs.exists():
            import sqlite3
            df = pd.read_sql("select * from runs order by created desc", sqlite3.connect(runs))
            st.markdown("Saved assessments. Matched mode comparisons use the same station, issue, installation, limit and loading:")
            st.dataframe(df, hide_index=True)
        cmp = SS / "results" / "matched_comparison.csv"
        if cmp.exists():
            st.dataframe(pd.read_csv(cmp), hide_index=True)
        else:
            st.info("Run soilsens/scripts/matched_comparison.py to produce the matched comparison table.")
    with tab[2]:
        fp = FRES / "forecast_scores_expanded.csv"
        st.dataframe(pd.read_csv(fp).round(4), hide_index=True) if fp.exists() else st.info("not generated yet")
    with tab[3]:
        st.markdown("Numerical verification (separate from experimental agreement): 46 tests of the radial, 2D and moisture modules "
                    "(`proposal/code/07_local_ground_model`) and the forecast data-leakage tests (`soilsens/tests`). Run `pytest`.")

# ------------------------------------------------------------------------------------------------ page 6
else:
    st.header("Results export")
    runs = sorted(p for p in S.RUNS.glob("*") if p.is_dir()) if S.RUNS.exists() else []
    if not runs:
        st.info("No saved runs yet.")
    else:
        sel = st.selectbox("Saved run", [p.name for p in reversed(runs)])
        rd = S.RUNS / sel
        res = json.load(open(rd / "result.json"))
        st.json(res)
        for f in sorted(rd.glob("*")):
            st.download_button(f"Download {f.name}", f.read_bytes(), file_name=f"{sel}_{f.name}")

