"""Freeze the educational pilot before running it. Never overwrite evidence."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot.cases import CASES
from patchpilot.core import attempt
from patchpilot.execution import test_script, IMAGE
from patchpilot.server import save

parser = argparse.ArgumentParser()
parser.add_argument('--output', default='reports/pilot-2026-12-10')
parser.add_argument('--model', default='qwen2.5-coder:3b')
parser.add_argument('--backend', choices=['docker','kubernetes'], default='docker')
args = parser.parse_args()
root = Path(args.output)
root.mkdir(parents=True, exist_ok=False)
digest = lambda text: hashlib.sha256(text.encode()).hexdigest()
manifest = {
    'dataset': 'patchpilot-educational-v1',
    'claim': 'Development pilot, not held-out evaluation or SWE-bench. Tasks were visible during development.',
    'frozen_at': time.time(), 'model': args.model, 'backend':args.backend,
    'generation': {'temperature':0,'seed':42,'num_ctx':4096,'num_predict':2048},
    'attempts_per_issue':1, 'retry_policy':'none; retain errors in denominator',
    'cases':[{'id':key,'source_sha256':digest(case['source']), 'reproduction_sha256':digest(test_script(case,'reproduction')), 'regressions_sha256':digest(test_script(case,'regression'))} for key,case in CASES.items()],
    'runner_image':IMAGE,
    'runner_image_id':subprocess.check_output(['docker','--context','colima-patchpilot','image','inspect',IMAGE,'--format','{{.Id}}'],text=True).strip(),
}
(root/'manifest.json').write_text(json.dumps(manifest,indent=2))
runs=[]
for case in manifest['cases']:
    result=attempt(case['id'],'ollama',args.backend,args.model)
    runs.append(result);save(result)
    (root/(case['id']+'.json')).write_text(json.dumps(result,indent=2))
    print(case['id'],result['status'],result['seconds'],flush=True)
evaluable=[r for r in runs if 'regression' in r]
report={
    'claim':manifest['claim'], 'manifest_sha256':digest((root/'manifest.json').read_text()),
    'attempts':len(runs), 'resolved':sum(r['status']=='ready_for_review' for r in runs),
    'resolution_rate':sum(r['status']=='ready_for_review' for r in runs)/len(runs),
    'evaluable_candidates':len(evaluable), 'regressions':sum(r['regression'] for r in evaluable),
    'regression_rate':sum(r['regression'] for r in evaluable)/len(evaluable) if evaluable else None,
    'unevaluable':len(runs)-len(evaluable), 'human_acceptance_rate':None,'human_reviews':0,'pending_reviews':sum(r['status']=='ready_for_review' for r in runs),
    'median_execution_seconds':statistics.median(r['seconds'] for r in runs),
    'timing_scope':'serial CLI attempt; includes baseline, generation, verification; excludes install/download/queue and human review',
    'api_cost_usd_per_attempt':0, 'compute_cost_usd_per_attempt':None,
    'runs':runs,
}
(root/'report.json').write_text(json.dumps(report,indent=2))
print(json.dumps({k:v for k,v in report.items() if k!='runs'},indent=2))
