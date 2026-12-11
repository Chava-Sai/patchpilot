"""GitHub API transport. Credentials never enter the execution container."""
import base64
import json
import os
import re
import subprocess
import time
import urllib.request
from .cases import CASES
from .core import attempt


def api(path, data=None, method=None):
    if not path.startswith('/') or '..' in path:
        raise ValueError('Invalid API path')
    token = os.environ.get('PATCHPILOT_INSTALLATION_TOKEN')
    if os.environ.get('GITHUB_APP_ID') and not token:
        token = installation_token()
    if token:
        req = urllib.request.Request('https://api.github.com' + path, data=json.dumps(data).encode() if data is not None else None, method=method or ('POST' if data is not None else 'GET'), headers={'Authorization': 'Bearer '+token, 'Accept': 'application/vnd.github+json', 'User-Agent': 'PatchPilot', 'X-GitHub-Api-Version': '2022-11-28'})
        with urllib.request.urlopen(req, timeout=30) as response:
            return json.load(response)
    if os.environ.get('PATCHPILOT_GITHUB_AUTH') != 'gh':
        raise RuntimeError('Configure GitHub App credentials or explicitly enable local gh authentication')
    command = ['gh', 'api', path, '--method', method or ('POST' if data is not None else 'GET')]
    if data is not None:
        command += ['--input', '-']
    result = subprocess.run(command, input=json.dumps(data) if data is not None else None, text=True, capture_output=True, timeout=40)
    if result.returncode:
        raise RuntimeError('GitHub API failed: ' + result.stderr[:800])
    return json.loads(result.stdout) if result.stdout.strip() else {}


def app_jwt():
    def encoded(value):
        return base64.urlsafe_b64encode(json.dumps(value, separators=(',', ':')).encode()).rstrip(b'=')
    now = int(time.time())
    signing = encoded({'alg': 'RS256', 'typ': 'JWT'}) + b'.' + encoded({'iat': now-60, 'exp': now+540, 'iss': os.environ['GITHUB_APP_ID']})
    signature = subprocess.run(['openssl', 'dgst', '-sha256', '-sign', os.environ['GITHUB_APP_PRIVATE_KEY_PATH']], input=signing, capture_output=True, check=True).stdout
    return (signing+b'.'+base64.urlsafe_b64encode(signature).rstrip(b'=')).decode()

def app_api(path, data=None, method=None):
    if not path.startswith('/app') or '..' in path:
        raise ValueError('Invalid App API path')
    req=urllib.request.Request('https://api.github.com'+path,data=json.dumps(data).encode() if data is not None else None,
        method=method or ('POST' if data is not None else 'GET'),headers={'Authorization':'Bearer '+app_jwt(),'Accept':'application/vnd.github+json','User-Agent':'PatchPilot'})
    with urllib.request.urlopen(req,timeout=30) as response:
        raw=response.read()
        return json.loads(raw) if raw else {}

def installation_token():
    jwt=app_jwt()
    installation = os.environ['GITHUB_INSTALLATION_ID']
    if not installation.isdigit():
        raise ValueError('Invalid installation ID')
    req = urllib.request.Request(f'https://api.github.com/app/installations/{installation}/access_tokens', data=b'{}', headers={'Authorization':'Bearer '+jwt, 'Accept':'application/vnd.github+json','User-Agent':'PatchPilot'})
    with urllib.request.urlopen(req, timeout=20) as response:
        return json.load(response)['token']


def allowed_repository(repo):
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', repo):
        raise ValueError('Invalid repository name')
    if repo not in os.environ.get('PATCHPILOT_REPOSITORIES', '').split(','):
        raise ValueError('Repository is not allowlisted')


def repair_issue(repo, number, backend, model, *, on_update=None, run_id=None, should_cancel=None):
    """Narrow, auditable adapter: calculator.py and the mean contract only."""
    allowed_repository(repo)
    number = int(number)
    issue = api(f'/repos/{repo}/issues/{number}')
    if issue.get('pull_request') or issue.get('state') != 'open':
        raise ValueError('Expected an open issue, not a pull request')
    repository = api(f'/repos/{repo}')
    branch = repository['default_branch']
    head = api(f'/repos/{repo}/commits/{branch}')['sha']
    file = api(f'/repos/{repo}/contents/calculator.py?ref={head}')
    if file.get('type') != 'file' or file.get('size', 100000) > 32000:
        raise ValueError('Unsupported sample source')
    source = base64.b64decode(file['content']).decode()
    case = {**CASES['mean-empty'], 'title': issue['title'], 'issue': issue['title']+'\n'+(issue.get('body') or '')[:16000], 'source': source}
    context = {'repository': repo, 'issue_number': number, 'issue_url': issue['html_url'], 'base_commit': head, 'base_branch': branch, 'source_file': 'calculator.py', 'source_blob_sha': file['sha']}
    def progress(record):
        record.update(context)
        if on_update: on_update(record)
    record = attempt('mean-empty', 'ollama', backend, model, on_update=progress, run_id=run_id, case_override=case, should_cancel=should_cancel)
    record.update(context)
    record['patch'] = record['patch'].replace('a/candidate.py','a/calculator.py').replace('b/candidate.py','b/calculator.py')
    return record


def publish_draft(run):
    if run.get('status') != 'ready_for_review' or run.get('review') == 'rejected' or run.get('kind') != 'ai':
        raise ValueError('A verified AI patch without a rejected review is required')
    if run.get('pull_request_url'):
        return run
    repo = run['repository']; allowed_repository(repo)
    # Refuse stale proposals rather than overwriting new maintainer work.
    if api(f'/repos/{repo}/commits/{run["base_branch"]}')['sha'] != run['base_commit']:
        raise ValueError('Base branch changed; run a new repair')
    branch = 'patchpilot/' + run['id']
    existing = api(f'/repos/{repo}/pulls?state=all&head={repo.split("/")[0]}:{branch}')
    if existing:
        run['pull_request_url'] = existing[0]['html_url']; return run
    refs = api(f'/repos/{repo}/git/matching-refs/heads/{branch}')
    if not any(r['ref'] == 'refs/heads/'+branch for r in refs):
        api(f'/repos/{repo}/git/refs', {'ref':'refs/heads/'+branch, 'sha':run['base_commit']})
    current = api(f'/repos/{repo}/contents/calculator.py?ref={branch}')
    content = base64.b64encode(run['candidate_source'].encode()).decode()
    if base64.b64decode(current['content']).decode() != run['candidate_source']:
        api(f'/repos/{repo}/contents/calculator.py', {'message':'fix: validate empty averages', 'branch':branch, 'sha':current['sha'], 'content':content}, 'PUT')
    body = f'Addresses #{run["issue_number"]}.\n\nGenerated locally by `{run["model"]}`. Original reproduction fails; candidate reproduction and regression checks pass using `{run["backend"]}`.\n\nAttempt: `{run["id"]}`; base: `{run["base_commit"]}`; elapsed: {run["seconds"]} seconds.\n\nScope: controlled sample repository and fixed independent checks, not a general correctness guarantee. Human review is pending; this draft is a proposal only. **Never auto-merge.**'
    pr = api(f'/repos/{repo}/pulls', {'title':'fix: reject empty averages', 'head':branch, 'base':run['base_branch'], 'body':body, 'draft':True})
    run['pull_request_url'] = pr['html_url']
    return run
