"""Freeze a disjoint metadata-selected study before reading issue bodies for inference."""
import argparse
from datetime import datetime
from zoneinfo import ZoneInfo
import hashlib
import json
from pathlib import Path
import time
import urllib.request
import pyarrow.parquet as pq

parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);parser.add_argument('--round',type=int,default=3);parser.add_argument('--model',default='qwen3.5:9b');parser.add_argument('--study-date')
parser.add_argument('--repositories',nargs='+',choices=['sympy/sympy','pytest-dev/pytest'],default=['sympy/sympy','pytest-dev/pytest'])
parser.add_argument('--per-repository',type=int,default=2);args=parser.parse_args()
if not 1<=args.per_repository<=8 or len(set(args.repositories))!=len(args.repositories):raise ValueError('Invalid declared cohort size or duplicate repositories')
root=Path(__file__).resolve().parents[1];dataset=root/'.patchpilot/research/swe-lite-test.parquet'
if hashlib.sha256(dataset.read_bytes()).hexdigest()!='7a21f37b8bc179c7db5beeb14e88ac538ba283455c776e6b2535bbfb6e3551b4':raise ValueError('Dataset digest mismatch')
used=set()
for path in (root/'reports').glob('*/manifest.json'):
    data=json.loads(path.read_text())
    if 'development' in data.get('scope','').lower():continue
    used.update(i['instance_id'] for i in data.get('instances',[]))
rows=pq.read_table(dataset).to_pylist();eligible=[]
for row in rows:
    version=tuple(int(s) for s in row['version'].split('.'))
    if row['instance_id'] in used:continue
    if row['repo']=='sympy/sympy' and version>=(1,8) or row['repo']=='pytest-dev/pytest' and version>=(6,0):eligible.append(row)
selected=[]
for repo in args.repositories:
    candidates=[r for r in eligible if r['repo']==repo]
    selected+=sorted(candidates,key=lambda r:hashlib.sha256((f'patchpilot-v{args.round}:frozen:'+r['instance_id']).encode()).hexdigest())[:args.per_repository]
if len(selected)!=len(args.repositories)*args.per_repository:raise ValueError('Insufficient disjoint eligible issues; declare a different repository profile explicitly, never silently replace cases')
with urllib.request.urlopen('http://127.0.0.1:11434/api/tags') as response:models=json.load(response)['models']
model=next(m for m in models if m['name']==args.model)
manifest={'scope':f'Fresh issue-disjoint {len(selected)}-issue repository repair evaluation; public-training exposure unknown',
 'study_date':args.study_date or datetime.now(ZoneInfo('Asia/Kolkata')).date().isoformat(),
 'dataset':'princeton-nlp/SWE-bench_Lite','dataset_revision':'6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2','parquet_sha256':hashlib.sha256(dataset.read_bytes()).hexdigest(),
 'selection':f'{args.per_repository} lowest SHA256(patchpilot-v{args.round}:frozen:instance_id) per declared repository {args.repositories}; Sympy>=1.8, pytest>=6.0; all prior evaluation IDs excluded',
 'excluded_prior_ids':sorted(used),'eligible_pool':len(eligible),'frozen_at':time.time(),'model':args.model,'model_digest':model['digest'],
 'prediction_label':f'patchpilot-repository-v{args.round}','max_model_calls':6,
 'options':{'temperature':0.6,'top_p':0.95,'top_k':20,'min_p':0.0,'seed':42,'num_ctx':24576,'num_predict':6144,'presence_penalty':0,'repeat_penalty':1},
 'runner_sha256':hashlib.sha256((root/'scripts/repository_experiment.py').read_bytes()).hexdigest(),
 'agent_sha256':hashlib.sha256((root/'patchpilot/repository_agent.py').read_bytes()).hexdigest(),
 'generation_policy':'Dependency-noise filtering with original-input hashes; bounded whole-line source excerpts, syntactic caller/callee hints and alternative implementations; source-only refinement/review; raw SEARCH/REPLACE; reject truncated/incomplete responses and exhausted review budget; journal every request; at most6 model calls, one static correction and one review revision. No evaluator feedback or gold/test input.',
 'source_inventory_budget':{'max_files':5000,'max_total_bytes':67108864,'max_file_bytes':300000,'max_final_source_characters':30000},
 'harness':'swebench==3.0.15','evaluation_workers':1,'evaluation_timeout_seconds':600,
 'environment_policy':'Reference-patch controls required. Retain failed controls in the frozen denominator and mark environment-invalid; never replace them silently.',
 'instances':[{k:r[k] for k in ('instance_id','repo','base_commit','version')} for r in selected]}
inputs=json.dumps([{k:r[k] for k in ('instance_id','repo','base_commit','problem_statement')} for r in selected],indent=2)+'\n'
manifest['agent_input_sha256']=hashlib.sha256(inputs.encode()).hexdigest()
args.output.mkdir(parents=True,exist_ok=False)
(args.output/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
(args.output/'agent-inputs.json').write_text(inputs)
evaluation=root/'.patchpilot/research/evaluations'/args.output.name;evaluation.mkdir(parents=True,exist_ok=False)
(evaluation/'dataset.json').write_text(json.dumps(selected))
print(json.dumps({'ids':[r['instance_id'] for r in selected],'evaluation_path':str(evaluation/'dataset.json'),'manifest_sha256':hashlib.sha256((args.output/'manifest.json').read_bytes()).hexdigest()}))
