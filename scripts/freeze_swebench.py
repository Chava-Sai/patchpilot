"""Freeze metadata-selected real issues before inference; never overwrite a prior run."""
import argparse,hashlib,json,time,urllib.request
from pathlib import Path
import pyarrow.parquet as pq
parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
root=args.output;root.mkdir(parents=True,exist_ok=False)
cache=Path('.patchpilot/research/swe-lite-test.parquet');cache.parent.mkdir(parents=True,exist_ok=True)
if not cache.exists():
 with urllib.request.urlopen('https://huggingface.co/datasets/princeton-nlp/SWE-bench_Lite/resolve/6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2/data/test-00000-of-00001.parquet',timeout=60) as response:cache.write_bytes(response.read())
if hashlib.sha256(cache.read_bytes()).hexdigest()!='7a21f37b8bc179c7db5beeb14e88ac538ba283455c776e6b2535bbfb6e3551b4':raise ValueError('Pinned dataset hash mismatch')
rows=pq.read_table('.patchpilot/research/swe-lite-test.parquet').to_pylist()
# Selection depends solely on IDs/repository metadata, never patches/test outcomes.
eligible=[r for r in rows if r['repo'] in ('pallets/flask','psf/requests')]
selected=sorted(eligible,key=lambda r:hashlib.sha256(('patchpilot-eval-v1:'+r['instance_id']).encode()).hexdigest())[:4]
digest=lambda b:hashlib.sha256(b).hexdigest()
manifest={'dataset':'princeton-nlp/SWE-bench_Lite','dataset_revision':'6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2','parquet_sha256':digest(Path('.patchpilot/research/swe-lite-test.parquet').read_bytes()),'harness':'swebench==3.0.15','frozen_at':time.time(),'selection':'first four sha256(patchpilot-eval-v1:instance_id) sorted from requests/flask repositories, chosen for bounded local dependency footprint','eligible_pool':len(eligible),'total_dataset':len(rows),'excluded_by_scope':len(rows)-len(eligible),'attempts_per_issue':1,'model':'qwen2.5-coder:3b','options':{'temperature':0,'seed':42,'num_ctx':8192,'num_predict':4096},'policies':['unchanged-source baseline','single-shot lexical-localization repair'],'max_files':3,'max_source_characters':18000,'test_timeout_seconds':600,'max_parallel_evaluations':1,'gold_or_test_feedback_to_agent':False,'issue_exposure':'Public issues may occur in model training; no private holdout claim','compute_cost':'unknown; API $0; report elapsed time and tokens as resource proxies','instances':[{'instance_id':r['instance_id'],'repo':r['repo'],'base_commit':r['base_commit'],'problem_sha256':digest(r['problem_statement'].encode()),'evaluation_test_patch_sha256':digest(r['test_patch'].encode())} for r in selected]}
(root/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
# Evaluation-only records remain outside the generation process input.
Path('.patchpilot/research/frozen-evaluation.json').write_text(json.dumps(selected))
(root/'agent-inputs.json').write_text(json.dumps([{k:r[k] for k in ('instance_id','repo','base_commit','problem_statement')} for r in selected],indent=2)+'\n')
print(json.dumps(manifest,indent=2))
