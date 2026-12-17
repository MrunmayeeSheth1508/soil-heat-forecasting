from pathlib import Path
import shutil,json
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');O=R/'soilsens/results/framework_20261217'
findings=[
dict(id='F01',finding='Purged operational inference uses historical scaler path',evidence='All nine numerical scaler fields are identical at e89728f; latent provenance defect, not a demonstrated numerical forecast error',action='Bind selected family to scaler path; batch/operational parity regression'),
dict(id='F02',finding='Validation loss is weighted mean of batch ratios, not total masked numerator/count',evidence='train.py train_gru validation loop; masks and batch validity vary',action='New replicated v2 trainer uses exact count aggregation; historical models/results untouched'),
dict(id='F03',finding='Service clips native initialization and far-head moisture into proxy bounds',evidence='coupled_service._clip_init and environment.far_head_function; SD Pierre recorded theta20=.399 exceeds sand phi=.391',action='Strict default material admissibility; explicit incompatible status before hydraulic simulation. Retain legacy labelled policy only for historical diagnostics'),
dict(id='F04',finding='Nested hydraulic and coupling subdivisions can require thousands of Newton systems',evidence='HydroGrid.step max_depth=7 inside CoupledModel.step max_split=64',action='Shared finite Newton-system evaluation budget across all retries; atomic rollback; computational refusal is never thermal infeasibility'),
dict(id='F05',finding='Moisture persistence baseline fills missing issue moisture with mean across scoring population',evidence='baselines.persistence uses np.nanmean(b[SM0_persist]); evaluation population values can enter fallback',action='Return NaN when causal persistence unavailable; common finite masks must exclude absent predictions'),
dict(id='F06',finding='Historical moisture predictions use unconstrained linear head; negative output possible',evidence='V4 15.3 requires documented nonnegative output treatment; training/inference lacked one',action='Preserve raw predictions and report nonnegative delivered alternatives; development-only convex persistence blending evaluated separately'),
dict(id='F07',finding='Station identity and site properties absent from current GRU inputs',evidence='data.feature_names; V4 site coordinate/static descriptor scope not implemented',action='Document explicit weather-extended reduced feature scope. Do not claim complete static-feature specification'),
dict(id='F08',finding='Legacy end-cell merge can exceed new optional vertical cap',evidence='New regression: requested20mm, merged terminal cell24.7126mm',action='Strict cap splits only oversized vertical terminal intervals in opt-in mesh; old grids unchanged; first control aborted/preserved')]
(O/'AUDIT_FINDINGS_PRE_CORRECTION.json').write_text(json.dumps(findings,indent=2))
for file in ['soilsens/src/physics/hydro.py','soilsens/src/physics/coupled.py','soilsens/src/physics/environment.py','soilsens/src/assessment/coupled_service.py','soilsens/src/forecasting/baselines.py']:
 p=R/file;dest=O/'before_material_budget'/file;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,dest)

p=R/'soilsens/src/physics/environment.py';s=p.read_text()
s=s.replace('def far_head_function(env: Environment, material: "H.HydraulicMaterial", counter: dict):','''class MaterialEnvironmentIncompatible(ValueError):
    """Observed/forecast water state is outside the declared proxy support."""


def validate_material_environment(env,material):
    lower=float(material.th_tab[0]);upper=float(material.theta_s)
    invalid=(~np.isfinite(env.theta)) | (env.theta<lower) | (env.theta>upper)
    if invalid.any():
        depth,time_index=np.argwhere(invalid)[0]
        raise MaterialEnvironmentIncompatible(
            f"{int(invalid.sum())} environmental water values incompatible with {material.name}: "
            f"theta={env.theta[depth,time_index]:.8g}, supported [{lower:.8g},{upper:.8g}], "
            f"depth={DEPTHS_CM[depth]}cm, relative time={env.t_h[time_index]:g}h. "
            "No observation was clipped; station-specific material/calibration evidence is required.")


def far_head_function(env: Environment, material: "H.HydraulicMaterial", counter: dict, policy="strict"):
''')
s=s.replace('    lo, hi = material.theta_r + 3e-4, material.theta_s - 3e-4\n\n    def f(y, t):','''    if policy not in ("strict","legacy_clip_labelled"):raise ValueError("Unknown moisture admissibility policy")
    if policy=="strict":validate_material_environment(env,material)
    lo,hi=(float(material.th_tab[0]),material.theta_s) if policy=="strict" else (material.theta_r+3e-4,material.theta_s-3e-4)

    def f(y, t):''')
p.write_text(s)

p=R/'soilsens/src/assessment/coupled_service.py';s=p.read_text()
s=s.replace('liquid_face="harmonic", angular_sectors=None):','liquid_face="harmonic", angular_sectors=None, moisture_policy="strict"):')
s=s.replace('    native = mats[native_proxy]\n    flags = {}','''    native = mats[native_proxy]
    flags = {"moisture_admissibility_policy":moisture_policy}
    if moisture_policy not in ("strict","legacy_clip_labelled"):raise ValueError("Unknown moisture admissibility policy")
    if moisture_policy=="strict":E.validate_material_environment(env,native)''')
s=s.replace('far = E.far_head_function(env, native, flags)', 'far = E.far_head_function(env, native, flags, policy=moisture_policy)')
s=s.replace('        lo, hi = native.theta_r + 3e-4, native.theta_s - 3e-4','        lo,hi=(float(native.th_tab[0]),native.theta_s) if moisture_policy=="strict" else (native.theta_r+3e-4,native.theta_s-3e-4)')
s=s.replace('"liquid_face", "angular_sectors")}', '"liquid_face", "angular_sectors", "moisture_policy")}')
s=s.replace('    except C.DryRangeUnsupported as e:', '''    except E.MaterialEnvironmentIncompatible as e:
        out.update(status="material_environment_incompatible",error=str(e));traj=warm=None
    except H.HydroWorkLimit as e:
        out.update(status="work_budget_exceeded",error=str(e));traj=warm=None
    except C.DryRangeUnsupported as e:''')
p.write_text(s)

p=R/'soilsens/src/physics/hydro.py';s=p.read_text()
s=s.replace('class HydroConvergenceError(HydroError):','''class HydroWorkLimit(HydroError):
    """Finite computational budget exhausted; no physical infeasibility claim."""


class HydroConvergenceError(HydroError):''')
s=s.replace('    def _newton_system(self,u,T,m_n,vap_rhs,t_h,dt,jac=True):','''    def _newton_system(self,u,T,m_n,vap_rhs,t_h,dt,jac=True):
        remaining=getattr(self,"_work_remaining",None)
        if remaining is not None:
            if remaining<=0:raise HydroWorkLimit("Hydraulic Newton-system evaluation budget exhausted across nested retries")
            self._work_remaining=remaining-1''')
p.write_text(s)

p=R/'soilsens/src/physics/coupled.py';s=p.read_text()
s=s.replace('TRANSACTION_CONTRACT_VERSION = "all_exits_restore_v2"','TRANSACTION_CONTRACT_VERSION = "all_exits_restore_v2"\nNUMERICAL_EXECUTION_VERSION = "bounded_nested_newton_v1"')
s=s.replace('def step(self, I, dt_h=1.0, _max_split=64):','def step(self, I, dt_h=1.0, _max_split=64, max_hydraulic_evaluations=4096):')
s=s.replace('        snap = self.snapshot()\n        n = 1','''        if max_hydraulic_evaluations is not None and (not isinstance(max_hydraulic_evaluations,int) or max_hydraulic_evaluations<1):
            raise ValueError("Hydraulic evaluation budget must be a positive integer or None")
        snap = self.snapshot()
        self.hy._work_remaining=max_hydraulic_evaluations
        n = 1''')
s=s.replace('                return self.last_diagnostics\n            except', '                self.hy._work_remaining=None\n                return self.last_diagnostics\n            except')
s=s.replace('                if isinstance(e, DryRangeUnsupported):\n                    raise', '                if isinstance(e, (DryRangeUnsupported,H.HydroWorkLimit)):\n                    self.hy._work_remaining=None\n                    raise')
s=s.replace('                if n > _max_split:\n                    raise CoupledInstability','                if n > _max_split:\n                    self.hy._work_remaining=None\n                    raise CoupledInstability')
s=s.replace('                self.restore(snap)\n                raise\n\n    def _check_physical', '                self.restore(snap)\n                self.hy._work_remaining=None\n                raise\n\n    def _check_physical')
s=s.replace('    except DryRangeUnsupported as e:\n        return {**out, "status": "dry_range_unsupported_during_prior_load", "error": str(e)}','''    except H.HydroWorkLimit as e:
        return {**out,"status":"prior_load_work_budget_exceeded","error":str(e)}
    except DryRangeUnsupported as e:
        return {**out, "status": "dry_range_unsupported_during_prior_load", "error": str(e)}''')
s=s.replace('dt_h=dt, error=repr(e)))','dt_h=dt, error=repr(e),failure_class="work_budget_exceeded" if isinstance(e,H.HydroWorkLimit) else "numerical_or_physical_refusal"))')
p.write_text(s)

p=R/'soilsens/src/forecasting/baselines.py';s=p.read_text()
s=s.replace('    M = np.where(np.isfinite(M), M, np.nanmean(b["SM0_persist"]))   # fallback only affects scoring where no recent reading exists','    # Missing causal persistence stays missing: scoring-population means are not available at issue time.')
p.write_text(s)
print('Corrected strict proxy admissibility, bounded nested work and persistence availability')
