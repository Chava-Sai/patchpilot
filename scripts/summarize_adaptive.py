"""Recompute paired metrics from sealed evidence without model or Docker access."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import statistics
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot.adaptive import decision
from patchpilot.research_evidence import digest, seal_predictions
from scripts.verify_adaptive import fingerprint, evidence


def wilson(successes, trials):
    if not trials:
        return None
    z = 1.959963984540054
    p = successes/trials
    center = p+z*z/(2*trials)
    half = z*math.sqrt((p*(1-p)+z*z/(4*trials))/trials)
    return [round(max(0, (center-half)/(1+z*z/trials)), 5),
            round(min(1, (center+half)/(1+z*z/trials)), 5)]


def paired(wins, losses):
    n = wins+losses
    if not n:
        return None
    return min(1, 2*sum(math.comb(n, k) for k in range(min(wins, losses)+1))/2**n)


def read(path):
    return json.loads(path.read_text())


def confirm(grade):
    return bool(grade.get('resolved') and grade.get('issue') and all(
        value == 'PASSED' for field in ('issue','existing') for value in grade[field].values()))


def assess(base, candidate):
    passes = [k for k,v in base.get('existing', {}).items() if v == 'PASSED']
    status = candidate.get('existing', {})
    failures = [k for k in passes if status.get(k) in ('FAILED','ERROR')]
    paired_count = sum(status.get(k) in ('PASSED','FAILED','ERROR') for k in passes)
    return dict(paired_existing=paired_count, new_failures=failures,
                lost=len(passes)-paired_count)


def summarize(study):
    if not (study/'candidate-seal.json').exists():
        raise ValueError('Missing original seal')
    seal = seal_predictions(study)
    if fingerprint(study) != read(study/'decision-seal.json')['files']:
        raise ValueError('Verification artifacts changed')
    grades = study/'grades'
    grade_seal = read(study/'grade-seal.json')
    if grade_seal['files'] != {p.name: digest(p) for p in grades.glob('*.json')}:
        raise ValueError('Grades changed')
    env = read(grades/'environment.json')
    if env['decision_seal_sha256'] != digest(study/'decision-seal.json'):
        raise ValueError('Decision seal changed')
    if read(study/'decision-seal.json')['sealed_at'] > env['started_at']:
        raise ValueError('Grading began before decisions were sealed')
    choices = read(study/'decisions.json')
    generation = read(study/'generation.json')
    expected = [i['instance_id'] for i in read(study/'manifest.json')['instances']]
    for values in (choices, generation):
        if [i['instance_id'] for i in values] != expected:
            raise ValueError('Case order mismatch')
    rows = []
    for d, g in zip(choices, generation):
        key = d['instance_id']
        check = read(study/'checks'/(key+'.json'))
        has = bool((study/(key+'.patch')).stat().st_size)
        base, reference = (read(grades/(key+'-'+stage+'.json')) for stage in ('base','reference'))
        ok = confirm(reference) and any(v in ('FAILED', 'ERROR') for v in base.get('issue', {}).values())
        draft = read(grades/(key+'-draft.json')) if has else {}
        if has and draft['patch_sha256'] != seal['patch_sha256'][key]:
            raise ValueError('Draft grade not bound to original')
        metrics = evidence(check['base'], check['draft']) if has else {}
        action = decision(metrics)
        if action != check['action'] or d['retry'] != (action == 'retry'):
            raise ValueError('Decision drift')
        retained = draft
        retry = {}
        if d['retry']:
            retry = read(study/'checks'/(key+'.revision.json'))
            revised_patch = study/'checks'/(key+'.patch')
            if revised_patch.stat().st_size and digest(revised_patch) != seal['patch_sha256'][key]:
                revision = read(grades/(key+'-revision.json'))
                if revision['patch_sha256'] != digest(revised_patch):
                    raise ValueError('Revision grade not bound to patch')
                if decision(evidence(check['base'],retry['revision'])) == 'review':
                    retained = revision
        choice = 'revision' if retained is not draft else 'draft' if has else 'empty'
        if choice != d['retained'] or d['review'] != (choice == 'revision' or action == 'review'):
            raise ValueError('Retention drift')
        rows.append(dict(instance_id=key, controls_valid=ok, generation=g['status'], action=action,
                    base_probe=metrics.get('base_probe'), local_regressions=metrics.get('regressions', []),
                    draft_confirmed=ok and confirm(draft), retained_confirmed=ok and confirm(retained),
                    retained=choice, review=d['review'], draft_checks=assess(base, draft) if has else None,
                    retained_checks=assess(base, retained) if retained else None,
                    generation_s=g['seconds'], verification_s=d['seconds'],
                    feedback_s=retry.get('seconds', 0), total_s=round(d['seconds']+g['seconds'],3)))
    n = len(rows)
    wins = sum(r['retained_confirmed'] and not r['draft_confirmed'] for r in rows)
    losses = sum(r['draft_confirmed'] and not r['retained_confirmed'] for r in rows)
    stats = dict(attempts=n, valid_controls=sum(r['controls_valid'] for r in rows),
                 generation=dict(Counter(r['generation'] for r in rows)),
                 probes=dict(Counter(r['base_probe'] for r in rows if r['base_probe'])),
                 feedback_attempts=sum(r['action']=='retry' for r in rows),
                 wins=wins, losses=losses, ties=n-wins-losses, sign_test_p=paired(wins, losses),
                 median_seconds={k: round(statistics.median(r[k] for r in rows), 3)
                       for k in ('generation_s','verification_s','total_s')},
                 total_extra_seconds=round(sum(r['verification_s'] for r in rows),3),
                 total_feedback_seconds=round(sum(r['feedback_s'] for r in rows),3),
                 api_cost_usd_per_attempt=sum(g['api_cost_usd'] for g in generation)/n,
                 compute_cost_usd=None, human_acceptance=None)
    for arm in ('draft','retained'):
        checks = [r[arm+'_checks'] for r in rows if r[arm+'_checks']]
        resolved = sum(r[arm+'_confirmed'] for r in rows)
        stats[arm] = dict(resolved=resolved, wilson95=wilson(resolved,n),
                       regressed=sum(bool(c['new_failures']) for c in checks),
                       comparable=sum(bool(c['paired_existing']) for c in checks),
                       test_regressions=sum(len(c['new_failures']) for c in checks),
                       test_pairs=sum(c['paired_existing'] for c in checks),
                       lost=sum(c['lost'] for c in checks))
    for label, predicate, outcome in [
        ('all_drafts',lambda r: bool(r['draft_checks']), 'draft_confirmed'),
        ('verified_drafts',lambda r: r['action']=='review','draft_confirmed'),
        ('adaptive',lambda r: r['review'],'retained_confirmed')]:
        sent = [r for r in rows if predicate(r)]
        stats[label] = dict(proposed=len(sent), confirmed=sum(r[outcome] for r in sent),
             failed=sum(r['controls_valid'] and not r[outcome] for r in sent),
             unknown=sum(not r['controls_valid'] for r in sent),
             missed=sum(not predicate(r) and r[outcome] for r in rows))
    return dict(summary=stats, cases=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--study', required=True, type=Path)
    args = parser.parse_args()
    result = summarize(args.study)
    (args.study/'summary.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps(result['summary'], indent=2))
