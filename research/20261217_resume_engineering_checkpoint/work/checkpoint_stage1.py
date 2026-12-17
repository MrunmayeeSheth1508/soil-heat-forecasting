from pathlib import Path
import shutil,json,hashlib
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');b=r/'soilsens/results/darmstadt/correction_20261217'
note='''# Electrical correction checkpoint, 17 December 2026

The implemented alternatives preserve conservative phase enthalpy, owned materials, physical rejection, and all-exit rollback. No electrical source multiplier, imposed future cable temperature, imposed future moisture, or fitted contact is used.

| Full 840 h electrical simulation | Sheath MAE 24–648 h, C | Observed drying recovered, 0–648 h |
|---|---:|---:|
| Historical default, verified 4 mm |20.7369|9.4625%|
| Historical Cass/Saito, clay scenario .01 |19.0373|15.5871%|
| Cass + conductive reference + original thermal-liquid option |13.7578|17.0693%|
| Cass + conductive reference + published sand liquid gain 7 |8.9708|75.0914%|
| Same physics, shared issue-observed initial field |6.5793|76.6842%|

The original initialization and the issue-observed initialization are distinct information sets. The latter uses only t=0 sheath/moisture, an assumed 96 h prehistory and initial-moisture offset .0031561; source-state SHA is recorded. All future steps are driven by measured electrical current and ambient weather (a hindcast, not a future weather forecast). Closed-water-boundary runs cannot reproduce rainfall rewetting. Rainfall and independent transfer experiments continue.

The new liquid law follows Saito 2006 Eq10/11: q_l=-K[grad(h)+h GwT/gamma25 (d gamma/dT) grad(T)-grad(y)]. The published sand gain is 7 (HYDRUS technical manual section2.3; Sakai2009); it was selected from literature before execution, without a search against cable errors. Face-centred head and the exact quadratic gamma difference enter the residual, analytic Jacobian, accepted mass flux and phase enthalpy. Ordinary head mobility is not multiplied by the gain. Positive face coefficients are required; large unresolved cross-gradients are refused. Legacy thermal-liquid option remains separately available.

Conductive-reference decomposition is k_cond(theta)=k_measured(theta)-L(Tref) D_vT(theta,Tref), with Tref=20 C as an explicit measurement-temperature scenario. The related primary tank experiment describes the KD2 modified-evaporation measurement as apparent conductivity and explicitly subtracts this contribution. The field uses the same measurement method but the workbook does not identify its exact reference temperature; 20 C is not claimed to be measured. Nonpositive decompositions are rejected. Applicability and 15/25 C sensitivity require evaluation. No universal default change is claimed yet.

Sources: [Saito2006](https://www.pc-progress.com/documents/jirka/saito_vzj_2006.pdf); [HYDRUS technical manual, gain7 for sand](https://www.pc-progress.com/Downloads/Pgm_hydrus1D/HYDRUS1D-4.16.pdf); [Sakai2009](https://www.pc-progress.com/Documents/Jirka/Sakai_et_al._VZJ_2009.pdf); [primary tank measurement/transport convention](https://doi.org/10.1002/vzj2.20173); [primary field experiment](https://doi.org/10.3390/en14217189).

Verification: 111 current soilsens tests plus 52 legacy solver tests passed, followed by 35 focused transport/service/audit tests including the new integration test. Largest accepted gain7 step energy defect <1.1e-5 J/m and relative mass defect <2.1e-15. Whole-record convergence and transfer are not inferred from unit conservation. All unsuccessful and inferior alternatives remain in separate result directories.

Reproduce from repository root:
```
python -m pytest soilsens/tests proposal/code/07_local_ground_model/test_radial_thermal_solver.py proposal/code/07_local_ground_model/test_model_step_interface.py proposal/code/07_local_ground_model/test_local_moisture_transport.py proposal/code/07_local_ground_model/test_cross_section_solver.py -q
python soilsens/experiments/darmstadt/electrical_correction_screen.py --root . --out NEW_DIRECTORY --cases cass_cond_gain7 --end 840
python soilsens/experiments/darmstadt/score_electrical_corrections.py --root .
```
Historical numerical results are untouched. Exact executed sources are preserved under source_snapshots, including two hash-matched intermediate runner versions. Active rainfall, ablation, viscosity/Stefan and 2 mm runs are not complete comparisons at this checkpoint. No experimental validation claim is made.
'''
(b/'CHECKPOINT.md').write_text(note)
for name in ['PROGRESS.md','V4_TRACEABILITY.md']:
 p=r/'soilsens'/name
 with p.open('a') as f:f.write('\n\n## Electrical physical correction implementation checkpoint\n\nImplemented optional apparent-to-conductive decomposition, production Cass/Saito closure, temperature-dependent liquid mobility, Stefan diffusion, and a conservative published sand thermal-liquid gain law. Complete 840 h, 4 mm electrical MF III sand runs improve matched 24–648 h sheath MAE from Cass 19.0373 to 8.9708 C and drying recovery from 15.5871% to 75.0914%. Shared issue-observed initialization separately gives 6.5793 C / 76.6842%. Gain7 is literature-specified; reference20 C is an explicit unmeasured field measurement-temperature scenario. No future cable T/moisture, source multiplier, or fitted contact. Numerical verification: 111 current +52 legacy tests passed, then 35 focused integration/physics tests passed. Independent transfer, rainfall, reference-temperature and convergence work remains active; not experimental validation. See results/darmstadt/correction_20261217/CHECKPOINT.md and matched_evaluation. Old evidence is preserved unchanged.\n')
for src,name in [('correction_full_tests.log','numerical_tests_current.txt'),('correction_legacy_tests.log','numerical_tests_legacy.txt'),('correction_service_tests.log','numerical_tests_integration.txt')]:shutil.copyfile(Path(__file__).parent/src,b/name)
dest=b/'source_snapshots/assessment_integration_v1'
for rel in ['soilsens/src/assessment/coupled_service.py','soilsens/src/physics/hydro.py','soilsens/experiments/darmstadt/electrical_correction_screen.py','soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py','soilsens/experiments/darmstadt/diagnostic_campaign.py','soilsens/experiments/darmstadt/score_electrical_corrections.py']:
 src=r/rel;out=dest/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,out)
print('checkpoint evidence, numerical receipts, source archives and progress saved')
