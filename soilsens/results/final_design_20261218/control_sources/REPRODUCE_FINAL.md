# Reproduce the consolidated SoilSens design

Work from the repository root on `codex/physics-audit-corrections`. The archived campaign helpers preserve their executed Windows workspace path when that path exists, otherwise they derive the repository from their archived location. On a machine with both the original worktree and a second checkout, inspect their resolved R/B paths before launching; do not assume they target the second checkout. The production API uses package-relative project paths. Alternate-platform execution is not independently verified. Do not merge main. The baseline campaign is frozen at e0a3284280f5723b36d0cc1b0422a94b8219fe7e; final adoption source/test identity is CURRENT_VERIFICATION.json. BASELINE.json and the historical source/result directories remain authoritative for earlier experiments.

Use the recorded Python 3.12 environment and repository requirements. The installed interpreter for the executed Windows campaign is `C:\Users\jtani\AppData\Local\Programs\Python\Python312\python.exe`. Numerical stages use one OpenMP/OpenBLAS thread and a single numerical worker at a time. NUMERICAL_RUNTIME.json records the exact interpreter, platform and key package versions; runtime_packages.txt preserves the installed distribution versions without installation URLs. These record the observed Windows environment; fresh-environment installation is not independently verified. Saved artifacts and source hashes remain the reproducibility contract.

First check exact archived source bytes, including line endings:

```powershell
python soilsens/results/final_design_20261218/control_sources/restore_final_sources.py
```

If a checkout's line-ending conversion changed those bytes, stop running experiments and explicitly use `--restore` to copy the checksummed verified source archive. This restores the actual recorded source; it does not migrate or weaken checkpoint signatures. Do not restore over unrelated new source changes without preserving them first. Historical baseline source archives remain separate.

Run the final numerical/API/forecast integration verification:

```powershell
python -m pytest soilsens/tests proposal/code/07_local_ground_model -q -p no:cacheprovider
```

The recorded gate is 233 passing tests. Its log and SHA256 source bindings remain in CURRENT_VERIFICATION.json/full_verification.txt; earlier 223-, 230- and 231-test records are preserved. The final profile options, numerical defaults and builder geometry are in RECOMMENDED_CONFIGURATIONS.json and DEFAULT_INSTALLATION_GEOMETRY.json. The recommended public callable is `soilsens.src.assessment.assess_final`; see API_UI_HANDOVER.md.

Resume the sequential main targeted campaign:

```powershell
python -u soilsens/results/final_design_20261218/control_sources/final_design_campaign.py
```

It retains completed source-bound engineering cases, using COMPLETED_STAGE_REUSE.json for the explicitly inventoried historical-source stages (including superseded initialization controls), and restores unfinished warm-ups/current candidates from their checksummed journals, and resumes an interrupted physical reconstruction from its latest accepted state into a new attempt directory. Completed-stage reuse checks immutable receipt and evidence hashes, while unfinished journals still require exact current source/request identity. It never overwrites an earlier physical attempt. Controller logs append across resumes. A completed physical/numerical refusal is preserved for diagnosis, not silently retried with changed parameters. A per-campaign OS lock prevents a second copy of this scheduler. Do not concurrently invoke individual requests against the same journal.

The first two complete public-API override replays are retained under `engineering/closed_*_dry_GRU`, with their exact pre-hour-normalization wrapper identity. Only the no-override operational-hour path changed afterward. Their physical/override branch is unchanged, and their complete outputs match archived numerical cases exactly; they do not need repeating. The main new campaign has 10 requests, including a full registered-forecaster operational replay, three rainfall equivalents, two full-horizon initialization-buffer checks, three fine-reference rain-case current searches and a fine-timestep cyclic search. The physical 840 h stage is a separate sequential gate before the three fine-reference searches.

The exact 840 h command, as issued by the controller, is:

```powershell
python -u soilsens/experiments/darmstadt/electrical_correction_screen.py --root . --out soilsens/results/final_design_20261218/physical/attempt01 --angular 32 --h-fine .002 --h-max-y .01 --dt .25 --warm-mode thermal --warm 96 --cases cass_cond_gain7_integral_rain --evap-ra 25 --end 840
```

That output must not already exist. Prefer the campaign helper for interruption/resume: it supplies the state SHA, source-consistent prefix records and original issue checkpoint automatically. Saved issue/accepted/final states, source hashes, applied request and 24 h progress CSVs remain in each attempt. A prefix is never scored as a complete experiment. The original thermal-only initialization and Ra25 demand scenario remain explicit; the engineering API uses its own coupled prior-load history. Their configurations/initial states are not treated as interchangeable.

After the three reference-grid rain ratings finish, replay the forecast-derived currents under observed future environmental inputs:

```powershell
python -u soilsens/results/final_design_20261218/control_sources/final_reference_replays.py
python -u soilsens/results/final_design_20261218/control_sources/final_surface_reference.py
```

The surface helper runs a separate matched pair using the exact recommended surface-reference profile, 750 A, explicit zero evaporative demand, and observed/GRU environmental inputs. These two additional full 72 h replays are retrospective model references, not experimentally measured ampacity. Keep their source-bound journals and full-horizon conservation results. The earlier four complete screening groups/32 replays remain separate unchanged evidence; their validity is established by EVIDENCE_REUSE_VERIFICATION.json, not by relabelling them as fine-grid runs. Also run `final_initialization_revalidation.py` for the corrected declared-start thermal+water pair, and `final_surface_reference.py` for the matched observed/GRU750Apair on the exact fine surface engineering profile. The earlier two 48 h runs retain the diagnosed 0.208961°C thermal-buffer offset and are superseded as final initialization evidence. The finisher executes/reuses these stages sequentially after the main stage.

Regenerate complete-only final tables, figures, traceability, checked state fields and report:

```powershell
python soilsens/results/final_design_20261218/control_sources/consolidate_final_design.py
python soilsens/results/final_design_20261218/control_sources/verify_final_evidence_reuse.py
python soilsens/results/final_design_20261218/control_sources/final_design_v4.py
python soilsens/results/final_design_20261218/control_sources/final_physical_fields.py
python soilsens/results/final_design_20261218/control_sources/final_design_report.py
```

Run the final source/result consistency gate after all declared stages are complete:

```powershell
python soilsens/results/final_design_20261218/control_sources/final_freeze_validation.py
```

The fields script reconstructs the declared experimental model and verifies configuration/grid/material/state signatures before drawing. It does not integrate or assimilate future observations. An incompatible state is refused, not interpolated to make a plot.

For a fresh independent numerical repeat, use new output/journal directories and preserve the original requests/receipts. Do not delete old outputs or weaken source mismatch checks. Forecast source arrays, checkpoint/scaler hashes, temporal split, material data and observation masks remain unchanged in this adoption stage; retraining is neither required nor performed. Historical retraining commands remain in the previous framework reproduction guide.

Verified research checkpoints can be committed/pushed using `checkpoint_final_design.py --message "..."`. It checks branch and exact regression-verified source/test hashes before staging final-stage evidence. The scheduler temporarily pauses its own numerical worker for consistent physical partial-state checkpoints and resumes it afterward. It pushes only `HEAD:codex/physics-audit-corrections`, never main. Raw process logs are preserved byte-for-byte; blank log lines are not numerical failures.

FINAL_DELIVERY_STATUS.json distinguishes completion of this targeted adoption stage from completion of every original V4 experiment or field validation. Failed experiments and unresolved material/convergence/atmospheric/prehistory findings remain in the registers.

After the final checkpoint, verify both working evidence and actual committed Git blob bytes (including recorded line endings):

```powershell
python soilsens/results/final_design_20261218/control_sources/verify_final_blob_audit.py
```

This read-only audit requires a clean correction-branch checkout, exact restored verified sources and the completed freeze. It does not rerun or replace the regression suite.
