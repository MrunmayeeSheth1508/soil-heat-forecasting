"""
matched_comparison.py — run all four background modes under identical installation
and report I* side by side.

Usage (from repository root):
    python soilsens/scripts/matched_comparison.py

Output:
    soilsens/results/matched_comparison.csv
    Console table printed to stdout.

Design rules kept:
  - Background enters ONLY through the far boundary (via adapter).
  - No silent defaults: missing station/issue raises, not fills.
  - observed_future is labelled as retrospective diagnostic.
  - All four modes use the same installation config and conductor limit.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import pandas as pd

from soilsens.src.assessment import service as S
from soilsens.src.physics.adapter import MODES

# ── fixed comparison point ──────────────────────────────────────────────────
STATION   = "NE_Lincoln_8_ENE"
ISSUE_DATE = "2018-05-08"
ISSUE_HOUR = 0
FORECAST_MODEL = "GRU_V3"   # used for trained_forecast mode
INST_ID    = "PGE_ref_30in"
T_LIMIT_C  = 90.0
PRIOR_A    = 250.0
PROPOSED_A = 400.0

# ── run ─────────────────────────────────────────────────────────────────────

def main() -> None:
    import pandas as pd
    rows = []
    for mode in MODES:
        label = {
            "fixed_reference":  "Fixed 25 °C (conservative worst-case)",
            "persistence":      "Persistence (last observed background T)",
            "trained_forecast": "GRU V3 forecast",
            "observed_future":  "Recorded future (retrospective diagnostic — not a forecast)",
        }[mode]

        print(f"  Running mode: {mode} ...", flush=True)
        issue = pd.Timestamp(f"{ISSUE_DATE} {ISSUE_HOUR:02d}:00")
        result = S.assess(
            station=STATION,
            issue=issue,
            mode=mode,
            model=FORECAST_MODEL,
            inst_id=INST_ID,
            T_limit_C=T_LIMIT_C,
            prior_A=PRIOR_A,
            proposed_A=PROPOSED_A,
            save=True,
        )

        search = result.get("search", {})
        I_star   = float(search.get("I_star_A", float("nan")))
        feasible = search.get("feasible", False)
        traj_lim = result.get("traj_at_limit")
        peak_T   = float(result.get("proposed", {}).get("peak_C", float("nan")))
        if feasible and traj_lim is not None:
            # service returns trajectory dict with T_conductor_C
            if hasattr(traj_lim, "get"):
                peak_T = float(traj_lim.get("T_conductor_C", pd.Series([peak_T])).max())

        verified = result.get("verified", result.get("search", {}).get("verified_plus1", False))

        rows.append({
            "mode": mode,
            "description": label,
            "feasible": feasible,
            "I_star_A": round(I_star, 1) if feasible else "—",
            "peak_T_conductor_C": round(peak_T, 1),
            "status": result.get("status", "?"),
        })
        i_str = f"{I_star:.1f}" if feasible else "not feasible"
        print(f"    I* = {i_str} A   peak T = {peak_T:.1f} °C   status={result.get('status')}")

    df = pd.DataFrame(rows)

    # ── save ────────────────────────────────────────────────────────────────
    out_dir = ROOT / "soilsens" / "results"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "matched_comparison.csv"
    df.to_csv(out_path, index=False)

    # ── print table ─────────────────────────────────────────────────────────
    print()
    print("=" * 72)
    print(f"Matched comparison — {STATION}  {ISSUE_DATE} h{ISSUE_HOUR:02d}")
    print("All modes: same installation, same 90 °C conductor limit.")
    print("=" * 72)
    print(df[["mode", "I_star_A", "peak_T_conductor_C", "status"]].to_string(index=False))
    print()
    print(f"Saved to: {out_path}")
    print()
    print("Interpretation note:")
    print("  The difference between fixed_reference and forecast modes reflects")
    print("  the actual background temperature at this event, NOT a universal")
    print("  estimate of forecast benefit.  For mild spring events where the")
    print("  actual background is well below 25 °C the gap will be larger;")
    print("  for summer heatwaves it may be small or zero.")
    print()
    print("  'observed_future' is a retrospective diagnostic: it uses recorded")
    print("  future soil temperatures rather than a forecast.  It is an upper")
    print("  bound on what perfect forecasting could achieve.")


if __name__ == "__main__":
    main()
