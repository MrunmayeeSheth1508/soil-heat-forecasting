from pathlib import Path
import csv,hashlib,json,re,shutil,subprocess,platform,importlib.metadata,zipfile

BASE=Path.cwd();WORK=BASE/'work/stage2';OUT=BASE/'outputs'
ROOT=Path(r'C:\Users\jtani\.gemini\antigravity\scratch\soil-heat-forecasting')
manifest=json.loads((WORK/'source_hashes.json').read_text())
for f in manifest:
    f['sha256_after_audit']=hashlib.sha256((ROOT/f['path']).read_bytes()).hexdigest()
    f['unchanged']=f['sha256_after_audit']==f['sha256']
assert all(f['unchanged'] for f in manifest)
status=subprocess.check_output(['git','-C',str(ROOT),'status','--porcelain'],text=True)
head=subprocess.check_output(['git','-C',str(ROOT),'rev-parse','HEAD'],text=True).strip()
snapshot=dict(repository='https://github.com/Tanishi1/soil-heat-forecasting',local_head=head,
    github_main_verified='b6e31bc7dfba6a46e7b47704497cd4ce39f650f2',git_status_porcelain=status,
    audit_source_changes=False,source_files=manifest,python=platform.python_version(),
    packages={p:importlib.metadata.version(p) for p in ['numpy','scipy','pandas','pytest','scikit-learn']},
    v4_sha256=hashlib.sha256(Path(r'C:\Users\jtani\Downloads\SoilSens_Project_Synthesis_V4_Updated.pdf').read_bytes()).hexdigest(),
    scope='Read-only source audit and controlled diagnostics; no experimental recalibration or source correction.')
assert not status and head==snapshot['github_main_verified']
(OUT/'Stage_2_Source_Verification.json').write_text(json.dumps(snapshot,indent=2),encoding='utf8')
results=json.loads((WORK/'diagnostic_results.json').read_text())|json.loads((WORK/'extra_results.json').read_text())
assert len(results)==22 and not any('error' in x for x in results.values())
(OUT/'Stage_2_Diagnostic_Results.json').write_text(json.dumps(results,indent=2),encoding='utf8')
shutil.copyfile(WORK/'pytest_physics.txt',OUT/'Stage_2_Existing_Physics_Tests.txt')

meta=[
('F01','Confirmed defect','Hydrothermal energy','hydro.py:535-573; coupled.py:231-244','D02; D17','Closed redistribution removes net energy.','Derive conservative phase face enthalpy and pass closed coupled energy checks.'),
('F02','Confirmed defect','Vapour storage','hydro.py:327-335,477-484; coupled.py:235-243','D01','Total-water temperature storage is omitted across thermal updates.','Carry the conserved total-water state across heating and verify sealed warming.'),
('F03','Confirmed defect','Saturated storage','hydro.py:123-131,214-235,332-335; coupled.py:157-158','D19','Compressible storage reused as pore volume yields negative vapour mass.','Separate water-equivalent compressibility from physical saturation.'),
('F04','Confirmed equation inconsistency','Phase flux operator','hydro.py:218-223,429-448,535-544','D03','Vapour inherits liquid gravity and optional head scaling.','Derive separate phase fluxes and verify appropriate equilibrium states.'),
('F05','Unresolved physical choice','Heterogeneous face closure','hydro.py:341-347,429-448,535-547','D04','Total coefficient averaging and phase allocation have no joint derivation.','Resolve interface equilibrium and phase conversion against an independent reference.'),
('F06','Confirmed defect, optional path','Thermal-liquid boundary','hydro.py:350-375,458-467,550-554','D05','Uniform-temperature/head boundary has nonzero water flow.','Transform boundary and internal head consistently and test equilibrium.'),
('F07','Confirmed numerical limitation','Newton Jacobian','hydro.py:425-467','D06','Vapour coefficient derivatives are absent from the Jacobian.','Use complete derivatives or robust residual acceptance for approximate Newton.'),
('F08','Confirmed modelling/interpretation limitation','Balanced background','hydro.py:577-593; coupled.py:83-86; mf_iii_coupled.py:107-111','D07','Distributed balancing sources can freeze liquid-only moisture by construction.','Report gross forcing and distinguish maintained background from physical equilibrium.'),
('F09','Confirmed defect','Thermal convergence','cross_section_thermal_solver.py:175-266,610-709','D08','Standalone transient and steady paths can return unconverged values.','Enforce a shared convergence/failure contract for all entry points.'),
('F10','Confirmed defect','Cable-ground interface','cross_section_thermal_solver.py:429-440; coupled.py:149-169','D09','Footprint conductance correction retains initial surrounding conductivity.','Update derived interface properties consistently and verify drying mesh convergence.'),
('F11','Confirmed defect','Rollback and accounting','coupled.py:74-81,194-224,238-243; surface.py:40-46','D10','Rejected/replayed steps contaminate surface counters; failed-state contract incomplete.','Restore all state/counters and aggregate accepted fluxes and substeps.'),
('F12','Confirmed defect','Current search acceptance','coupled.py:338-383,397-409','D11','Numerical failure is used as the hot bracket while reporting ok.','Require a proven thermal upper bracket or report only an unresolved lower bound.'),
('F13','Confirmed defect','Refined feasibility acceptance','coupled.py:391-408','D12','Status remains ok after refined peak still exceeds the limit.','Make refined feasibility mandatory and return the verified margin/trajectory.'),
('F14','Confirmed defects','Installation geometry','installation.py:114-121; cross_section_thermal_solver.py:321-331,371-378','D13; D20','Declared clear spacing is too small and overlapping cable footprints are accepted.','Validate exact geometry, clear distances, containment and object overlap.'),
('F15','Unresolved physical source choice','Electrical heating','make_examples.py:54-66; radial_thermal_solver.py:250-254','D15','Model reference AC resistance is 8.82 percent below supplied catalogue value.','Reconcile loss definitions, temperature reference, bonding and layout before correction.'),
('F16','Confirmed modelling/implementation limitation','Duct air heat transfer','make_examples.py:38-45,79-80; installation.py:58-75','D21','Equivalent air conductivity is frozen across changed cable sizes and temperatures.','Recompute geometry-dependent equivalents and bound temperature/contact/convection assumptions.'),
('F17','Confirmed diagnostic defects and storage approximation','Radial storage and energy report','radial_thermal_solver.py:321-340,365-413','D14','Enthalpy and accumulated storage compare different time intervals.','Align cellwise energy states and quantify variable-capacity discretisation error.'),
('F18','Confirmed endpoint defect and verification gap','Time integration and peak constraints','radial_thermal_solver.py:327; coupled.py:273-286,298-302','D16','Runs can truncate or overshoot horizons and omit internal transient peaks.','Use exact endpoints/event steps and independently converged peaks with correct search units.'),
('F19','Confirmed diagnostic limitation','Multi-cable drying observation','coupled.py:251-271','D22','Reported near-cable mask describes the group centre rather than all cable surroundings.','Expose per-cable/union masks and separately sample experimental sensors.'),
('F20','Confirmed scope limitation','Open water and surface heat boundaries','hydro.py:550-560; surface.py; environment.py:123-147','Source trace','Incoming water temperature and surface latent energy are not represented consistently.','Declare reduced scope or supply consistent water enthalpy and integrated rain/evaporation boundaries.'),
('F21','Confirmed modelling limitation','Constitutive support and processing','radial_thermal_solver.py:105-164; hydro.py:90-172; coupled.py:46-71','Existing tests; source trace','Processed curves and extrapolations require exposure/fit provenance.','Preserve raw/processed support, apply fit criteria and report extrapolated cells/time.'),
('F22','Verification gap','Mesh/domain/duct accuracy','cross_section_thermal_solver.py:315-403,429-438; installation.py:134-151','D18; existing thermal tests','Generic limiting tests do not bound actual coupled installation error.','Separate mesh/time/domain studies with wall/gap topology and physical output budgets.'),
('F23','Confirmed scope limitation','Physical validity and instability classification','coupled.py:226-229,313-330','Source trace','Numerical temperature gate spans regimes with omitted phase physics; failure can be called runaway.','Define physical admissibility and separate numerical failure from demonstrated instability.'),
('F24','Confirmed reconstruction issues','Darmstadt model definition','mf_iii_coupled.py:40-44,57-99; reconstruct_darmstadt.py','Stage 1 evidence; source trace','Width, depth reference, initial state/history and sheath observable need reconciliation.','Perform Stage 3A source-based parameter and observable provenance before fitting.'),
('F25','Confirmed adapter defects','Declared physical forcing','coupled_service.py:58-65,105-141; coupled.py:292-295; run_matched.py:44-63,86-95','Stage 1 evidence; source trace','Warm-up and shape settings are lost; explicit zero proposed current is replaced.','Verify constructed forcing/configuration and preserve unresolved statuses downstream.'),
('F26','Verification gap','Local/global acceptance budgets','hydro.py:491-524,563-575,596-598; coupled.py:205-262','Source trace; D01; D02; D17','Global liquid-style diagnostics do not establish local total-water and coupled energy closure.','Require physical-unit local/global accepted-step budgets and residual-based stopping criteria.')]

doc=(OUT/'Stage_2_Physics_Numerics_Audit.md').read_text(encoding='utf8')
heads={m[0]:(m[1],m[2]) for m in re.findall(r'^### (F\d+) · (P\d) · (.*?) — ',doc,re.M)}
with (OUT/'Stage_2_Issue_Register.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f);w.writerow(['id','priority','classification','title','component','source_locations','evidence','consequence','required_acceptance'])
    for id_,cl,comp,loc,ev,impact,accept in meta:
        pr,title=heads[id_];w.writerow([id_,pr,cl,title,comp,loc,ev,impact,accept])
assert len(meta)==len(heads)==26
readme='''SoilSens Stage 2 diagnostic archive

These are audit scripts, not a solver patch. Original repository sources are imported read-only.
The ROOT constant in diagnostics.py identifies the reviewed local repository. Adjust it only if relocating the repository.
Requires the original test helper modules and the Python dependencies recorded in Stage_2_Source_Verification.json.

Extract this archive in an audit workspace. It contains work/stage2/diagnostics.py and extra_diagnostics.py.
From that workspace in PowerShell:
  $env:PYTHONDONTWRITEBYTECODE='1'
  $env:PYTHONIOENCODING='utf-8'
  python -B work/stage2/diagnostics.py
  python -B work/stage2/extra_diagnostics.py

Scripts write only work/stage2/diagnostic_results.json and work/stage2/extra_results.json.
They do not write solver source, data, calibrated parameters or project experiment outputs.
D11/D12 deliberately mock thermal response/failure to isolate current-search logic.
D10 deliberately fails one thermal step to test rollback. D04 is an unresolved averaging comparison.
Manufactured conservation/temperature states are not experimental reconstructions or fitted results.
The final deliverable JSON combines the two script result files. The existing pytest log is separate.
'''
with zipfile.ZipFile(OUT/'Stage_2_Diagnostics.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
    z.writestr('README.txt',readme)
    for name in ['diagnostics.py','extra_diagnostics.py','diagnostic_results.json','extra_results.json','source_hashes.json']:
        z.write(WORK/name,'work/stage2/'+name)
print(json.dumps(dict(findings=len(meta),diagnostic_groups=len(results),source_hashes_unchanged=len(manifest),git_clean=not status,word_count=len(doc.split()),output_files=[p.name for p in OUT.glob('Stage_2*')]),indent=2))
