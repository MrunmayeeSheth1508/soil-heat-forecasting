from pathlib import Path
import json,hashlib
r=Path.cwd();b=r/'soilsens/results/darmstadt/continuation_20261217';batch=b/'resume_tool_reset';batch.mkdir(exist_ok=False)
job=json.loads((b/'two_circuits_assessment/jobs.json').read_text())[0];job['id']='two_circuits_continue';job['args']+=['--resume']
old=json.loads((b/'three_level_mesh/jobs.json').read_text())[0];args=old['args'];folder=Path(args[args.index('--out')+1]);state=folder/'cass_cond_gain7_integral_accepted_state.npz'
args[args.index('--out')+1]=str(b/'continued_sand_angular16_h1')
args+=['--resume-state',str(state),'--resume-sha',hashlib.sha256(state.read_bytes()).hexdigest(),'--resume-records',str(folder/'cass_cond_gain7_integral_progress.csv'),'--resume-issue',str(folder/'cass_cond_gain7_integral_issue_state.npz')]
physical=dict(id='sand_angular16_h1_continue',args=args)
(batch/'jobs.json').write_text(json.dumps([job,physical],indent=2))
(batch/'INTERRUPTION.json').write_text(json.dumps(dict(reason='Tool environment refresh terminated numerical worker processes; continuing journals and accepted physical state, not restarting finished cases.',engineering='Existing journal',physical_checkpoint=str(state)),indent=2))
