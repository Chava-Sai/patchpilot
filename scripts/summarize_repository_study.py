"""Archive official evaluator evidence without reference source or test inputs."""
import argparse
from datetime import datetime,date
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import statistics


def summarize(study, round_number):
    manifest = json.loads((study / 'manifest.json').read_text())
    generation = json.loads((study / 'generation.json').read_text())
    by_id = {r['instance_id']: r for r in generation}
    timing_path = study / 'evaluator-timings.json'
    timings = json.loads(timing_path.read_text()) if timing_path.exists() else {}
    count = len(manifest['instances'])
    if len(by_id) != count:
        raise ValueError('Incomplete generation evidence')
    runs = {
        'model': (manifest['prediction_label'], f'patchpilot-repository-v{round_number}-model'),
        'baseline': (f'unchanged-baseline-v{round_number}', f'patchpilot-repository-v{round_number}-baseline'),
        'reference': ('gold', f'patchpilot-repository-v{round_number}-positive-control'),
    }
    aggregates = {}
    details = {}
    for kind, (label, run_id) in runs.items():
        filename = f'{label}.{run_id}.json'
        source = Path(filename)
        if not source.exists():source = study / filename
        if not source.exists():
            raise ValueError(f'Wait for completed evaluator report: {filename}')
        aggregates[kind] = json.loads(source.read_text())
        if source.resolve() != (study / filename).resolve():shutil.copyfile(source, study / filename)
        details[kind] = {}
        destination = study / 'official-reports' / kind
        destination.mkdir(parents=True, exist_ok=True)
        for item in manifest['instances']:
            instance_id = item['instance_id']
            directory = Path('logs/run_evaluation') / run_id / label / instance_id
            report = directory / 'report.json'
            if not report.exists():report = destination / f'{instance_id}.json'
            if not report.exists():
                details[kind][instance_id] = None
                continue
            result = json.loads(report.read_text())[instance_id]
            details[kind][instance_id] = result
            if report.resolve() != (destination / f'{instance_id}.json').resolve():shutil.copyfile(report, destination / f'{instance_id}.json')
            if kind == 'model' and not (directory / 'run_instance.log').exists():
                by_id[instance_id].update(timings.get(instance_id, {}))
            if kind == 'model' and (directory / 'run_instance.log').exists():
                # Only timing metadata is exported; logs contain evaluation-only test code.
                log = (directory / 'run_instance.log').read_text()
                times = re.findall(r'^([\d-]+ [\d:,]+) - INFO -', log, re.M)
                runtime = re.search(r'Test runtime: ([\d.]+) seconds', log)
                by_id[instance_id]['official_test_seconds'] = float(runtime[1]) if runtime else None
                by_id[instance_id]['instance_image_reused'] = 'already exists, skipping build' in log
                if times:
                    start, end = [datetime.strptime(t, '%Y-%m-%d %H:%M:%S,%f') for t in (times[0], times[-1])]
                    by_id[instance_id]['evaluator_wall_seconds'] = (end - start).total_seconds()
                timings[instance_id] = {k: by_id[instance_id].get(k) for k in ('official_test_seconds','instance_image_reused','evaluator_wall_seconds')}
                timings[instance_id]['source_log_sha256'] = hashlib.sha256((directory / 'run_instance.log').read_bytes()).hexdigest()
    timing_path.write_text(json.dumps(timings, indent=2)+'\n')
    cases = []
    for item in manifest['instances']:
        instance_id = item['instance_id']
        model, baseline, reference = [details[k][instance_id] for k in ('model', 'baseline', 'reference')]
        status = model.get('tests_status', {}) if model else {}
        ftp = status.get('FAIL_TO_PASS', {})
        ptp = status.get('PASS_TO_PASS', {})
        regression_coverage = len(ptp.get('success', [])) + len(ptp.get('failure', []))
        baseline_ptp = baseline.get('tests_status', {}).get('PASS_TO_PASS', {}) if baseline else {}
        baseline_passed = set(baseline_ptp.get('success', []))
        comparable = baseline_passed & (set(ptp.get('success', [])) | set(ptp.get('failure', [])))
        introduced = baseline_passed & set(ptp.get('failure', []))
        record = by_id[instance_id]
        cases.append({
            'instance_id': instance_id, 'generation_status': record['status'],
            'resolved': bool(model and model['resolved']),
            'environment_valid': bool(reference and reference['resolved']),
            'unchanged_control_resolved': bool(baseline and baseline['resolved']),
            'official_model_completed': model is not None,
            'fail_to_pass_passed': len(ftp.get('success', [])),
            'fail_to_pass_failed': len(ftp.get('failure', [])),
            'pass_to_pass_total': regression_coverage,
            'pass_to_pass_failed': len(ptp.get('failure', [])),
            'baseline_pass_to_pass_failed': len(baseline_ptp.get('failure', [])),
            'regression_comparable_tests': len(comparable),
            'introduced_regression_tests': sorted(introduced),
            'generation_seconds': record['seconds'],
            'official_test_seconds': record.get('official_test_seconds'),
            'instance_image_reused': record.get('instance_image_reused'),
            'generation_plus_evaluator_seconds': record['seconds'] + record['evaluator_wall_seconds'] if record.get('evaluator_wall_seconds') is not None else None,
        })
    resolved = sum(c['resolved'] for c in cases)
    covered = [c for c in cases if c['regression_comparable_tests']]
    regressed = sum(bool(c['introduced_regression_tests']) for c in covered)
    p = resolved / count; z = 1.959963984540054; d = 1 + z * z / count
    center = (p + z * z / (2 * count)) / d
    radius = z * math.sqrt(p * (1 - p) / count + z * z / (4 * count * count)) / d
    summary = {
        'attempted': count, 'resolved': resolved, 'resolution_rate': p,
        'wilson_95_interval': [max(0, center-radius), min(1, center+radius)],
        'generated_valid_patches': sum(r['status'] == 'patch_generated' for r in generation),
        'official_model_instances_completed': sum(c['official_model_completed'] for c in cases),
        'environment_valid_instances': sum(c['environment_valid'] for c in cases),
        'reference_control_failed_ids': [c['instance_id'] for c in cases if not c['environment_valid']],
        'clean_accuracy_evaluation_valid': all(c['environment_valid'] for c in cases),
        'control_validated_resolved': sum(c['resolved'] and c['environment_valid'] for c in cases),
        'control_scope': 'A passing reference control supports evaluator health; a failure may reflect environment or reference-patch behavior and does not identify the cause by itself.',
        'unchanged_control_resolved': sum(c['unchanged_control_resolved'] for c in cases),
        'candidate_regression_rate': regressed / len(covered) if covered else None,
        'candidates_with_pass_to_pass_coverage': len(covered), 'candidates_with_regression': regressed,
        'regression_scope': 'Official PASS_TO_PASS tests that passed in unchanged-code controls and have parsed model results. Empty lists provide no evidence; pre-existing baseline failures are excluded. Not full-repository suites.',
        'human_reviewed': 0, 'human_acceptance_rate': None,
        'median_generation_seconds': statistics.median(r['seconds'] for r in generation),
        'median_generation_plus_evaluator_seconds': statistics.median(c['generation_plus_evaluator_seconds'] for c in cases) if all(c['generation_plus_evaluator_seconds'] is not None for c in cases) else None,
        'model_evaluations_reusing_instance_images': sum(c['instance_image_reused'] is True for c in cases),
        'timing_scope': 'Generation includes retrieval, model calls and static edit validation. Combined timing adds the official per-instance evaluator wall time, including instance build/cleanup; excludes shared environment builds, download and queue time. Not hosted service latency. Cache conditions differ between cohorts; combined timings are not a paired latency comparison.',
        'api_cost_usd_per_attempt': 0, 'attributable_hardware_energy_cost_usd': None,
        'input_tokens': sum(r.get('observed_input_tokens',r.get('input_tokens')) or 0 for r in generation),
        'output_tokens': sum(r.get('observed_output_tokens',r.get('output_tokens')) or 0 for r in generation),
        'token_usage_complete': all(r.get('token_usage_complete', r.get('status')!='generation_error') for r in generation),
        'token_usage_scope': 'Totals include observed tokens only. Failed requests with unavailable usage remain unknown, not zero.',
        'manifest_sha256': hashlib.sha256((study / 'manifest.json').read_bytes()).hexdigest(),
        'cases': cases,
    }
    (study / 'summary.json').write_text(json.dumps(summary, indent=2)+'\n')
    rows = ['| Issue | Valid patch | Official resolved | Issue tests passed | Existing tests preserved | Reference control |', '| --- | --- | --- | --- | --- | --- |']
    for c in cases:
        ftp_total = c['fail_to_pass_passed'] + c['fail_to_pass_failed']
        ptp = f"{c['regression_comparable_tests'] - len(c['introduced_regression_tests'])}/{c['regression_comparable_tests']}" if c['regression_comparable_tests'] else 'No comparable tests'
        rows.append(f"| {c['instance_id']} | {'Yes' if c['generation_status']=='patch_generated' else c['generation_status']} | {'Yes' if c['resolved'] else 'No'} | {c['fail_to_pass_passed']}/{ftp_total} | {ptp} | {'Pass' if c['environment_valid'] else 'Fail'} |")
    study_date=date.fromisoformat(manifest.get('study_date','2026-12-11')).strftime('%d %B %Y').lstrip('0')
    control_warning = '' if summary['clean_accuracy_evaluation_valid'] else (
        f"\n**Reference-control limitation:** only {summary['environment_valid_instances']}/{count} controls resolve. "
        "This is not a clean comparative accuracy evaluation. "
        f"Control-validated model resolutions: {summary['control_validated_resolved']}. "
        "All frozen attempts remain in the original denominator. Failed controls: "
        + ', '.join(summary['reference_control_failed_ids']) + '.\n')
    report = f'''# Repository repair study v{round_number} — {study_date}

{resolved}/{count} fresh issue attempts resolved under the official SWE-bench harness. All attempts remain in the denominator. This is a small, metadata-selected study, not a representative leaderboard score or a private training holdout.
{control_warning}

## Results

'''+ '\n'.join(rows) + f'''

- Valid source patches: {summary['generated_valid_patches']}/{count}; completed official model evaluations: {summary['official_model_instances_completed']}/{count}.
- Reference environment controls: {summary['environment_valid_instances']}/{count} resolved. Unchanged-code controls: {summary['unchanged_control_resolved']}/{count} resolved. Reference fixes are controls only and never count as model repairs.
- Detected regressions: {regressed}/{len(covered)} candidates with PASS_TO_PASS tests that also pass in unchanged-code controls. Cases without comparable existing tests are unmeasured; pre-existing baseline failures are excluded. Coverage is limited to official tests, not all possible behavior.
- Independent human patch acceptance: unmeasured (0 reviews). AI review does not count as human acceptance. No patch was merged.
- Median generation: {summary['median_generation_seconds']:.3f} seconds. Combined generation/evaluator timing and its exact scope are in summary.json; shared builds, downloads and queue delay are excluded.
- Local model API spend: $0.00 per attempt. Existing hardware and electricity are not assigned a monetary cost.
- Descriptive Wilson 95% interval: [{center-radius:.3f}, {center+radius:.3f}]. Metadata selection and tiny scope limit generalization.

## Frozen protocol and input separation

The manifest pins dataset revision/checksum, task IDs, base commits, local model digest, inference settings, agent/runner code hashes and budget before inference. Its call budget is {manifest["max_model_calls"]}; the declared generation policy is: {manifest["generation_policy"]} Canonical-input audit verifies that only issue text, repository name, ID and base commit reach generation. Reference patches and evaluation tests are kept in the ignored evaluator directory and are not supplied to the agent. See input-audit.json, generation-provenance.json and predictions.jsonl.

The agent reads pinned Git blobs without executing repository code on the host. BM25 and Python symbols retrieve implementations; a model call selects source targets. Raw SEARCH/REPLACE blocks preserve Python quotes and newlines. Edits must match a unique visible source anchor, respect source boundaries and parse as Python. At most one static-validation correction is permitted. No official test feedback is used to retry a candidate in this study. Tests execute in the official harness's disposable Docker containers inside the local Linux VM. This research evaluator is separate from the controlled Kubernetes App runner.

The retained model-evaluator image IDs, verified base commits and installed package lists are in container-images.json and evaluator-environments/. They were captured after grading, not pre-registered. V3 reference images were rebuilt for model grading; V4 reused instance images across stages. Source excerpts retain upstream license notices in upstream-licenses/. Full model final outputs are retained in *.agent.json; hidden model reasoning is not exported.

## Interpretation and limitations

Earlier 3B four-issue and 7B two-issue studies produced no usable patches and remain published. Development replays of those known issues are labeled development and never counted as fresh evidence. Changing model, context policy and task set together does not establish which change caused improvement. These public issues may have been included in model training. Further cohorts and independent review are needed before claiming dependable general-purpose repair.

The production App's supported repository adapter and permissions are unchanged. This study does not establish safe arbitrary-repository execution, multi-tenant service readiness or an always-on free cloud worker.

## Reproduce

Install the recorded research environment and local Ollama model. Obtain the dataset revision and verify the parquet checksum in manifest.json. For a new experiment, run freeze_repository_study.py with a new output directory and round, then validate_study_inputs.py and repository_experiment.py. Existing runs refuse overwrite. The official swebench==3.0.15 evaluator uses one worker, namespace empty for local ARM builds, 600-second test timeout and the separately stored selected canonical dataset. Run model, unchanged and reference controls with separate IDs. summarize_repository_study.py archives per-case grading results; it never exports reference fixes or test patches.
'''
    (study / 'REPORT.md').write_text(report)
    print(json.dumps({k: v for k, v in summary.items() if k != 'cases'}, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--study', type=Path, required=True)
    parser.add_argument('--round', type=int, required=True)
    args = parser.parse_args()
    summarize(args.study, args.round)
