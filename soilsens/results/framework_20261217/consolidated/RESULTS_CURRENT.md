# SoilSens framework continuation

Complete registered framework suite:207passed in154.05s. Subsequent durability/restart-focused checks:9passed in15.47s. Atomic checkpoint state and pointer files now flush and fsync before replacement.

Twelve purged GRU replications and additional temporal/geographic folds have completed. Models were selected using development evidence. Raw moisture remains worse than persistence; explicit development-calibrated blending gives a modest improvement. No evaluation-set architecture selection or field ampacity validation is claimed.

The390-file archive audit finds3,419,208rows,685zero moisture values, no negative/above-one moisture values, no negative rain and no invalid hourly values. Zeros are retained in forecast evaluation. Original-mask/age and static-descriptor V4 gaps remain documented in audit/FRAMEWORK_AUDIT.json.

Physical evidence includes the completed840h convergence controls, all-material MFIV transfer and the20mm surface-grid rain case. Loam and silt discrepancies remain; sand-specific settings are not promoted to universal material properties. Original and issue-water-constrained initialization results remain separate.

Population evaluation uses the original20stratified cases:14pass common frozen/unfrozen/material input admissibility across9modes. Fixed750A trajectories are being evaluated across this population; whole-horizon ratings are being evaluated on a predeclared first-admissible-per-stratum subset. Unfinished prefixes are excluded from complete comparisons.

Completed engineering records at generation: 18. Remaining requests continue with accepted-state journals. ACTIVE_EXECUTION.json identifies the current supervisor. Full request list: engineering_population/specs.json.

Historical expanded/expanded2 results, invalid persistence comparisons, failed two-circuit resume and prior physical formulations remain preserved. The fresh-object journal defect is fixed and regression-tested. Main remains unchanged.

Reproduce: python soilsens/scripts/framework_audit.py; python soilsens/scripts/evaluate_framework.py; python soilsens/scripts/consolidate_framework.py. Training: python soilsens/scripts/verified_training.py --out soilsens/results/framework_20261217/training (completed models skipped). Blocked folds: python soilsens/scripts/blocked_generalization.py. Resume engineering case: python soilsens/experiments/coupled/framework_engineering.py --job <job_id>.

A runtime interruption left several NUL-filled pointer files. Corrupt originals and failed evaluations are retained under durability_recovery; only finite state arrays with matching trajectory times and checksums were recovered. An explicit I/O-only source-identity migration is recorded. Interrupted prefixes are not rated results.
