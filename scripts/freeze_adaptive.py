"""Select all disjoint compatible issues, using metadata only."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import time
import urllib.request

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
MODEL = 'qwen3.5:9b'
IMAGE = 'sha256:9299b211e83aa160d6d67af3298b8f33113e93fc816654e658d8437778a86eeb'


def digest(path):
    return sha256((ROOT/path).read_bytes()).hexdigest()


def cohort(rows, used):
    eligible = [r for r in rows if r['instance_id'] not in used
                and r['repo'] == 'sympy/sympy'
                and tuple(map(int, r['version'].split('.'))) >= (1, 8)]
    return sorted(eligible, key=lambda r: sha256(('patchpilot-v6:frozen:'+r['instance_id']).encode()).digest())


def freeze(study):
    data = ROOT/'.patchpilot/research/swe-lite-test.parquet'
    if digest(data) != '7a21f37b8bc179c7db5beeb14e88ac538ba283455c776e6b2535bbfb6e3551b4':
        raise ValueError('Dataset digest mismatch')
    prior = set()
    for path in (ROOT/'reports').glob('*/manifest.json'):
        prior.update(i['instance_id'] for i in json.loads(path.read_text()).get('instances', []))
    for path in (ROOT/'reports').glob('*/agent-inputs.json'):
        prior.update(i['instance_id'] for i in json.loads(path.read_text()))
    selected = cohort(pq.read_table(data, columns=['instance_id','repo','base_commit','version']).to_pylist(), prior)
    if len(prior) != 18 or len(selected) != 15:
        raise ValueError('Expected exactly 18 prior, 15 eligible. Never backfill.')
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as response:
        model = next(m for m in json.load(response)['models'] if m['name'] == MODEL)
    if model.get('remote_host') or model.get('remote_model'):
        raise ValueError('Local weights required')
    fields = ['instance_id','repo','base_commit','problem_statement']
    inputs = {r['instance_id']: r for r in pq.read_table(data, columns=fields).to_pylist()}
    payload = json.dumps([inputs[i['instance_id']] for i in selected], indent=2)+'\n'
    manifest = dict(policy='adaptive-v6', scope='All unused SymPy >=1.8 issues in SWE-bench Lite',
                    study_date=datetime.now(timezone.utc).date().isoformat(), frozen_at=time.time(),
                    dataset='princeton-nlp/SWE-bench_Lite', parquet_sha256=digest(data),
                    dataset_revision='6ec7bb89b9342f664a54a6e0a6ea6501d3437cc2',
                    excluded_prior_ids=sorted(prior), instances=selected, model=MODEL,
                    model_digest=model['digest'], prediction_label='patchpilot-first-v6',
                    options=dict(num_ctx=16384, num_predict=1800, temperature=0.35, seed=42, top_p=0.9),
                    max_model_calls=3, additional_feedback_calls=1, evaluation_timeout_seconds=240,
                    image_id=IMAGE, harness='swebench==3.0.15',
                    agent_input_sha256=sha256(payload.encode()).hexdigest(),
                    agent_sha256=digest('patchpilot/repository_agent.py'),
                    adaptive_sha256=digest('patchpilot/adaptive.py'),
                    verification_sha256=digest('patchpilot/verification.py'),
                    runner_sha256=digest('scripts/repository_experiment.py'),
                    protocol_sha256=digest('docs/ADAPTIVE_PROTOCOL.md'))
    study.mkdir(parents=True, exist_ok=False)
    (study/'agent-inputs.json').write_text(payload)
    (study/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(len(selected), 'issues locked', digest(study/'manifest.json'))


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True, type=Path)
    freeze(parser.parse_args().output)
