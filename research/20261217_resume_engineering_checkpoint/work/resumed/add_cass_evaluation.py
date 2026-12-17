from pathlib import Path
import shutil
r=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');p=r/'soilsens/experiments/darmstadt/audit_reconstruction.py';s=p.read_text(encoding='utf8')
snap=r/'soilsens/results/darmstadt/resumed_20261217/source_snapshots/rain_executed';snap.mkdir(parents=True,exist_ok=True);shutil.copy2(p,snap/p.name)
s=s.replace("    a.add_argument('--surface-rain-only',", "    a.add_argument('--sand-cass-clay',type=float,help='Unfitted sand-only Cass/Saito clay-fraction scenario with explicit dry endpoint; not a calibrated default')\n    a.add_argument('--surface-rain-only',")
s=s.replace("a.root/'soilsens/experiments/darmstadt/checkpoint_io.py',Path(__file__).resolve()]}","a.root/'soilsens/experiments/darmstadt/checkpoint_io.py',a.root/'soilsens/experiments/darmstadt/radial_hydraulic_diagnostic.py',Path(__file__).resolve()]}")
s=s.replace("        model=C.CoupledModel(cfg,", "        cass_clay=getattr(a,'sand_cass_clay',None)\n        if cass_clay is not None:\n            if bed!='sand':raise ValueError('The declared Cass scenario is for sand only')\n            from soilsens.experiments.darmstadt.radial_hydraulic_diagnostic import CassHydraulicMaterial\n            mats={'sand':CassHydraulicMaterial('sand',mats['sand'].dataset_id,mats['sand'].phi,clay_fraction=cass_clay,dry_endpoint_head_m=-1e5)}\n            cfg['materials']['sand']['conductivity']['dry_extension']='constant_to_zero'\n            cfg['materials']['sand']['conductivity']['dry_extension_source']='Unmeasured dry-matrix continuation for the separately declared literature-shaped vapour scenario; not fitted'\n        model=C.CoupledModel(cfg,")
s=s.replace("             surface_rain_only=rain_only,", "             sand_cass_clay_scenario=cass_clay,\n             surface_rain_only=rain_only,")
s=s.replace("[cfg,case,mode,a.dt,a.hfine,a.balanced,info['loading_processing'],source_hashes]", "[cfg,case,mode,a.dt,a.hfine,a.balanced,info['loading_processing'],{k:v for k,v in vars(a).items() if k not in ('root','out')},source_hashes]")
p.write_text(s,encoding='utf8');compile(s,str(p),'exec')
note='''# Follow-through after the common-temperature Cass result

The predeclared unfitted clay=0.01 Cass/Saito common-temperature scenario completed with drying 0.1105357 and conditional moisture MAE 0.0136325. This is strong conditional evidence that this hydraulic family can produce severe drying under the supplied spatial temperature field. That field is unmeasured and thermostatted, so it is not field validation.

Before adopting any closure, evaluate the same already-declared central clay scenario with (1) measured sheath but evolving coupled soil temperature, 648 h, 4 mm/0.5 h; and (2) same-run electrical heating with predicted cable/soil temperature, full 840 h, 6 mm/0.5 h. No clay-fraction search, MAE minimisation or geometry/contact adjustment is introduced. The chosen 0.01 scenario was recorded in the source/requests before its common-temperature outcome. These evaluations test transfer out of the full-temperature reservoir, not a newly calibrated physical model. Default conservative physics remains unchanged.
'''
(r/'soilsens/results/darmstadt/resumed_20261217/CASS_FOLLOWTHROUGH_PROTOCOL.md').write_text(note,encoding='utf8')
print('Recorded unfitted Cass follow-through and execution-identity flags.')
