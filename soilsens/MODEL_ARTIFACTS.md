# Current forecasting models and three-seed evidence

Use branch **`codex/physics-audit-corrections`**. Main intentionally retains the older project state until an approved merge. All four variants of the corrected campaign have **three completed seeds: 20260001, 20260002 and 20260003** (12 fits).

| Artifact family | Location | Interpretation |
|---|---|---|
| Current corrected three-seed campaign | [results/framework_20261217/training/](results/framework_20261217/training/) | `purged_replicated_v2`: 12 best checkpoints, 12 restart checkpoints and 36 prediction archives |
| Current registered selections | [models/verified/registry.json](models/verified/registry.json) | One validation-selected checkpoint per variant, chosen among its three seeds; not a three-model ensemble |
| Per-seed metrics | [Three_Seed_Metrics.csv](results/framework_20261217/consolidated/Three_Seed_Metrics.csv) | Scores for the corrected campaign |
| Seed variability | [Three_Seed_Spread.csv](results/framework_20261217/consolidated/Three_Seed_Spread.csv) | Between-seed variability, separate from physical uncertainty |
| Artifact integrity/provenance | [MULTISEED_ARTIFACT_MANIFEST.json](results/framework_20261217/MULTISEED_ARTIFACT_MANIFEST.json) | All paths, sizes, committed Git object IDs, SHA256 hashes, prediction shapes and selection checks |
| Historical three-seed campaign | [models/multiseed/](models/multiseed/), [results/forecast/multiseed/](results/forecast/multiseed/) | Earlier campaign; preserved separately, not substituted for corrected results |
| Historical single-seed files | `models/gru_V1.pt` through `models/gru_V4.pt` | Original Phase 2 artifacts; the legacy UI guide refers to these |

The current registered `GRUr_V4` uses **seed 20260003**, selected using 2016–2017 validation evidence. Its checkpoint is [V4_s20260003/model.pt](results/framework_20261217/training/V4_s20260003/model.pt). Seeing one selected operational checkpoint does not mean only one seed was trained. Training uses 2012–2015; validation is not an untouched evaluation set. No new training or model selection was performed for this repository audit.

Each `V*_s2026000*` directory contains:

- `model.pt`: the best validation-selected checkpoint for that run.
- `latest.pt`: restart state including optimizer and RNG state.
- `request.json`, `COMPLETED.json`, `learning_curve.csv`: configuration, completion/checksum and training history.
- `pred_val.npz`, `pred_eval_all.npz`, `pred_eval_spell.npz`: forecasts and aligned station/time identifiers for all three splits.

The audit checks ZIP CRCs, all model checksums, three distinct checkpoints and temperature prediction arrays per variant, identical issue alignment across seeds, and exact committed Git blob bytes. The selected registry entries must agree with the minimum recorded validation loss; evaluation scores do not choose the model. GitHub cannot render `.pt` and `.npz` arrays as tables; the files remain downloadable Git objects.

## Dataset and source provenance

The corrected runner consumes the committed [models/cache/](models/cache/) datasets and applies chronological train/validation target-window purging on load. Its required [purged scaler](models/cache_purged/scaler.pkl) is committed. Ignored `models/cache_purged/*.npz` caches are regenerable and are not missing required inputs to this runner. See [protocol.json](results/framework_20261217/training/protocol.json) and [split_manifest.json](results/framework_20261217/training/split_manifest.json).

The exact executed driver is archived in [training/verified_training.py](results/framework_20261217/training/verified_training.py), alongside `train.py` and `data.py`. The current driver was subsequently extended; the audit resolves the original recorded source hashes to those immutable snapshots. It does not silently relabel a newer driver as the executed version.

Run the read-only audit from the repository root:

```powershell
python soilsens/scripts/audit_multiseed_artifacts.py --revision HEAD
```

To regenerate the manifest explicitly, add `--write-manifest soilsens/results/framework_20261217/MULTISEED_ARTIFACT_MANIFEST.json`. The manifest records its audited commit; a later commit containing only the manifest/index can retain the same verified model/data blobs.

The engineering design uses the development-selected registered model through the [final assessment API](results/final_design_20261218/API_UI_HANDOVER.md). See [final research results](results/final_design_20261218/FINAL_DESIGN_RESULTS.md) and [reproduction instructions](results/final_design_20261218/REPRODUCE_FINAL.md). Historical single-seed and earlier three-seed results remain preserved. The UI is unchanged.
