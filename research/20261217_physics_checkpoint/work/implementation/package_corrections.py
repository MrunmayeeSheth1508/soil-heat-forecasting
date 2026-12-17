from pathlib import Path
import hashlib,json,csv,subprocess,platform,shutil,difflib,zipfile,re,importlib.metadata
from collect_evidence import collect,provenance,ROOT,ORIGINAL,W,OUT

STATUS={
'F01':('corrected','Conservative phase face enthalpy and vapour storage; local/global energy acceptance.'),
'F02':('corrected','Accepted temperature history plus local conserved mass/enthalpy phase equilibrium.'),
'F03':('corrected','Physical air fraction nonnegative; water-equivalent compression separated from pore volume.'),
'F04':('corrected','Liquid gravity/head-temperature operator separated from declared pressure-driven vapour closure.'),
'F05':('bounded','Explicit separately harmonic phase graph closure; sharply heterogeneous-front accuracy remains resolution/model dependent.'),
'F06':('corrected','Boundary temperature metadata and consistent liquid head conversion; uniform-state regression.'),
'F07':('corrected','Complete implicit conductivity derivatives; liquid/vapour and boundary finite-difference checks.'),
'F08':('bounded','Balancing remains an explicit maintained-source option; gross exchange reported; unbalanced experiments distinguish its effect.'),
'F09':('corrected','All thermal entry points refuse unresolved nonlinear solves and unacceptable local energy residuals.'),
'F10':('corrected','Footprint resistance updated with current conductivity; nonpositive resistance refused, requiring admissible mesh.'),
'F11':('corrected','Physical state and surface accounting restored; accepted exchanges/substeps aggregated; search ends on accepted trajectory.'),
'F12':('corrected','Numerical failure cannot establish thermal upper bracket; unresolved result has lower bound only.'),
'F13':('corrected','Both timestep brackets and final candidate must satisfy acceptance; refined violation cannot be plain ok.'),
'F14':('corrected','Exact clear spacing, cable overlap/domain/duct-containment and footprint-overlap guards.'),
'F15':('open','Manufacturer AC-loss/bonding definition remains unresolved; no unexplained heat multiplier substituted.'),
'F16':('bounded','Size-dependent air equivalent regenerated; concentric contact/radiation/convection assumptions remain.'),
'F17':('corrected','Radial cellwise material enthalpy and matched issue-to-end reporting intervals.'),
'F18':('bounded','Exact endpoints, events, accepted internal peaks and search units corrected; finite timestep/probe checks are not a universal maximum proof.'),
'F19':('corrected','Generic near-cable mask uses all cable axes; experimental probe geometry/support retained as declared uncertainty.'),
'F20':('bounded','Water sensible/vapour enthalpy boundary fluxes, interval rain and accounting implemented; no full atmospheric/ponding model.'),
'F21':('bounded','Numerical fit failures, underflow and hydraulic support exposure addressed; processed curves/continuation/hysteresis limitations remain.'),
'F22':('bounded','Actual MF_III thermal and sand coupled sensitivity tested; prescribed dry case requires finer admissible grid; universal duct/front accuracy not established.'),
'F23':('bounded','Active-ground 0-95 C applicability gate and numerical-failure semantics; no freeze/boiling/physical-runaway model added.'),
'F24':('open','Source-based scenarios and evaluator implemented; sensor/as-built/initial-state uncertainty and experimental mismatch remain.'),
'F25':('corrected','Warm-up, zero-current, explicit waveform and strict completion/version contracts; undefined named waveforms refused.'),
'F26':('corrected','Accepted local/global physical-unit mass/energy budgets, support exposure and transactional diagnostics.'),
}

def disposition():
    old=list(csv.DictReader((OUT/'Stage_2_Issue_Register.csv').open(encoding='utf-8-sig')))
    with (OUT/'Physics_Audit_Issue_Disposition.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['id','priority','title','disposition','resolution_or_remaining_limit'])
        writer.writeheader()
        for row in old:
            status,detail=STATUS[row['id']]
            writer.writerow(dict(id=row['id'],priority=row['priority'],title=row['title'],disposition=status,resolution_or_remaining_limit=detail))

def baseline_check():
    records=json.loads((W.parent/'stage2/source_hashes.json').read_text(encoding="utf8"))
    for r in records:
        r['sha256_after_implementation']=hashlib.sha256((ORIGINAL/r['path']).read_bytes()).hexdigest()
        assert r['sha256_after_implementation']==r['sha256']
    clean=subprocess.check_output(['git','-C',str(ORIGINAL),'status','--porcelain'],text=True)
    assert not clean
    input_hashes=[]
    for part in ['01_Soil_and_Climate','02_Electricity_and_Cables','03_Installation_and_Materials']:
        for p in sorted((ROOT/'SoilSens_Ampacity_Dataset'/part).glob('*.csv')):
            input_hashes.append(dict(path=str(p.relative_to(ROOT)).replace('\\','/'),sha256=hashlib.sha256(p.read_bytes()).hexdigest()))
    return dict(original_commit=subprocess.check_output(['git','-C',str(ORIGINAL),'rev-parse','HEAD'],text=True).strip(),
                original_git_clean=True,original_source_files_unchanged=records,input_sha256=input_hashes,
                correction_worktree=str(ROOT),branch='codex/physics-audit-corrections',pushed=False,
                python=platform.python_version(),packages={n:importlib.metadata.version(n) for n in ['numpy','scipy','pandas','scikit-learn','pytest','matplotlib']})

def snapshots():
    # Recover exact executed intermediate snapshots, verifying every relevant byte.
    v1=W/'study_source';v2=W/'study_source_v2';v3=W/'study_source_v3'
    for dest in [v2,v3]:
        for p in v1.rglob('*.py'):
            q=dest/p.relative_to(v1);q.parent.mkdir(exist_ok=True,parents=True);q.write_bytes(p.read_bytes())
        for rel in ['soilsens/src/physics/hydro.py','soilsens/src/physics/surface.py']:
            (dest/rel).write_bytes((ROOT/rel).read_bytes())
    rel='soilsens/src/physics/coupled.py';current=(ROOT/rel).read_text(encoding='utf8')
    current=current.replace('FORMULATION_VERSION = "conservative_phase_enthalpy_v2"\n','')
    expression='max(float(shape_fn(t)) for t in np.unique(np.r_[np.linspace(0,horizon_h,289),[t for t in getattr(shape_fn,"events_h",()) if 0<=t<=horizon_h]]))'
    current=current.replace(expression,'max(float(shape_fn(t)) for t in np.linspace(0,horizon_h,289))',1)
    current=current.replace(expression,'max(float(shape_fn(t)) for t in np.linspace(0, horizon_h, 289))',1)
    (v2/rel).write_text(current,encoding='utf8')
    (v3/rel).write_text(current.replace('T_CAP_REF = X2D.T_CAP_REF','FORMULATION_VERSION = "conservative_phase_enthalpy_v2"\nT_CAP_REF = X2D.T_CAP_REF'),encoding='utf8')
    expected={v2:'4c8e534475f2e9bac8c46aaddcf2fba3f5418a3c94caedd60672b20d358a39d3',
              v3:'d8fc876f761e3da6072eda2ca792e3a7279e58cc8ee0286968f9012e60d28e8a'}
    for folder,digest in expected.items():
        actual=hashlib.sha256((folder/rel).read_bytes()).hexdigest()
        assert actual==digest,(folder,actual,digest)
    return [v1,v2,v3]

def repo_record():
    location=ROOT/'soilsens/results/darmstadt/post_audit_20261217';location.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(OUT/'Stage_3_Experiment_Summary.csv',location/'experiment_summary.csv')
    shutil.copyfile(OUT/'Stage_3_Parameter_Provenance.csv',location/'parameter_provenance.csv')
    (location/'README.md').write_text('''# Post-audit controlled reconstructions

Source baseline: b6e31bc7dfba6a46e7b47704497cd4ce39f650f2. Existing results are preserved.
These are untuned diagnostic scenarios, not experimentally validated ratings.
See ../../../docs/PHYSICS_CORRECTIONS.md and experiments/darmstadt/audit_reconstruction.py.
The full local evidence archive includes trajectories, configurations, executed source hashes and exact intermediate snapshots.
Raw Darmstadt source: Verschaffel-Drefke et al. (2021), DOI 10.3390/en14217189; dataset DOI 10.48328/tudatalib-665 (CC BY-NC 4.0).
Full-window temperature score: hours 24-648, 3716 serial observations. Drying here uses first/final points, not historical day means.
For prescribed-moisture cases, moisture is input and external water/enthalpy intervention is declared; do not interpret its moisture MAE as forecast skill.
Source geometry/depth/initial-state/sensor assumptions remain. The main coupled issue-state scenario still has sheath MAE about 20.74 C sand, 11.21 C silt and 29.69 C loam.
Two 6 mm prescribed sand cases fail the positive-resistance guard; 4/2 mm counterparts complete without clipping. Failed partial-window scores are not full-window successes.
''',encoding='utf8')
    text='''
## Post-audit correction campaign — 17 December 2026

Baseline b6e31bc7dfba6a46e7b47704497cd4ce39f650f2 is preserved in the original checkout. Local branch codex/physics-audit-corrections implements conservative phase enthalpy/storage, complete implicit derivatives, local/global residual acceptance, truthful two-timestep current brackets, nonlinear guards, rollback/accounting, exact endpoints/events, clear-spacing/overlap guards, dynamic footprint terms and source/version provenance. Standalone thermal LU reuse now solves the actual-duration equation with residual refinement; round-off-coincident events are coalesced. See [the derivation](docs/PHYSICS_CORRECTIONS.md).

129 tests pass (104 existing plus 25 new regression items); this is numerical verification, not experimental validation. First supplementary outputs exposing the timestep-cache bug are invalidated and excluded. Existing historical results and withdrawn claims are not rewritten.

[New controlled MF_III summaries](results/darmstadt/post_audit_20261217/experiment_summary.csv) and [parameter provenance](results/darmstadt/post_audit_20261217/parameter_provenance.csv) accompany the new [evaluator](experiments/darmstadt/audit_reconstruction.py). Nominal geometry uses 6 m width and a Figure-2-derived approximately 0.823 m MV centroid, exterior sheath sampling and first-valid same-run moisture. Exact coordinates/support and prehistory remain assumptions. Issue-time moisture is explicitly distinguished from an observation back-extended through warm-up.

The issue-state-consistent coupled scenario still has sheath MAE 20.74 C sand, 11.21 C silt, 29.69 C loam. Sand drying remains deficient. Prescribed measured sand moisture gives about 9.34-9.36 C thermal MAE at 4/2 mm without clipping, but uses future observations and is a diagnostic. Silt/loam remain poorly reconstructed. No contact, heat or vapour multiplier is fitted. Southwire AC-loss definition, actual contact/local drying, initial fields and sensor/source uncertainties remain open. No push or validated engineering rating is authorised by these results; the existing manual-push instruction remains in force.

Reproduce a new output directory, e.g. python soilsens/experiments/darmstadt/audit_reconstruction.py --out <new_directory> --cases reconciled --modes liquid_vapour --warmup-water fixed --dt 0.5 --hfine 0.006. Never overwrite or resume a historical result file as the corrected formulation.
'''
    p=ROOT/'soilsens/PROGRESS.md';s=p.read_text(encoding="utf8");marker='\n## Post-audit correction campaign — 17 December 2026\n'
    if marker not in s:s+=text;p.write_text(s,encoding='utf8')
    p=ROOT/'soilsens/V4_TRACEABILITY.md';s=p.read_text(encoding="utf8");marker='\n## Post-audit numerical contracts — 17 December 2026\n'
    if marker not in s:
        s+=marker+'\nThe physical corrections and new regression/evaluation records are described in [PHYSICS_CORRECTIONS.md](docs/PHYSICS_CORRECTIONS.md) and [the new MF_III result register](results/darmstadt/post_audit_20261217/experiment_summary.csv). V4 16.6-16.8 now have explicit material/mixture enthalpy, liquid-plus-vapour mass history, phase-face fluxes, nonlinear/local-budget acceptance, transactional state and resolved thermal brackets. Their level is I/NV for the stated reduced equations. V4 experimental reconstruction remains **not EV**: nominal source-based cases still substantially underpredict temperatures/drying. Source/initial/sensor limitations and optional surface/constitutive assumptions remain. The unavailable exact V4 continuation is not claimed as reproduced.\n'
        p.write_text(s,encoding='utf8')

def changes():
    modified=subprocess.check_output(['git','-C',str(ROOT),'diff','--name-only'],text=True).splitlines()
    new=subprocess.check_output(['git','-C',str(ROOT),'ls-files','--others','--exclude-standard'],text=True).splitlines()
    paths=sorted(set(modified+new))
    diff=subprocess.check_output(['git','-C',str(ROOT),'diff','--binary','--no-ext-diff'],text=True,encoding='utf8')
    for rel in new:
        data=(ROOT/rel).read_text(encoding='utf8').splitlines(keepends=True)
        diff+='diff --git a/'+rel+' b/'+rel+'\nnew file mode 100644\n'
        diff+=''.join(difflib.unified_diff([],data,fromfile='/dev/null',tofile='b/'+rel))
    (OUT/'SoilSens_Physics_Corrections.patch').write_text(diff,encoding='utf8',newline='\n')
    with zipfile.ZipFile(OUT/'SoilSens_Physics_Changed_Files.zip','w',zipfile.ZIP_DEFLATED) as z:
        for rel in paths:z.write(ROOT/rel,rel)
    return [dict(path=rel,sha256=hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()) for rel in paths]

def archive(groups,source_folders):
    readme='''SoilSens physical corrections and reconstruction evidence

Original code baseline b6e31bc7dfba6a46e7b47704497cd4ce39f650f2 is preserved. No parameter fit was performed.
Study labels/settings are in the result JSON/configs; failed partial scores are not full-window successes.
Overlay an executed source snapshot on an isolated checkout of the baseline to reproduce its particular result hashes.
source_snapshots/study_source is the initial conservative implementation, study_source_v2 adds local acceptance/support exposure,
and study_source_v3 adds formulation version metadata. Final delivered sources include additional standalone event/cache guards.
All valid MF_III runs use binary-hour durations, so the later standalone nonbinary-duration cache fix does not change their equations.
The first supplementary outputs are explicitly invalidated; never use their experimental numbers.
Run the final corrected supplementary script only against the final changed-source overlay.
The archived executed wrapper template used its OUT value redirected to supplementary_final_verified; the supplied runner now requires --root and a new --out directory to prevent accidental reuse.

Commands from an audit workspace with work/implementation scripts:
python -B work/implementation/comparison_diagnostics.py --root <baseline_or_corrected_repo> --out <new_json>
python -B work/implementation/audit_reconstruction.py --root <repo> --out <new_dir> --cases reconciled --modes liquid_vapour --end 648 --dt 0.5 --hfine 0.006 --warmup-water fixed
python -B work/implementation/audit_reconstruction.py --root <repo> --out <new_dir> --beds sand --cases reconciled --modes prescribed --prescribed-policy refuse --end 648 --dt 0.25 --hfine 0.004
python -B work/implementation/supplementary_reconstructions.py --root <final_corrected_repo> --out <new_nonexistent_dir>
Omitting warmup-water fixed uses the explicitly labelled evolved-water prehistory scenario.
RMS loading integrates the recorded current squared; original/frozen comparisons retain legacy midpoint processing.
The summary excludes invalid/negative moisture targets; its first/final-point drying metric differs from historical day-mean metrics.
Some first-pass result JSONs predate the extra metadata fields. The combined table marks frozen conservation diagnostics unavailable.
No branch was pushed. No source evidence is invented to replace missing survey/contact/prehistory data.

Data attribution: Verschaffel-Drefke et al. 2021, DOI 10.3390/en14217189, original dataset DOI 10.48328/tudatalib-665 (CC BY-NC 4.0).
The archive holds derived diagnostic results and project source, not copies of third-party full-text papers or paywalled standards.
'''
    with zipfile.ZipFile(OUT/'Physics_Corrections_Evidence.zip','w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('README.txt',readme)
        for name in ['audit_reconstruction.py','comparison_diagnostics.py','sensitivity_study.py','coupled_sensitivity.py','supplementary_reconstructions.py']:
            z.write(W/name,'work/implementation/'+name)
        for name in ['diagnostics_before.json','diagnostics_after.json','final_suite.txt','acceptance_tests.txt','supplementary_final_verified.log']:
            if (W/name).exists():z.write(W/name,'verification/'+name)
        for group in groups+['supplementary_final_verified']:
            for p in (W/group).glob('*'):
                if p.is_file():z.write(p,'experiments/'+str(p.relative_to(W)).replace('\\','/'))
        for group in ['supplementary_reconstructions','supplementary_verified','supplementary_final']:
            for p in (W/group).glob('*'):
                if p.is_file():z.write(p,'invalidated_or_incomplete/'+str(p.relative_to(W)).replace('\\','/'))
        for name in ['Hydraulic_Constitutive_Support.csv','Supplementary_Reconstruction_Scores.csv','Stage_3_Reconstruction_Findings.md','Physics_Corrections_Implementation_Report.md']:
            z.write(OUT/name,'reports/'+name)
        z.write(W/'profile_supplementary/loaded_48h_check.json','verification/loaded_48h_check.json')
        for folder in source_folders:
            for p in folder.rglob('*'):
                if p.is_file():z.write(p,'source_snapshots/'+folder.name+'/'+str(p.relative_to(folder)).replace('\\','/'))

if __name__=='__main__':
    frame,groups=collect();provenance();disposition();check=baseline_check();source_folders=snapshots();repo_record()
    check['changed_files']=changes();check['MFIII_run_settings']=len(frame);check['MFIII_statuses']=frame.status.value_counts().to_dict()
    check['dispositions']={s:sum(x[0]==s for x in STATUS.values()) for s in ['corrected','bounded','open']}
    (OUT/'Physics_Corrections_Verification.json').write_text(json.dumps(check,indent=2),encoding='utf8')
    shutil.copyfile(W/'acceptance_tests.txt',OUT/'Physics_Corrections_Tests.txt')
    archive(groups,source_folders)
    print(json.dumps({'changed_files':len(check['changed_files']),'original_clean':True,'MFIII_runs':len(frame),'dispositions':check['dispositions']},indent=2))
