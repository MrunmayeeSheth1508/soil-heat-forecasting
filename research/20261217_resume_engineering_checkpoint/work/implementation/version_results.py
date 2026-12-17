from pathlib import Path
import ast
ROOT=Path(r'C:\Users\jtani\.codex\worktrees\soilsens-physics\soil-heat-forecasting')
def edit(rel,fn):
 p=ROOT/rel;s=fn(p.read_text(encoding='utf-8-sig'));ast.parse(s);p.write_text(s,encoding='utf8')
def rep(s,a,b):
 assert a in s,a[:100]
 return s.replace(a,b)
def coupled(s):
 return rep(s,'T_CAP_REF = X2D.T_CAP_REF','FORMULATION_VERSION = "conservative_phase_enthalpy_v2"\nT_CAP_REF = X2D.T_CAP_REF')
edit('soilsens/src/physics/coupled.py',coupled)
def service(s):
 s=rep(s,'               prior_A=prior_A, pre_h=pre_h,','               physics_version=C.FORMULATION_VERSION, prior_A=prior_A, pre_h=pre_h,')
 s=rep(s,'        out["environment"] = dict(provenance=env.provenance, flags=env.flags)',
 '''        out["environment"] = dict(provenance=env.provenance, flags=env.flags)
        out["environment_sha256"]=hashlib.sha256(b"".join(np.asarray(v,dtype=np.float64).tobytes() for v in (env.t_h,env.T,env.theta,env.rain_mm_h))).hexdigest()
        out["physics_source_sha256"]={Path(p).name:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in
            (C.__file__,H.__file__,E.__file__,INS.__file__,SF.__file__,C.X2D.__file__,C.R.__file__)}''')
 s=rep(s,'out["load_shape"], tag]',
 'out["load_shape"], dt_h, C.FORMULATION_VERSION, out.get("physics_source_sha256"), out.get("environment_sha256"), tag]')
 return s
edit('soilsens/src/assessment/coupled_service.py',service)
def runner(s):
 idx=s.index('PHYSICS = {')
 s=s[:idx]+'from soilsens.src.physics.coupled import FORMULATION_VERSION\n\n'+s[idx:]
 s=rep(s,'    return row\n','    row["physics_version"]=FORMULATION_VERSION\n    return row\n')
 idx=s.index('def main():')
 s=s[:idx]+'''def check_resume_version(path):
    """Keep old results intact; require a new output path for another formulation."""
    if not path.exists():return
    for line in path.read_text(encoding="utf8").splitlines():
        if line.strip() and json.loads(line).get("physics_version")!=FORMULATION_VERSION:
            raise ValueError("Existing results use another or unrecorded physics formulation. Choose a new output path; old results are preserved.")


''' +s[idx:]
 s=rep(s,'    done = set()\n','    done = set()\n    check_resume_version(out)\n')
 return s
edit('soilsens/experiments/coupled/run_matched.py',runner)
print('Versioned corrected physics and input/source hashes; protected legacy result files from resume/reuse.')
