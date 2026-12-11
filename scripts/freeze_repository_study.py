"""Freeze a disjoint metadata-selected study before reading issue bodies for inference."""
import argparse
import hashlib
import json
from pathlib import Path
import time
import urllib.request
import pyarrow.parquet as pq

parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);parser.add_argument('--round',type=int,default=3);parser.add_argument('--model',default='qwen3.5:9b');args=parser.parse_args()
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
for repo in ('sympy/sympy','pytest-dev/pytest'):
    candidates=[r for r in eligible if r['repo']==repo]
    selected+=sorted(candidates,key=lambda r:hashlib.sha256((f'patchpilot-v{args.round}:frozen:'+r['instance_id']).encode()).hexdigest())[:2]
if len(selected)!=4:raise ValueError('Insufficient disjoint eligible issues')
with urllib.request.urlopen('http://127.0.0.1:11434/api/tags') as response:models=json.load(response)['models']
model=next(m for m in models if m['name']==args.model)
manifest={'scope':'Fresh project-held-out four-issue repository repair evaluation; public-training exposure unknown',
 'dataset':'princeton-nlp/SWE-bench_Lite','dataset_revision':'6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2','parquet_sha256':hashlib.sha256(dataset.read_bytes()).hexdigest(),
 'selection':f'Two lowest SHA256(patchpilot-v{args.round}:frozen:instance_id) per eligible repository; Sympy>=1.8, pytest>=6.0; all prior evaluation IDs excluded',
 'excluded_prior_ids':sorted(used),'eligible_pool':len(eligible),'frozen_at':time.time(),'model':args.model,'model_digest':model['digest'],
 'prediction_label':f'patchpilot-repository-v{args.round}','max_model_calls':6,
 'options':{'temperature':0.6,'top_p':0.95,'top_k':20,'min_p':0.0,'seed':42,'num_ctx':24576,'num_predict':6144,'presence_penalty':0,'repeat_penalty':1},
 'runner_sha256':hashlib.sha256((root/'scripts/repository_experiment.py').read_bytes()).hexdigest(),
 'agent_sha256':hashlib.sha256((root/'patchpilot/repository_agent.py').read_bytes()).hexdigest(),
 'generation_policy':'BM25/symbol localization, source-only localization refinement and bounded local-callee/attribute context; raw SEARCH/REPLACE; one static correction and one source-only semantic review/revision, at most6model calls. No evaluator feedback or gold/test input.',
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
