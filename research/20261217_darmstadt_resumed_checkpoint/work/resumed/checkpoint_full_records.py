from pathlib import Path
import hashlib,json,shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/resumed_20261217';workspace=Path.cwd()
snap=b/'source_snapshots/full_records_v2';sources=['soilsens/experiments/darmstadt/audit_reconstruction.py','soilsens/experiments/darmstadt/locked_temperature_hydraulics.py','soilsens/experiments/darmstadt/checkpoint_io.py','soilsens/experiments/darmstadt/full_sf_reconstruction.py','soilsens/experiments/darmstadt/assess_mechanisms.py']
for rel in sources:
 p=snap/rel;p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(r/rel,p)
for rel in ['recover_locked_baseline.py','diagnose_balanced_failure.py']:
 shutil.copy2(workspace/'work/resumed'/rel,b/rel)
(snap/'manifest.json').write_text(json.dumps({rel:hashlib.sha256((r/rel).read_bytes()).hexdigest() for rel in sources},indent=2),encoding='utf8')
note='''

## Full-record checkpoint and stronger temperature constraint

The untuned full reconstruction has completed: SF V/VI four declared cross-run moisture scenarios through 1224 h (both conductor and pipe targets), all 12 MF IV CL/EVU/PV bed/record combinations, and all three MF III beds through 840 h with closed water boundaries. Full-record MF III sheath MAE is 21.145/11.362/29.886 C for sand/silt/loam. The 24–648 h drying and post-648 h periods are evaluated separately in the assessment outputs; full-record final moisture is not the severe-drying endpoint.

An important stronger hydraulic constraint is complete: a common, unmeasured fixed-wet-conduction soil-temperature history driven by measured sheath produces sand drying 0.079186, compared with 0.015473 when only sheath temperature is constrained and soil temperature evolves. Measured drying is 0.108989. End probe-region temperatures differ by 11.49 C. This demonstrates interaction between thermal-field evolution and hydraulic transport; it does not identify the actual field temperature or validate a new hydraulic law. The 0.5 versus 1 h locked-temperature trajectories differ by at most 1.82e-5 moisture fraction through the available 432 h overlap. The baseline's completed full state was recovered after a report-only path exception; missing phase/energy accumulators are explicitly unavailable, not zero.

The balanced coupled continuation remains a numerical failure at 598.5 h, not a successful 648 h comparison. At its driest accepted active cell, head is -99930.98 m near the assumed -1e5 m endpoint and the maintained background includes a local water sink. The source is not a measured distributed physical forcing. Fine Cartesian, common-temperature background/gravity/phase controls, and separate measured-rain/Epot=0 sensitivities remain active at this checkpoint. No fitted contact or other best-MAE correction is adopted. Full-state restoration now also rolls back after physical-state rejection (four focused tests pass).
'''
for file in ['soilsens/PROGRESS.md','soilsens/V4_TRACEABILITY.md']:
 p=r/file;p.write_text(p.read_text(encoding='utf8')+note,encoding='utf8')
(b/'FULL_RECORD_CHECKPOINT.md').write_text(note,encoding='utf8')
# Preserve process failures and their executed sources as execution evidence.
logs=b/'execution_logs_checkpoint';logs.mkdir(exist_ok=True)
for name in ['full_sf.log','full_sf_v2.log','full_mfiii.log','full_mfiv.log','locked_temperature.log','rain_only_mfiii.log']:
 shutil.copy2(workspace/'work/resumed'/name,logs/name)
print('Full records, recovered state and source versions prepared for checkpoint.')
