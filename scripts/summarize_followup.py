"""Summarize the separately frozen follow-up without pooling policies or tasks."""
import json
from pathlib import Path
import shutil
import statistics
root=Path('reports/flask-frozen-v2-2026-12-11');runs=json.loads((root/'generation.json').read_text());reports={}
for key,name in [('model','patchpilot-qwen7b-frozen-v2.patchpilot-flask-model-v2.json'),('baseline','unchanged-baseline.patchpilot-flask-baseline-v2.json'),('positive_control','gold.patchpilot-flask-positive-control-v2.json')]:
 path=Path(name)
 if path.exists():reports[key]=json.loads(path.read_text());shutil.copyfile(path,root/name)
summary={'attempted':2,'valid_model_patches':sum(r['status']=='patch_generated' for r in runs),
 'abstained':sum(r['status']=='abstained' for r in runs),'generation_errors':sum(r['status']=='generation_error' for r in runs),
 'resolved':reports.get('model',{}).get('resolved_instances',0),'evaluable_candidates':0,'regression_rate':None,
 'human_acceptance_rate':None,'median_attempt_seconds':statistics.median(r['seconds'] for r in runs),'api_cost_usd_per_attempt':0,'compute_cost_usd_per_attempt':None,
 'official_reports':{k:{x:v.get(x) for x in ('completed_instances','resolved_instances','empty_patch_instances','error_instances')} for k,v in reports.items()},
 'causal_comparison_valid':False,'limits':'New tasks, model and editing policy differ from v1. Do not pool scores or attribute causal improvement to model size.'}
(root/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
text='''# Separately frozen Flask follow-up — 11 December 2026

This experiment used the two remaining Flask issues in the same pinned SWE-bench Lite revision, with all v1 IDs excluded. The task IDs, 7B model, constrained JSON edit schema and named-source localization policy were declared before inference. The v1 failure categories informed development; these two issue bodies and evaluation outcomes did not guide policy tuning. No failed output was retried.

## Results

Two attempts produced zero usable patches. One model response abstained with an empty edit list. The other response supplied replacement text that did not uniquely match the original. Both outputs were valid JSON, but valid syntax did not establish useful repair coverage. No generated candidate reached repository test evaluation. Regression rate and human acceptance remain unmeasured.

Median source-retrieval/generation/validation time was 15.911 seconds. Local model API spend was $0.00 per attempt; attributable hardware/energy cost is unknown. Timing excludes initial model download and evaluator environment installation.

## Official evaluator controls
'''
for name,r in reports.items():text+=f'\n- {name}: {r["completed_instances"]}/2 completed; {r["resolved_instances"]}/2 resolved; {r["error_instances"]} evaluator errors; {r["empty_patch_instances"]} empty patches.'
text+='''

## Interpretation

Constrained output prevented malformed JSON in these two observations but did not restore repair coverage. This is a different small task set and a different policy/model, so it is not a paired causal comparison with v1. Neither zero evaluable candidates nor abstaining establishes zero regressions. Public issues can occur in model training. A broader repair capability remains unproven.

The installed GitHub App remains the separate controlled single-module adapter. These research experiments do not widen its production execution permissions. All human decisions remain pending; the assistant's technical review is recorded separately and never merges code.
'''
(root/'REPORT.md').write_text(text);print(json.dumps(summary,indent=2))
