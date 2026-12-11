"""Record supplied human judgments without modifying evidence or merging code."""
import argparse
import hashlib
import json
from pathlib import Path
import time
parser=argparse.ArgumentParser();parser.add_argument('--reviewer',required=True);parser.add_argument('--role',choices=['owner','independent_developer','maintainer'],required=True);parser.add_argument('--decisions',type=Path,required=True);args=parser.parse_args()
pilot=Path('reports/pilot-2026-12-10/report.json');runs={r['case_id']:r for r in json.loads(pilot.read_text())['runs']}
data=json.loads(args.decisions.read_text());records=[]
for decision in data:
    case=decision['case_id']
    if case not in runs or decision['decision'] not in ('accepted','changes_requested') or not decision.get('reason','').strip():raise ValueError('Each review needs a known case, decision and reason')
    if case in [r['case_id'] for r in records]:raise ValueError('Duplicate case decision')
    records.append({**decision,'reviewer':args.reviewer,'reviewer_role':args.role,'run_id':runs[case]['id'],'candidate_sha256':runs[case]['candidate_sha256'],'reviewed_at':time.time()})
path=Path('reports/human-reviews.json')
if path.exists():raise SystemExit('Reviews already exist; preserve the previous file and declare an explicit new review round.')
path.write_text(json.dumps({'scope':'Supplied human decisions; no automated judgments and no code merge','evidence_sha256':hashlib.sha256(pilot.read_bytes()).hexdigest(),'reviews':records,'reviewed':len(records),'accepted':sum(r['decision']=='accepted' for r in records),'pending':len(runs)-len(records),'acceptance_rate':sum(r['decision']=='accepted' for r in records)/len(records) if records else None},indent=2)+'\n')
print('Recorded human reviews. No repository writes or merges performed.')
