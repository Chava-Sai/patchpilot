"""Keep unsuccessful attempts in denominators and distinguish evaluator coverage."""
import hashlib
import json
import math
from pathlib import Path
import shutil
import statistics

ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'reports/swebench-2026-12-11'
manifest=json.loads((out/'manifest.json').read_text());generation=json.loads((out/'generation.json').read_text())
reports={}
for key,file in [('model','patchpilot-qwen3b-frozen-v1.patchpilot-frozen-model-v1.json'),('baseline','unchanged-baseline.patchpilot-frozen-baseline-v1.json'),('positive_control','gold.patchpilot-environment-positive-control-v1.json')]:
    path=ROOT/file
    if path.exists():
        reports[key]=json.loads(path.read_text());shutil.copyfile(path,out/file)
count=len(manifest['instances']);resolved=reports.get('model',{}).get('resolved_instances',0)
z=1.959963984540054;p=resolved/count;denominator=1+z*z/count
center=(p+z*z/(2*count))/denominator;radius=z*math.sqrt(p*(1-p)/count+z*z/(4*count*count))/denominator
summary={'scope':'Frozen, metadata-selected four-issue real-software engineering study; not representative of all SWE-bench',
 'manifest_sha256':hashlib.sha256((out/'manifest.json').read_bytes()).hexdigest(),
 'attempted':count,'resolved':resolved,'end_to_end_resolution_rate':resolved/count,'resolution_wilson_95_interval':[max(0,center-radius),min(1,center+radius)],
 'generated_valid_patches':sum(r['status']=='patch_generated' for r in generation),'generation_errors':sum(r['status']=='generation_error' for r in generation),
 'official_model_instances_completed':reports.get('model',{}).get('completed_instances',0),
 'regression_rate':None,'evaluable_model_candidates':0,'unevaluable_model_attempts':count,
 'human_acceptance_rate':None,'human_reviewed':0,'ai_technical_review_is_human':False,
 'median_attempt_seconds':statistics.median(r['seconds'] for r in generation),
 'timing_scope':'serial source retrieval + local generation + edit validation to terminal failure; excludes first-time environment builds and queue',
 'api_cost_usd_per_attempt':0,'compute_cost_usd_per_attempt':None,
 'resource_proxy':{'input_tokens':sum(r.get('tokens',{}).get('input',0) or 0 for r in generation),'output_tokens':sum(r.get('tokens',{}).get('output',0) or 0 for r in generation),'total_attempt_wall_seconds':sum(r['seconds'] for r in generation)},
 'official_reports':{k:{x:v.get(x) for x in ('total_instances','completed_instances','resolved_instances','empty_patch_instances','error_instances')} for k,v in reports.items()},
 'clean_accuracy_evaluation_valid':reports.get('positive_control',{}).get('resolved_instances')==count,
 'positive_control_scope':'Reference patches evaluate environment only; they are not PatchPilot model results and were never inference inputs'}
(out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
lines=['# PatchPilot frozen real-issue study — 11 December 2026',
 '\nFour Requests/Flask issues were selected by a declared metadata-only hash ordering before inference. The dataset revision, sources, environment, model digest, generation settings and task IDs are retained beside this report. The four issues form a small scoped study, not a private holdout or a representative SWE-bench score.',
 '\n## Results',
 '| Measure | Result | Interpretation |','| --- | --- | --- |',
 f'| End-to-end resolved issues | {resolved}/{count} | All attempts retained, including invalid model output |',
 f'| Valid model patches | {summary["generated_valid_patches"]}/{count} | Reviewable repair coverage is zero |',
 '| Model regression rate | Unmeasured | Zero valid/evaluable model candidates; do not call this 0% regressions |',
 '| Human acceptance | Unmeasured | Owner delegated decisions to the assistant; AI review is not human review |',
 f'| Median automated attempt | {summary["median_attempt_seconds"]:.3f}s | Source retrieval, generation and validation; no successful patch verification |',
 '| Model API cost per attempt | $0.00 | Local Ollama; hardware/energy cost unknown |',
 f'\nThe descriptive Wilson95% interval for {resolved}/{count} is [{summary["resolution_wilson_95_interval"][0]:.3f}, {summary["resolution_wilson_95_interval"][1]:.3f}]. Selection is small and restricted, so this interval does not establish population generalization.',
 '\n## Failure analysis',
 '- requests-2317: proposed a source path outside the selected context; rejected before execution.',
 '- requests-3362: replacement text did not match the original exactly once; rejected before execution.',
 '- requests-2148 and flask-4045: output reached the generation cap and could not be parsed as complete JSON; rejected before execution.',
 '\nNo candidate was executed or silently repaired by the evaluation script. The official harness received four empty predictions and reports zero completed model instances. This is an end-to-end generation failure result, not evidence that four candidate patches failed repository tests.',
 '\n## Evaluator controls']
for key,report in reports.items():lines.append(f'- {key}: {report["completed_instances"]}/{count} completed; {report["resolved_instances"]}/{count} resolved; {report["error_instances"]} evaluator errors; {report["empty_patch_instances"]} empty patches.')
if 'positive_control' in reports and reports['positive_control']['resolved_instances']<count:
 lines.append('\n**Evaluator validity limit:** only '+str(reports['positive_control']['resolved_instances'])+'/'+str(count)+' reference controls resolved. At least one failing Requests control shows certificate-verification errors. These outcomes do not establish a clean comparative accuracy benchmark. The model generation-failure/zero-coverage observation remains independent of these test-environment problems. No certificate validation was disabled to force a pass.')
lines += ['\nThe unchanged-behavior baseline adds only a comment and must leave the original bugs unresolved. Reference-patch positive controls are environment checks only. Neither is a model repair result.',
 '\n## Reproduce',
 'Create a research virtual environment, install swebench==3.0.15 and the recorded environment lock, then run freeze_swebench.py with a new output directory and swebench_experiment.py against it. The existing output directory refuses overwrite. Use the pinned dataset parquet and official harness with one worker, local ARM builds and a600 second per-instance test timeout. See manifest.json and environment-lock.txt for exact settings. Evaluation-only dataset records remain in the ignored research directory and are never agent inputs.',
 '\nThe first runner had a baseline-export bookkeeping defect: baseline predictions were only appended after successful model output. Baselines were reconstructed from the same pinned original sources after generation. Model prompts, responses, predictions and failure outcomes were unchanged and no model request was repeated. The corrected runner constructs the independent baseline before requesting inference.',
 '\n## Research interpretation',
 'The gap between 3/3 known educational contracts and 0/4 real issue attempts is the principal observation. Small local inference, coarse lexical localization and fragile structured editing do not establish a general repair agent. A stronger context selector or model should be developed on separate development issues, followed by a newly frozen evaluation. Do not tune on these four and claim the repeats as fresh evidence.',
 '\nSee docs/LITERATURE_REVIEW.md for source-checked prior work. Adaptive verification remains a research hypothesis, not an experimentally demonstrated novelty.']
(out/'REPORT.md').write_text('\n'.join(lines)+'\n');print(json.dumps(summary,indent=2))
