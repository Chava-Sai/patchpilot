"""Recompute research outcomes from sealed generation and evaluator observations."""
import argparse,json,statistics
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_v7 import artifacts
from scripts.summarize_adaptive import confirm,assess,wilson,paired
from patchpilot.research_evidence import digest


def summarize(study):
    read=lambda p:json.loads(p.read_text())
    manifest=read(study/'manifest.json');seal=read(study/'seal.json')
    if seal['files']!=artifacts(study):raise ValueError('Generation evidence changed')
    folder=study/'grades';gseal=read(study/'grades-seal.json')
    if gseal['files']!={p.name:digest(p) for p in folder.glob('*.json')}:raise ValueError('Grade drift')
    env=read(folder/'environment.json')
    if env['seal_sha256']!=digest(study/'seal.json') or env['started_at']<seal['sealed_at']:raise ValueError('Seal order mismatch')
    rows=[]
    for item in manifest['instances']:
        key=item['instance_id'];r=read(study/(key+'.json'))
        base=read(folder/(key+'-base.json'));ref=read(folder/(key+'-reference.json'))
        valid=confirm(ref) and any(v in ('FAILED','ERROR') for v in base.get('issue',{}).values())
        patches={c['attempt']:study/(key+f'.attempt-{c["attempt"]}.patch') for c in r['candidates']}
        nonempty=[n for n,p in patches.items() if p.stat().st_size]
        chosen=r.get('chosen');first=nonempty[0] if nonempty else None
        if chosen and (study/(key+'.patch')).read_bytes()!=patches[chosen].read_bytes():raise ValueError('Chosen patch differs')
        grades={n:read(folder/(key+f'-attempt-{n}.json')) for n in nonempty}
        for n,g in grades.items():
            if g['patch_sha256']!=digest(patches[n]):raise ValueError('Patch grade mismatch')
        row=dict(instance_id=key,controls_valid=valid,has_patch=bool(nonempty),ready=r['ready'],chosen=chosen,
            first_resolved=valid and confirm(grades.get(first,{})),chosen_resolved=valid and confirm(grades.get(chosen,{})),
            first_regressions=assess(base,grades[first]) if first else None,
            chosen_regressions=assess(base,grades[chosen]) if chosen else None,
            whole_suite_exit=grades.get(chosen,{}).get('exit_code'),seconds=r['seconds'],calls=len(r['calls']),
            input_tokens=sum(c.get('input_tokens',0) for c in r['calls']),output_tokens=sum(c.get('output_tokens',0) for c in r['calls']),
            usage_complete=all(type(c.get('input_tokens')) is int and type(c.get('output_tokens')) is int for c in r['calls']),
            base_probe=r.get('base_probe',{}).get('status'),error=r.get('error'))
        rows.append(row)
    n=len(rows);wins=sum(r['chosen_resolved'] and not r['first_resolved'] for r in rows);losses=sum(r['first_resolved'] and not r['chosen_resolved'] for r in rows)
    stats=dict(attempts=n,controls_valid=sum(r['controls_valid'] for r in rows),nonempty=sum(r['has_patch'] for r in rows),
        first_resolved=sum(r['first_resolved'] for r in rows),chosen_resolved=sum(r['chosen_resolved'] for r in rows),
        proposed=sum(r['ready'] for r in rows),proposed_confirmed=sum(r['ready'] and r['chosen_resolved'] for r in rows),
        proposed_failed=sum(r['ready'] and r['controls_valid'] and not r['chosen_resolved'] for r in rows),
        withheld_successes=sum(not r['ready'] and r['chosen_resolved'] for r in rows),
        wins=wins,losses=losses,ties=n-wins-losses,paired_p=paired(wins,losses),
        median_seconds=round(statistics.median(r['seconds'] for r in rows),3),
        api_cost_usd_per_attempt=0,compute_cost_usd=None,human_acceptance=None,
        calls=sum(r['calls'] for r in rows),input_tokens_observed=sum(r['input_tokens'] for r in rows),
        output_tokens_observed=sum(r['output_tokens'] for r in rows),usage_complete=all(r['usage_complete'] for r in rows))
    stats['descriptive_wilson95']=wilson(stats['chosen_resolved'],n)
    for arm in ('first','chosen'):
        checks=[r[arm+'_regressions'] for r in rows if r[arm+'_regressions']]
        stats[arm+'_regressions']=dict(affected=sum(bool(c['new_failures']) for c in checks),
            comparable=len(checks),failed_tests=sum(len(c['new_failures']) for c in checks),
            paired_tests=sum(c['paired_existing'] for c in checks),lost=sum(c['lost'] for c in checks))
    return dict(summary=stats,cases=rows)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--study',type=Path,required=True);args=parser.parse_args()
    value=summarize(args.study);(args.study/'summary.json').write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(value['summary'],indent=2))
