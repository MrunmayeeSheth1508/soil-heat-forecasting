# Verified physical correction checkpoint, 17 December 2026

This checkpoint preserves the conservative solver, regression tests, complete Stage 1/2 audit, 89 MF_III diagnostic settings (87 completed, two refused), SF V/VI and MF_IV thermal reconstructions, raw numerical results, invalidated preliminary runs, intermediate executed-source snapshots and source provenance. It does not claim experimental validation. No parameters were fitted by the correction campaign.

The original checkout remains at b6e31bc7dfba6a46e7b47704497cd4ce39f650f2. Historical tracked results remain in their original locations, unchanged. historical_result_provenance.json identifies each inherited result by bytes and baseline tree; where no executed-source hash was recorded, that version remains explicitly unknown. Intermediate post-audit source snapshots and per-run JSON hashes are preserved under work/implementation and in outputs/Physics_Corrections_Evidence.zip. Invalidated/incomplete supplementary passes are labelled and must not be scored as successful experiments.

Start with outputs/Physics_Corrections_Implementation_Report.md and outputs/Stage_3_Reconstruction_Findings.md. Numerical tests pass 129/129; this is not experimental validation. Nominal MF_III sheath MAE remains 20.74/11.21/29.69 C for sand/silt/loam; sand drying remains deficient. Prescribed measured sand moisture is an externally driven diagnostic, not a forecast.

From repository root:

```powershell
python research/20261217_physics_checkpoint/verify_checkpoint.py
python -m pytest soilsens/tests proposal/code/07_local_ground_model -q
python research/20261217_physics_checkpoint/work/implementation/comparison_diagnostics.py --root . --out <new_json>
python soilsens/experiments/darmstadt/audit_reconstruction.py --root . --out <new_directory> --cases reconciled --modes liquid_vapour --warmup-water fixed --end 648 --dt 0.5 --hfine 0.006
python research/20261217_physics_checkpoint/work/implementation/supplementary_reconstructions.py --root . --out <new_nonexistent_directory>
```

Use explicit root/output paths for archived workspace scripts: some original orchestration/packaging scripts retain their original absolute paths and are preserved as execution evidence, not a portable entry point. Main solver inputs are the repository's processed CSVs. The original workbook is retained in inputs/ under its CC BY-NC 4.0 attribution: Verschaffel-Drefke et al. (2021), DOI 10.48328/tudatalib-665; paper DOI 10.3390/en14217189. Third-party full-text extracts and page screenshots remain outside Git; source_documents.json records their hashes and local source locations. The governing V4 PDF remains at its user-supplied location and is identified by hash.

requirements-numerics.txt pins the tested numerical dependencies; environment.json records the complete installed environment. Existing source metadata distinguishes implemented, numerically verified and experimentally unresolved behaviour. No push or main merge is part of this checkpoint.

Archived checkpoint files disable Git text conversion to retain exact execution evidence, including original whitespace. For live source/historical paths, the verifier also recognises explicitly recorded LF-normalised hashes, permitting platform checkout line endings; exact delivered source bytes remain in the changed-files ZIP. This does not change any original result.
