"""Exercise local inference on known examples. Does not create GitHub artifacts."""
import argparse
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from patchpilot.core import attempt

# Kept separate from the frozen studies. These choices exercise multiple installed
# models and runtimes, and cannot establish how they compare.
CHECKS = (
    ('mean-empty', 'kubernetes', 'qwen2.5-coder:3b'),
    ('slug-whitespace', 'docker', 'qwen3.5:9b'),
    ('chunk-tail', 'docker', 'qwen2.5-coder:7b'),
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='New JSON file for all attempts')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Choose a new path to retain previous results')
    controller = ROOT / '.patchpilot/controller.kubeconfig'
    if not controller.is_file():
        parser.error('Create the restricted worker identity per docs/DEPLOYMENT.md')
    os.environ['KUBECONFIG'] = str(controller)
    os.environ['PATCHPILOT_KUBE_CONTEXT'] = 'patchpilot-controller'
    results = []
    for task, backend, model in CHECKS:
        run = attempt(task, 'ollama', backend, model)
        print(task, model, backend, run['status'], run['seconds'], flush=True)
        results.append(run)
    with args.output.open('x', encoding='utf8') as output:
        json.dump(results, output, indent=2)
        output.write('\n')
    if any(r['status'] != 'ready_for_review' or r['review'] != 'pending' or
           [e['passed'] for e in r['events']] != [False, True, True, True] for r in results):
        raise SystemExit('Review the recorded failures')


if __name__ == '__main__':
    main()
