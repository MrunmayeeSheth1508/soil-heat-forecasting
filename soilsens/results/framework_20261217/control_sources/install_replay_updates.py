from pathlib import Path
import shutil
R=Path(r'C:/Users/jtani/.codex/worktrees/soilsens-physics/soil-heat-forecasting');W=Path(__file__).parent
for name in ['replay_lock.py','incremental_rating_replays.py']:
 shutil.copy2(W/name,R/'soilsens/experiments/coupled'/name)
p=R/'soilsens/experiments/coupled/finalize_population.py';text=p.read_text()
original='def replay(request):\n from soilsens.src.assessment import coupled_service as S'
replacement='''def replay(request):
 from soilsens.experiments.coupled.replay_lock import replay_lock
 folder=P/'retrospective_rating_replays'/request['job_id']
 with replay_lock(folder):return _replay_unlocked(request)


def _replay_unlocked(request):
 from soilsens.src.assessment import coupled_service as S'''
assert text.count(original)==1
archive=R/'soilsens/results/framework_20261217/source_before_incremental_replays';archive.mkdir(exist_ok=True)
shutil.copy2(p,archive/p.name)
text=text.replace(original,replacement)
text=text.replace("tmp=receipt.with_suffix('.tmp');tmp.write_text(json.dumps(result,indent=2,default=str));os.replace(tmp,receipt)","tmp=receipt.with_suffix('.tmp')\n with tmp.open('w') as stream:stream.write(json.dumps(result,indent=2,default=str));stream.flush();os.fsync(stream.fileno())\n os.replace(tmp,receipt)")
p.write_text(text)
print('INSTALLED_LOCKED_INCREMENTAL_REPLAYS')
