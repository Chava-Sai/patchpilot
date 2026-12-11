"""Load ignored, owner-readable App configuration without logging secrets."""
import json
import os
import re
from pathlib import Path

CONFIG = Path(__file__).resolve().parent.parent / '.patchpilot' / 'github-app.json'

def load_app_config():
    data = json.loads(CONFIG.read_text())
    if not data.get('installation_id'):
        raise RuntimeError('Install the registered App on the sample repository first')
    owner=data['owner']['login']
    repository=data.get('repository',owner+'/patchpilot-sample')
    if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',repository):
        raise ValueError('Invalid controlled sample repository')
    os.environ.update(GITHUB_APP_ID=str(data['id']), GITHUB_INSTALLATION_ID=str(data['installation_id']),
        GITHUB_APP_PRIVATE_KEY_PATH=str(CONFIG.with_suffix('.pem')),
        GITHUB_WEBHOOK_SECRET=data['webhook_secret'],
        PATCHPILOT_REPOSITORIES=repository, PATCHPILOT_ISSUE_AUTHOR=data.get('issue_author',owner))
    os.environ.pop('PATCHPILOT_GITHUB_AUTH', None)
    os.environ.pop('PATCHPILOT_INSTALLATION_TOKEN', None)
    return data
