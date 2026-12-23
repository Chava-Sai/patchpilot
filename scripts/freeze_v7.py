import json,hashlib,time,urllib.request,argparse
from pathlib import Path
import sys
import pyarrow.parquet as pq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.repair_v7 import OPTIONS
from patchpilot.offline import IMAGE
from patchpilot.research_evidence import digest

parser=argparse.ArgumentParser();parser.add_argument('--model',required=True,choices=['qwen3.5:9b','qwen2.5-coder:7b']);args=parser.parse_args()
study=Path('reports/frozen-v7-2026-12-23')
selection=json.loads(Path('.patchpilot/v7-selection.json').read_text())
data=Path('.patchpilot/research/swe-lite-test.parquet')
if digest(data)!='7a21f37b8bc179c7db5beeb14e88ac538ba283455c776e6b2535bbfb6e3551b4':raise ValueError('Dataset drift')
metadata=pq.read_table(data,columns=['instance_id','repo','version','base_commit']).to_pylist()
used=set(selection['excluded'])
eligible=[r for r in metadata if r['repo']=='sympy/sympy' and r['version'] in ('1.6','1.7') and r['instance_id'] not in used]
expected=sorted(eligible,key=lambda r:hashlib.sha256(('patchpilot-v7:'+r['instance_id']).encode()).hexdigest())[:8]
if expected!=selection['instances'] or len(used)!=33:raise ValueError('Selection drift')
columns=['instance_id','repo','base_commit','problem_statement']
rows={r['instance_id']:r for r in pq.read_table(data,columns=columns).to_pylist()}
inputs=[rows[i['instance_id']] for i in selection['instances']]
model=args.model
with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=10) as response:
    weights=next(m for m in json.load(response)['models'] if m['name']==model)
if weights.get('remote_host') or weights.get('remote_model'):raise ValueError('Local weights required')
manifest=dict(scope='Eight metadata-selected unused SymPy 1.6/1.7 issues, public exposure unknown',
 frozen_at=time.time(),dataset='princeton-nlp/SWE-bench_Lite',parquet_sha256=digest(data),
 selection='First eight SHA256(patchpilot-v7:instance_id) from unused SymPy versions 1.6 or 1.7',
 excluded_prior_ids=selection['excluded'],eligible_pool=selection['eligible'],instances=selection['instances'],
 model=model,model_digest=weights['digest'],options=OPTIONS,image_id=IMAGE,harness='swebench==3.0.15',
 policy_hashes={p:digest(p) for p in ['patchpilot/repair_v7.py','patchpilot/repository_agent.py',
 'patchpilot/offline.py','scripts/module_guard.py','scripts/probe_runner.py','scripts/run_v7.py','scripts/grade_v7.py','docs/V7_PROTOCOL.md']})
payload=json.dumps(inputs,indent=2)+'\n';manifest['agent_input_sha256']=hashlib.sha256(payload.encode()).hexdigest()
study.mkdir()
(study/'agent-inputs.json').write_text(payload)
(study/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
print('Frozen',len(inputs),'issues',digest(study/'manifest.json'))
