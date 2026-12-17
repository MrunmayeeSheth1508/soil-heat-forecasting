from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting')
text='''# Independent mechanism assessment and reintegration decision

This decision is recorded before the new complete-record reconstruction. It does not depend on selecting the smallest error from the pending control matrix.

## Thermal discrepancy

The completed source audit reconciles the original workbook, current units and electrical-loss arithmetic. The current preprocessing error is below 0.3% for checked records; the small AC correction and experimental open screens/low voltage do not support a missing order-one heat multiplier. The polymer envelope already represents unresolved cable layers. An arbitrary larger internal resistance does not explain the exterior-sheath discrepancy.

SF V/VI measured-pipe internal controls demonstrate a large SF V placement/air-closure ambiguity, while SF VI is much less placement-sensitive. The separate MF IV CL calibration produced an effective resistance 0.50605746 K m/W; frozen EVU/PV evaluation did not establish transfer. MF III prescribed-moisture, local dry-layer and heated-initial-field scenarios move predictions without identifying actual contact, sensor angle/support or the true spatial initial state. The thermal investigation is complete as a bounded hypothesis assessment; it has not identified a unique physical correction that validates temperatures.

## Hydraulic discrepancy

An independently executed 648 h 4 mm sand run using measured sheath temperature and an explicit dry-retention endpoint gives probe drying 0.0154734 versus measured 0.10898923. The imposed temperature is an input, not temperature prediction skill. Low electrical heating therefore is not the sole cause of weak drying under these assumptions. Phase ledgers show that the nominal FDR region can receive vapour while losing liquid; drying at the hot boundary does not imply drying throughout the sensor region.

Radial dry-tail, measured-retention Mualem, thermal-liquid, no-liquid, enhancement ablations and fine-space/time studies independently test hydraulic mechanisms. The capillary alternative is supported by a sand measured-K holdout within its measured range, but dry K below theta=0.0584 remains unmeasured. The literature-shaped Cass/Saito scenarios are not identified by measured clay fraction, and do not recover severe drying in the completed radial problem. They remain uncertainty scenarios. The additional full-field background/boundary/gravity/constitutive controls and Cartesian refinement quantify remaining numerical/closure limits; incomplete or failed cases are not successful predictions.

## Reintegration policy

Retain the corrected conservative formulation and material ownership. Do not adopt fitted contact, prescribed dry zones, clay fractions, a global heat factor, or a conductivity multiplier. The dry-retention/thermal continuation options remain explicitly sourced assumptions and off by default. New full-record runs use the current numerical solver with these physical defaults, exact same-run current processing and reconciled geometry. This is a transparent reevaluation of unresolved physics, not a successful calibration or field validation.

Run SF V/VI complete internal-plus-ground models with joint conductor and outer-pipe targets, and MF IV CL/EVU/PV with their own current/weather records and declared cross-run moisture scenarios. Run MF III through the full available 840 h, and score 24–648 h drying separately from subsequent rain/rewetting. Closed water boundaries omit rain and evaporation and cannot support a claim of rewetting reconstruction. A rain-only scenario, if evaluated, must remain separately labelled and cannot replace a measured atmospheric energy balance.

Sources and governing scope: original Darmstadt paper/workbook and V4 sections 16.7–16.8 and 20.11–20.14; primary literature links and calibration protocol are preserved in DARMSTADT_MECHANISM_PROTOCOL.md. Source SHA256, all failures and all historical result directories remain preserved.
'''
p=r/'soilsens/docs/DARMSTADT_REINTEGRATION_DECISION.md';p.write_text(text,encoding='utf8')
out=r/'soilsens/results/darmstadt/resumed_20261217';shutil.copy2(p,out/p.name)
print('Recorded separate thermal/hydraulic assessments and untuned reintegration policy.')
