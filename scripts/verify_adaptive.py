"""Blind verification and one conditional feedback pass. No evaluator access."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot.adaptive import decision, generate_patch
from patchpilot.offline import checkout, IMAGE, PYTHON, REPO
from patchpilot.repository_agent import read_sources
from patchpilot.research_evidence import digest, seal_predictions
from patchpilot.verification import probe_allowed, select_tests, test_sources

RUNNER = Path('scripts/probe_runner.py')


def write(path, data):
    with path.open('x') as stream:
        stream.write(json.dumps(data, indent=2)+'\n')


def verify_policy(study):
    seal_predictions(study)
    manifest = json.loads((study/'manifest.json').read_text())
    for key, path in [('agent', 'patchpilot/repository_agent.py'), ('runner', 'scripts/repository_experiment.py'),
                      ('adaptive', 'patchpilot/adaptive.py'), ('verification', 'patchpilot/verification.py'),
                      ('protocol', 'docs/ADAPTIVE_PROTOCOL.md')]:
        if manifest[key+'_sha256'] != digest(path):
            raise ValueError('Frozen policy drift at '+key)
    if manifest['image_id'] != IMAGE:
        raise ValueError('Environment drift')
    return manifest


def observe(commit, patch, payload):
    start = time.monotonic()
    try:
        with checkout(commit, patch) as run:
            result = run(PYTHON, '-', json.dumps(payload), data=RUNNER.read_bytes(), seconds=100)
        data = json.loads(result.stdout.decode().splitlines()[-1])
        if sorted(data['tests']) != sorted('::'.join(t) for t in payload['tests']):
            raise ValueError('Missing observations')
    except (ValueError, IndexError, KeyError, OSError, subprocess.SubprocessError) as err:
        data = dict(tests={}, probe={'status': 'unavailable'}, error=type(err).__name__)
    data['seconds'] = round(time.monotonic()-start, 3)
    return data


def evidence(base, candidate):
    passed = {k for k, v in base['tests'].items() if v['status'] == 'pass'}
    status = {k: v['status'] for k, v in candidate['tests'].items()}
    return dict(base_probe=base['probe']['status'], candidate_probe=candidate['probe']['status'],
                comparable=sum(status.get(k) == 'pass' for k in passed),
                regressions=sorted(k for k in passed if status.get(k) == 'fail'),
                lost=sorted(k for k in passed if status.get(k) not in ('pass', 'fail')))


def first(study, item):
    start = time.monotonic()
    key = item['instance_id']
    patch = (study/(key+'.patch')).read_text()
    result = dict(instance_id=key, action='withhold', has_patch=bool(patch))
    if patch:
        journal = json.loads((study/(key+'.agent.json')).read_text())
        probe = journal['plan']['probe']
        tests = select_tests(test_sources(REPO, item['base_commit']), item['problem_statement'], patch)
        payload = dict(tests=tests, probe=probe if probe_allowed(probe) else '')
        base = observe(item['base_commit'], '', payload)
        draft = observe(item['base_commit'], patch, payload)
        metrics = evidence(base, draft)
        result.update(payload=payload, base=base, draft=draft, evidence=metrics, action=decision(metrics))
    result['seconds'] = round(time.monotonic()-start, 3)
    write(study/'checks'/(key+'.json'), result)
    print(key, result['action'], result.get('evidence', {}), flush=True)
    return result


def revise(study, item, manifest, row):
    start = time.monotonic()
    key = item['instance_id']
    previous = (study/(key+'.patch')).read_text()
    original = json.loads((study/(key+'.agent.json')).read_text())
    original['patch'] = previous
    feedback = dict(probe=row['payload']['probe'], old_result=row['base']['probe'],
                    draft_result=row['draft']['probe'], regressions={
                        k: row['draft']['tests'][k] for k in row['evidence']['regressions']})
    directory = study/'checks'
    record = dict(instance_id=key, keep_revision=False)
    patch = ''
    try:
        sources = read_sources(REPO, item['base_commit'])
        patch, journal = generate_patch(item, sources, manifest['model'], manifest['options'],
            max_calls=manifest['additional_feedback_calls'], output=directory/(key+'.agent.json'),
            original=original, feedback=feedback)
        record['validation_error'] = journal['validation_error']
        if patch and patch != previous:
            observation = observe(item['base_commit'], patch, row['payload'])
            metrics = evidence(row['base'], observation)
            record.update(revision=observation, evidence=metrics,
                          keep_revision=decision(metrics) == 'review')
        else:
            record['no_distinct_revision'] = True
    except Exception as exc:
        record['error'] = type(exc).__name__
    (directory/(key+'.patch')).open('x').write(patch)
    record['seconds'] = round(time.monotonic()-start, 3)
    write(directory/(key+'.revision.json'), record)
    print(key, 'keep revision', record['keep_revision'], flush=True)
    return record


def fingerprint(study):
    return {str(path.relative_to(study)): digest(path) for path in sorted([
        study/'candidate-seal.json', study/'decisions.json', *list((study/'checks').glob('*'))])}


def run_study(study):
    manifest = verify_policy(study)
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as response:
        model = next(m for m in json.load(response)['models'] if m['name'] == manifest['model'])
    if model.get('remote_host') or model.get('remote_model') or model['digest'] != manifest['model_digest']:
        raise ValueError('Expected frozen local model')
    directory = study/'checks'
    directory.mkdir()
    write(directory/'runner.json', dict(start=time.time(), files={
        name: digest(name) for name in ['scripts/verify_adaptive.py', 'scripts/probe_runner.py',
                                        'patchpilot/offline.py']}))
    items = json.loads((study/'agent-inputs.json').read_text())
    decisions = []
    with ThreadPoolExecutor(2) as pool:
        futures = [pool.submit(first, study, item) for item in items]
        for item, future in zip(items, futures):
            row = future.result()
            retry = row['action'] == 'retry'
            revision = revise(study, item, manifest, row) if retry else {}
            retained = revision.get('keep_revision', False)
            decisions.append(dict(instance_id=item['instance_id'], retry=retry,
                retained='revision' if retained else 'draft' if row['has_patch'] else 'empty',
                review=retained or row['action'] == 'review',
                seconds=round(row['seconds']+revision.get('seconds', 0), 3)))
    verify_policy(study)
    write(study/'decisions.json', decisions)
    write(study/'decision-seal.json', dict(sealed_at=time.time(), files=fingerprint(study)))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--study', type=Path, required=True)
    run_study(parser.parse_args().study)
