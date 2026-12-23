"""Materialize only public, graded repository patches for the read-only inspector."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STUDIES = ('repository-frozen-v3-2026-12-11', 'repository-frozen-v4-2026-12-11',
           'repository-frozen-v5-2026-12-12')

# Order is editorial. Results, patches and test names always come from the archive.
CASES = {
    'pytest-dev__pytest-11143': ('A number mistaken for a docstring',
        'When a Python file starts with a number, pytest treats it as a docstring and crashes while rewriting assertions.'),
    'sympy__sympy-22714': ('Real points rejected as imaginary',
        'With evaluation disabled, creating a point at (1, 2) raises an error. Imaginary coordinates must still be rejected.'),
    'sympy__sympy-21847': ('Missing terms in a polynomial',
        'A minimum total degree of two should include x·y. Checking the largest individual exponent drops that term.'),
    'sympy__sympy-23262': ('A tuple loses its trailing comma',
        'Printing a one-element tuple as (1) changes its type to an integer. The generated Python needs to preserve (1,).'),
    'pytest-dev__pytest-11148': ('A module loads twice',
        'Importing the same module via importlib creates two copies. One existing test also fails on unchanged code.'),
    'sympy__sympy-20322': ('Ceiling simplification changes the result',
        'Delaying evaluation changes how SymPy simplifies the same ceiling expression. Both paths should agree.'),
    'pytest-dev__pytest-9359': ('An extra line in assertion errors',
        'On Python 3.9 an assertion failure includes a line outside the failing statement.'),
    'pytest-dev__pytest-7490': ('A late xfail marker is ignored',
        'When a test adds an expected-failure marker while running, pytest reports a regular failure instead.'),
    'pytest-dev__pytest-8365': ('Temporary directories fail to open',
        'A username can contain characters that the file system forbids in directory names. This prevents pytest from creating a temporary folder.'),
    'sympy__sympy-20442': ('A unit conversion changes dimensions',
        'Converting joule-seconds to joules should leave the quantity alone. The original calculation produces a fractional power instead.'),
    'sympy__sympy-24102': ('Greek letters break the parser',
        'The Mathematica parser should recognize Greek letters in symbolic expressions.'),
    'pytest-dev__pytest-8906': ('Skipping an entire test module',
        'Calling skip at module level can produce a confusing collection error. The message should explain how to skip the whole module.'),
}


def read(path):
    return json.loads(path.read_text(encoding='utf8'))


def checks(folder, key, stage):
    return read(folder / 'official-reports' / stage / (key + '.json'))[key]


def build_studies(reports=ROOT / 'reports'):
    extended = read(reports / 'extended-contracts-2026-12-12/results.json')['cases']
    probes = {p['instance_id']: p for p in extended}
    records = {}
    for study in STUDIES:
        folder = reports / study
        manifest = read(folder / 'manifest.json')
        cases = {c['instance_id']: c for c in read(folder / 'summary.json')['cases']}
        generation = {g['instance_id']: g for g in read(folder / 'generation.json')}
        predicted = {p['instance_id']: p['model_patch'] for p in
                     map(json.loads, (folder / 'predictions.jsonl').read_text().splitlines())}
        for instance in manifest['instances']:
            key = instance['instance_id']
            title, issue = CASES[key]
            case, gen = cases[key], generation[key]
            patch = (folder / (key + '.patch')).read_text()
            digest = sha256(patch.encode()).hexdigest()
            if patch != predicted[key] or key in records:
                raise ValueError(f'Unexpected prediction for {key}')
            grade = checks(folder, key, 'model')
            baseline = checks(folder, key, 'baseline')
            if (grade['resolved'] != case['resolved'] or baseline['resolved']
                    or not grade['patch_successfully_applied']):
                raise ValueError(f'Inconsistent grading for {key}')
            probe = probes.get(key)
            extra = None
            if probe:
                if probe['patch_sha256'] != digest or probe['base_commit'] != instance['base_commit']:
                    raise ValueError(f'Additional tests do not match {key}')
                success = probe['candidate']['returncode'] == 0
                extra = {'passed': success, 'output': probe['candidate']['stdout' if success else 'stderr'],
                         'seconds': probe['candidate']['seconds'],
                         'count': json.loads(probe['candidate']['stdout'])['probes_passed'] if success else None}
            introduced = len(case['introduced_regression_tests'])
            status = ('regression_detected' if introduced or (extra and not extra['passed'])
                      else 'ready_for_review' if grade['resolved'] else 'not_resolved')
            events = []
            for prefix, report in [('Original', baseline), ('Candidate', grade)]:
                for group, label in [('FAIL_TO_PASS', 'issue'), ('PASS_TO_PASS', 'existing')]:
                    tests = report['tests_status'][group]
                    ok, fail = tests['success'], tests['failure']
                    if not ok and not fail:
                        continue
                    output = '\n'.join(['FAIL  ' + t for t in fail] + ['PASS  ' + t for t in ok])
                    events.append(dict(label=f'{prefix} · {label} tests', passed=not fail,
                                       output=output, counts=f'{len(ok)}/{len(ok)+len(fail)}'))
            if extra:
                events.append(dict(label='Additional checks', **extra))
            base = instance['base_commit']
            stem = instance['repo'].replace('/', '__')
            license_path = folder / 'upstream-licenses' / f'{stem}__{base[:12]}.txt'
            if not license_path.is_file():
                license_path = folder / 'upstream-licenses' / f'{stem}.txt'
            records[key] = dict(
                id=key, case_id=key, title=title, issue=issue, kind='ai', strategy='ollama',
                backend='Docker', model=manifest['model'], status=status, review='pending',
                created_at=gen['started_at'], seconds=case['generation_plus_evaluator_seconds'],
                patch=patch, source_file=gen['changed_files'][0], events=events,
                tokens={n: gen[n] for n in ('input_tokens', 'output_tokens')},
                study=dict(folder=study, repo=instance['repo'], base=base, digest=digest,
                           license=license_path.read_text(), resolved=grade['resolved'],
                           generation=gen['seconds'], calls=gen['model_calls'],
                           existing=case['regression_comparable_tests'], introduced=introduced,
                           control=case['environment_valid'], extra=extra))
    if records.keys() != CASES.keys():
        raise ValueError('Missing graded cases')
    revision = reports / 'point-contract-revision-2026-12-12'
    protocol = read(revision / 'protocol.json')
    key = protocol['instance_id']
    patch = (revision / 'revision.patch').read_text()
    if (protocol['base_commit'] != records[key]['study']['base']
            or sha256(patch.encode()).hexdigest() != protocol['patch_sha256']
            or not read(revision / 'official-report.json')[key]['resolved']):
        raise ValueError('Invalid revision')
    followup = read(revision / 'extended-results.json')['assistant_revision']
    if followup['returncode'] != 0:
        raise ValueError('Revision checks failed')
    records[key]['study']['revision'] = dict(
        patch=patch, probes=json.loads(followup['stdout'])['probes_passed'])
    return [records[key] for key in CASES]


if __name__ == '__main__':
    results = build_studies()
    target = ROOT / 'frontend/src/studies.json'
    target.write_text(json.dumps(results, ensure_ascii=False, indent=2) + '\n')
    print(f'Built {len(results)} public repository records.')
