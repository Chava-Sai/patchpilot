"""Post-study development diagnostic against untouched base suites only."""
import json
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot.offline import PYTHON, REPO, checkout
from patchpilot.research_evidence import digest, seal_predictions
from scripts.verify_adaptive import write


def nearby(patch, files):
    targets = []
    for path in re.findall(r'^--- a/(sympy/[\w/]+\.py)$', patch, re.M):
        module = PurePosixPath(path)
        names = [module.stem, module.stem.removesuffix('_main')]
        if re.search(r'\b(?:_sympystr|_latex|_pretty|_repr_latex_)\b', patch):
            names.append('printing')
        for name in dict.fromkeys(names):
            candidate = str(module.parent/'tests'/('test_'+name+'.py'))
            if candidate in files and candidate not in targets:
                targets.append(candidate)
    return targets[:2]


def results(text):
    parsed = {}
    for line in text.splitlines():
        match = re.match(r'^\s*(test_\w+)\s+(ok|F|E)(?:\s|$)', line)
        if match:
            if match[1] in parsed:
                raise ValueError('Ambiguous duplicate test name')
            parsed[match[1]] = match[2]
    if not parsed or 'tests finished' not in text:
        raise ValueError('Incomplete test output')
    return parsed


def run_suite(commit, patch, path):
    try:
        with checkout(commit, patch) as run:
            proc = run(PYTHON, 'bin/test', '-C', '--verbose', '--seed', '42', path,
                       seconds=150, check=False)
        return results(proc.stdout.decode(errors='replace'))
    except (OSError, subprocess.SubprocessError, ValueError):
        return {}


def compare(item):
    key = item['instance_id']
    commit = item['base_commit']
    patch = (STUDY/(key+'.patch')).read_text()
    files = subprocess.check_output(['git', '--git-dir', str(REPO), 'ls-tree', '-r',
                                     '--name-only', commit]).decode().splitlines()
    paths = nearby(patch, set(files))
    start = time.monotonic()
    reports = []
    for path in paths:
        base = run_suite(commit, '', path)
        changed = run_suite(commit, patch, path)
        passed = [k for k, v in base.items() if v == 'ok']
        reports.append(dict(path=path, base_passes=len(passed), paired_passes=sum(
            changed.get(k) == 'ok' for k in passed), regressions=[k for k in passed
            if changed.get(k) in ('E','F')], lost=[k for k in passed if k not in changed],
            complete=bool(passed and changed)))
    result = dict(instance_id=key, files=reports, seconds=round(time.monotonic()-start, 3))
    print(key, [(r['base_passes'],len(r['regressions']),len(r['lost'])) for r in reports], flush=True)
    write(DEST/(key+'.json'), result)
    return result


STUDY = Path('reports/adaptive-v6-2026-12-23')
DEST = Path('reports/module-guard-development-2026-12-23')
if __name__ == '__main__':
    seal_predictions(STUDY)
    DEST.mkdir()
    items = [i for i in json.loads((STUDY/'manifest.json').read_text())['instances']
             if (STUDY/(i['instance_id']+'.patch')).stat().st_size]
    write(DEST/'plan.json', dict(scope='Post-hoc exposed development on ten sealed first drafts',
          study_sha256=digest(STUDY/'candidate-seal.json'), code_sha256=digest(__file__), started_at=time.time()))
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(compare, items))
