import json
import os
import subprocess
import urllib.request
from .execution import IMAGE


def runtime_status():
    result = {'ollama': False, 'models': [], 'docker': False, 'kubernetes': False, 'image': IMAGE}
    try:
        with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=2) as r:
            result['models'] = [m['name'] for m in json.load(r)['models'] if not m.get('remote_host') and not m.get('remote_model')]
        result['ollama'] = True
    except Exception:
        pass
    probes = {'docker': ['docker','--context',os.environ.get('PATCHPILOT_DOCKER_CONTEXT','colima-patchpilot'),'image','inspect',IMAGE], 'kubernetes':['kubectl','--context',os.environ.get('PATCHPILOT_KUBE_CONTEXT','kind-patchpilot'),'get','namespace','patchpilot']}
    for name, command in probes.items():
        try:
            result[name] = subprocess.run(command, capture_output=True, timeout=3).returncode == 0
        except (OSError, subprocess.TimeoutExpired):
            pass
    result['repositories'] = [r for r in os.environ.get('PATCHPILOT_REPOSITORIES','').split(',') if r]
    result['github_auth'] = 'app' if os.environ.get('GITHUB_APP_ID') else 'local account' if os.environ.get('PATCHPILOT_GITHUB_AUTH') == 'gh' else 'not configured'
    return result
