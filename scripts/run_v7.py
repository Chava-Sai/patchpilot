"""Run a frozen profile once and seal every record before external grading."""
import argparse
import json
from pathlib import Path
import sys
import time
import urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.repair_v7 import run_issue,OPTIONS
from patchpilot.research_evidence import digest


def check(study):
    manifest=json.loads((study/'manifest.json').read_text())
    for name,sha in manifest['policy_hashes'].items():
        if digest(name)!=sha:raise ValueError('Policy drift at '+name)
    if digest(study/'agent-inputs.json')!=manifest['agent_input_sha256']:raise ValueError('Input drift')
    if manifest['options']!=OPTIONS:raise ValueError('Options drift')
    return manifest


def artifacts(study):
    return {p.name:digest(p) for p in sorted(study.glob('*')) if p.is_file()
            and (p.name in ('manifest.json','agent-inputs.json','provenance.json') or p.name.startswith('sympy__sympy-'))}


def run(study):
    manifest=check(study)
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=10) as response:
        model=next(m for m in json.load(response)['models'] if m['name']==manifest['model'])
    if model['digest']!=manifest['model_digest'] or model.get('remote_host') or model.get('remote_model'):raise ValueError('Expected pinned local model')
    items=json.loads((study/'agent-inputs.json').read_text())
    if [i['instance_id'] for i in items]!=[i['instance_id'] for i in manifest['instances']]:raise ValueError('Wrong issue order')
    if (study/'provenance.json').exists():raise ValueError('Already started')
    (study/'provenance.json').write_text(json.dumps(dict(started_at=time.time(),manifest_sha256=digest(study/'manifest.json'),model_digest=model['digest']),indent=2)+'\n')
    for item in items:run_issue(item,manifest['model'],study)
    check(study)
    (study/'seal.json').write_text(json.dumps(dict(sealed_at=time.time(),files=artifacts(study)),indent=2)+'\n')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--study',type=Path,required=True)
    run(parser.parse_args().study)
