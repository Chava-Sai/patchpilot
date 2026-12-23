"""Post-seal scoring against canonical tests in the shared offline image."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time

import pyarrow.parquet as pq
from swebench.harness.constants import START_TEST_OUTPUT, END_TEST_OUTPUT
from swebench.harness.grading import get_eval_report, get_logs_eval
from swebench.harness.test_spec.test_spec import TestSpec
from swebench.harness.constants import MAP_REPO_VERSION_TO_SPECS
from swebench.harness.test_spec.create_scripts import make_eval_script_list

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot.offline import checkout, PYTHON, IMAGE, docker
from patchpilot.research_evidence import digest, validate_agent_records
from scripts.verify_adaptive import verify_policy, fingerprint, write

DATA = Path('.patchpilot/research/swe-lite-test.parquet')


def locked(study):
    manifest = verify_policy(study)
    seal = json.loads((study/'decision-seal.json').read_text())
    if fingerprint(study) != seal['files']:
        raise ValueError('Feedback decisions changed')
    for path, sha in json.loads((study/'checks/runner.json').read_text())['files'].items():
        if digest(path) != sha:
            raise ValueError('Verification code drift')
    if digest(DATA) != manifest['parquet_sha256'] or manifest['harness'] != 'swebench=='+version('swebench'):
        raise ValueError('Evaluator version drift')
    return manifest


def make_offline_spec(row):
    # Full make_test_spec downloads requirements to build an image. We already
    # have the pinned image. Build only the canonical test script and labels.
    repo, version = row['repo'], row['version']
    settings = MAP_REPO_VERSION_TO_SPECS[repo][version]
    script = make_eval_script_list(row, settings, 'testbed', '/testbed',
                                   row['base_commit'], row['test_patch'])
    return TestSpec(instance_id=row['instance_id'], repo=repo, version=version,
                    eval_script_list=script, env_script_list=[], repo_script_list=[],
                    arch='arm64', language='py', docker_specs={}, namespace=None,
                    FAIL_TO_PASS=json.loads(row['FAIL_TO_PASS']),
                    PASS_TO_PASS=json.loads(row['PASS_TO_PASS']))


def command(spec):
    parts = shlex.split(spec.eval_script_list[-3])
    if parts[:4] != ['PYTHONWARNINGS=ignore::UserWarning,ignore::SyntaxWarning',
                     'bin/test', '-C', '--verbose'] or len(parts) < 5:
        raise ValueError('Unexpected command for SymPy')
    if not all(re.fullmatch(r'sympy/[\w/]+\.py', name) for name in parts[4:]):
        raise ValueError('Invalid test path')
    return [PYTHON, *parts[1:]]


def grade(task):
    folder, private, row, spec, label, patch, timeout = task
    key = row['instance_id']
    start = time.monotonic()
    log = private/(key+'-'+label+'.log')
    record = dict(instance_id=key, stage=label, started_at=time.time(),
                  patch_sha256=hashlib.sha256(patch.encode()).hexdigest(),
                  test_patch_sha256=hashlib.sha256(row['test_patch'].encode()).hexdigest(),
                  resolved=False, command=command(spec))
    try:
        with checkout(row['base_commit'], patch, row['test_patch']) as run:
            result = run(*record['command'], seconds=timeout, check=False)
        body = result.stdout.decode(errors='replace')
        if START_TEST_OUTPUT in body or END_TEST_OUTPUT in body:
            raise ValueError('Unexpected test delimiters')
        with log.open('x') as stream:
            stream.write(START_TEST_OUTPUT+'\n'+body+'\n'+END_TEST_OUTPUT+'\n')
        prediction = dict(instance_id=key, model_name_or_path=label, model_patch=patch)
        outcome = get_eval_report(spec, prediction, str(log), True)[key]
        parsed, found = get_logs_eval(spec, str(log))
        if not found or not parsed or 'tests finished' not in body:
            raise ValueError('Missing or incomplete results')
        record.update(resolved=outcome['resolved'], exit_code=result.returncode, log_sha256=digest(log),
                      issue={name: parsed.get(name, 'MISSING') for name in spec.FAIL_TO_PASS},
                      existing={name: parsed.get(name, 'MISSING') for name in spec.PASS_TO_PASS})
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        record.update(error=type(exc).__name__)
        if isinstance(exc, subprocess.CalledProcessError):
            with log.open('xb') as stream:
                stream.write(exc.stdout or b'')
    record['seconds'] = round(time.monotonic()-start, 3)
    write(folder/(key+'-'+label+'.json'), record)
    print(key, label, record.get('error', 'resolved' if record['resolved'] else 'unresolved'),
          record['seconds'], flush=True)


def evaluate(study):
    manifest = locked(study)
    rows = {r['instance_id']: r for r in pq.read_table(DATA).to_pylist()}
    validate_agent_records(json.loads((study/'agent-inputs.json').read_text()), manifest['instances'], rows)
    selected = [rows[i['instance_id']] for i in manifest['instances']]
    private = Path('.patchpilot/research/evaluations')/study.name
    folder = study/'grades'
    tasks = []
    for row in selected:
        spec = make_offline_spec(row)
        command(spec)
        if (spec.repo != 'sympy/sympy'
                or not spec.FAIL_TO_PASS):
            raise ValueError('Unexpected evaluation environment or empty issue tests')
        key = row['instance_id']
        patch = (study/(key+'.patch')).read_text()
        revision = study/'checks'/(key+'.patch')
        cases = [('base', ''), ('reference', row['patch'])]
        if patch:
            cases.append(('draft', patch))
        if revision.exists() and revision.read_text() and revision.read_text() != patch:
            cases.append(('revision', revision.read_text()))
        tasks.extend((folder, private, row, spec, arm, change, manifest['evaluation_timeout_seconds'])
                     for arm, change in cases)
    private.mkdir(parents=True)
    folder.mkdir()
    write(private/'dataset.json', selected)
    subprocess.run([sys.executable, 'scripts/validate_study_inputs.py', '--study', str(study),
                    '--evaluation'], check=True)
    inventory = docker('run', '--rm', '--network', 'none', '--read-only', '--user', '65532:65532',
                       '--entrypoint', PYTHON, IMAGE, '-c',
                       'import sys,mpmath;print(sys.version);print(mpmath.__version__)')
    write(folder/'environment.json', dict(started_at=time.time(), jobs=len(tasks), workers=3,
          python_mpmath=inventory.stdout.decode().strip(), swebench=version('swebench'), image=IMAGE,
          evaluator_sha256=digest(__file__), decision_seal_sha256=digest(study/'decision-seal.json')))
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(grade, tasks))
    locked(study)
    write(study/'grade-seal.json', dict(sealed_at=time.time(), files={
        path.name: digest(path) for path in sorted(folder.glob('*.json'))}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--study', type=Path, required=True)
    evaluate(parser.parse_args().study)
