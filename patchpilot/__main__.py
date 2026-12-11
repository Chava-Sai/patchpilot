import argparse
import json
from pathlib import Path
import statistics
from .cases import CASES
from .core import attempt
from .server import serve, save
from .github import repair_issue, publish_draft

parser = argparse.ArgumentParser(description='PatchPilot local repair workbench')
commands = parser.add_subparsers(dest='command', required=True)
s = commands.add_parser('serve'); s.add_argument('--port', type=int, default=8765)
r = commands.add_parser('repair'); r.add_argument('case', choices=CASES); r.add_argument('--model', required=True); r.add_argument('--backend', choices=['docker', 'kubernetes'], default='docker')
b = commands.add_parser('benchmark'); b.add_argument('--output', default='reports/demo.json')
i = commands.add_parser('issue'); i.add_argument('repository'); i.add_argument('number', type=int); i.add_argument('--model', default='qwen2.5-coder:3b'); i.add_argument('--backend', choices=['docker','kubernetes'], default='kubernetes'); i.add_argument('--output', default='reports/github-repair.json')
args = parser.parse_args()
if args.command == 'serve':
    serve(args.port)
elif args.command == 'issue':
    result = repair_issue(args.repository,args.number,args.backend,args.model,on_update=save)
    save(result)
    Path(args.output).write_text(json.dumps(result,indent=2))
    print(json.dumps({'status':result['status'],'id':result['id'],'seconds':result['seconds']}))
    raise SystemExit(0 if result['status']=='ready_for_review' else 1)
elif args.command == 'repair':
    result = attempt(args.case, 'ollama', args.backend, args.model)
    save(result)
    print(json.dumps(result, indent=2))
    raise SystemExit(0 if result['status'] == 'ready_for_review' else 1)
else:
    runs = [attempt(case, strategy) for case in CASES for strategy in ('fixed', 'regression', 'noop')]
    report = {'dataset': 'patchpilot-educational-v1', 'claim': 'Scripted pipeline validation only. Not AI performance or SWE-bench.', 'attempts': len(runs), 'ready_for_review': sum(r['status'] == 'ready_for_review' for r in runs), 'regressions_detected': sum(r['status'] == 'regression_detected' for r in runs), 'median_seconds': statistics.median(r['seconds'] for r in runs), 'human_acceptance': None, 'api_cost_usd': 0, 'compute_cost_usd': None, 'runs': runs}
    path = Path(args.output); path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(report, indent=2))
    print(f'Wrote {len(runs)} scripted attempts to {path}')
