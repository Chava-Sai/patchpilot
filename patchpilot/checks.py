"""Publish finite verification evidence on the exact draft commit, never merge."""
import hashlib
import re
import os
from datetime import datetime, timezone
from . import github

NAME = 'PatchPilot / independent verification'


def publish_checks(run):
    github.allowed_repository(run['repository'])
    if run.get('status') != 'ready_for_review' or run.get('kind') != 'ai' or run.get('review') == 'rejected':
        raise ValueError('Checks require a verified AI draft')
    events = run.get('events', [])
    if len(events) != 4 or [e.get('passed') for e in events] != [False, True, True, True]:
        raise ValueError('All four independent baseline and candidate outcomes are required')
    repo = run['repository']
    url = run.get('pull_request_url', '')
    match = re.fullmatch(r'https://github\.com/' + re.escape(repo) + r'/pull/(\d+)', url)
    if not match:
        raise ValueError('A draft in the allowlisted repository is required')
    pr = github.api(f'/repos/{repo}/pulls/{match[1]}')
    if not pr.get('draft') or pr.get('state') != 'open' or pr.get('merged'):
        raise ValueError('Only an open unmerged draft can receive verification')
    if pr['head']['repo']['full_name'] != repo:
        raise ValueError('Forked draft commits are unsupported')
    sha = pr['head']['sha']
    import base64
    file = github.api(f'/repos/{repo}/contents/calculator.py?ref={sha}')
    source = base64.b64decode(file['content']).decode()
    if source != run['candidate_source'] or hashlib.sha256(source.encode()).hexdigest() != run['candidate_sha256']:
        raise ValueError('Draft source differs from the verified candidate')
    app_id=os.environ.get('GITHUB_APP_ID')
    suffix=('&app_id='+app_id) if app_id else ''
    existing = github.api(f'/repos/{repo}/commits/{sha}/check-runs?check_name=PatchPilot%20%2F%20independent%20verification&per_page=100'+suffix)
    for check in existing.get('check_runs', []):
        if check.get('external_id') == run['id'] and (not app_id or str(check.get('app',{}).get('id')) == app_id):
            run['check_run_url'] = check['html_url']
            return run
    rows = '\n'.join(f'- {e["label"]}: ' + ('expected failure' if i == 0 else 'passed') for i, e in enumerate(events))
    result = github.api(f'/repos/{repo}/check-runs', {
        'name': NAME, 'head_sha': sha, 'external_id': run['id'],
        'status': 'completed', 'conclusion': 'success',
        'completed_at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'output': {'title': 'Finite verification passed; human review is pending',
                   'summary': rows + f'\n\nAttempt `{run["id"]}`; candidate SHA-256 `{run["candidate_sha256"]}`.\n\nThis result supports the controlled contract only. It is not a correctness guarantee. Never auto-merge.',
                   'annotations': [{'path': 'calculator.py', 'start_line': 1, 'end_line': 1, 'annotation_level': 'notice',
                                    'message': 'This exact source passed candidate reproduction and regression checks. Review the full patch before merging.'}]}})
    run['check_run_url'] = result['html_url']
    run['check_head_sha'] = sha
    return run
