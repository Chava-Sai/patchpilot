"""Evaluate development changes independently from the immutable V6 study."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.guided_repair import STUDY, CASES
from scripts.grade_adaptive import grade, make_offline_spec, locked
from scripts.verify_adaptive import observe, write
from patchpilot.research_evidence import digest

EXTRA = {
    '23117': '''from sympy import Array
assert Array(iter([])).shape == (0,)
assert Array(iter([1,2])).shape == (2,)
assert Array([[],[],[]]).shape == (3,0)
try:
    Array([[], [1]])
except ValueError:
    pass
else:
    raise AssertionError('Ragged array accepted')''',
    '24909': '''from sympy.physics.units import W, V, meter, milli, kilo, micro
for unit in [meter, W, V]:
    for prefix in [milli, kilo, micro]:
        assert prefix * unit == prefix.scale_factor * unit
assert milli * milli == micro''',
    '21614': '''from sympy import Symbol, Derivative, MatrixSymbol
x = Symbol('x')
A = MatrixSymbol('A', 3, 2)
assert Derivative(A*x,x).kind == A.kind
assert Derivative(x,x, evaluate=False).kind == x.kind''',
}


def evaluate(folder):
    locked(STUDY)
    private = Path('.patchpilot/research/evaluations')
    rows = {row['instance_id']: row for row in json.loads((private/STUDY.name/'dataset.json').read_text())}
    target = folder/'grades'
    target.mkdir()
    logs = private/folder.name
    logs.mkdir()
    results = {}
    for proposal in json.loads((folder/'generated.json').read_text()):
        key = proposal['instance_id']
        suffix = key.split('-')[-1]
        row = rows[key]
        path = folder/(key+'.patch')
        if digest(path) != proposal['sha256'] or digest(folder/(key+'.agent.json')) != proposal['journal_sha256']:
            raise ValueError('Unexpected change')
        result = {}
        for name, probe in [('contract', CASES[suffix][-1]), ('extra', EXTRA[suffix])]:
            result[name] = {'program': probe}
            for label, patch in [('base', ''), ('candidate', path.read_text())]:
                if label == 'candidate' and not patch:
                    continue
                result[name][label] = observe(row['base_commit'], patch, {'probe': probe, 'tests': []})['probe']
        if proposal['generated']:
            grade((target, logs, row, make_offline_spec(row), 'development', path.read_text(), 240))
        results[key] = result
        print(key, {k: [v[x]['status'] for x in ('base', 'candidate') if x in v] for k,v in result.items()}, flush=True)
    write(folder/'contracts.json', results)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--study', required=True, type=Path)
    evaluate(parser.parse_args().study)
