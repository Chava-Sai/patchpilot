"""Execution boundaries. Host execution is reserved for built-in scripted fixtures."""
import json
import os
import re
import selectors
from pathlib import Path
from .source_policy import validate_source
import shutil
import subprocess
import tempfile
import time
import uuid

IMAGE = os.environ.get('PATCHPILOT_RUNNER_IMAGE', 'patchpilot-runner:local')

def checked_result(passed, output, started):
    # A killed container, failed import or empty log is not a reproduced bug.
    # This detects accidents, not a malicious program forging unittest output.
    if not re.search(r'Ran \d+ tests? in ', output) or not re.search(r'\n(?:OK|FAILED \([^\n]+\))\s*$', output):
        raise RuntimeError('Test runner did not finish normally: ' + output[-2000:])
    return {'passed': passed, 'output': output, 'seconds': round(time.monotonic()-started, 3)}

def bounded_process(command, cwd, timeout=25, limit=65536):
    """Drain bounded bytes; terminate noisy or hanging runners without disk capture."""
    process = subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    chunks=[];size=0;deadline=time.monotonic()+timeout
    selector=selectors.DefaultSelector();selector.register(process.stdout,selectors.EVENT_READ)
    try:
        while True:
            remaining=deadline-time.monotonic()
            if remaining<=0:raise RuntimeError('Test runner deadline exceeded')
            if not selector.select(min(remaining,.5)):continue
            block=os.read(process.stdout.fileno(),8192)
            if not block:break
            size+=len(block)
            if size>limit:raise RuntimeError('Test output exceeded the 64 KB limit')
            chunks.append(block)
        return process.wait(timeout=max(.1,deadline-time.monotonic())),b''.join(chunks).decode(errors='replace')
    finally:
        selector.close();process.stdout.close()
        if process.poll() is None:process.kill()
        process.wait()

def test_script(case, phase):
    bodies = [case['reproduction']] if phase == 'reproduction' else case['regressions']
    methods = '\n'.join(f'    def test_{i}(self):\n        {body}\n' for i, body in enumerate(bodies))
    return 'import unittest\nimport candidate as module\nclass Checks(unittest.TestCase):\n' + methods + "\nunittest.main(verbosity=2)\n"

def job_manifest(name, config):
    return {
        'apiVersion': 'batch/v1', 'kind': 'Job',
        'metadata': {'name': name, 'namespace': 'patchpilot', 'labels': {'app': 'patchpilot-runner'}},
        'spec': {'backoffLimit': 0, 'activeDeadlineSeconds': 30, 'ttlSecondsAfterFinished': 300,
            'template': {'metadata': {'labels': {'app': 'patchpilot-runner'}}, 'spec': {
                'restartPolicy': 'Never', 'automountServiceAccountToken': False,
                'securityContext': {'runAsNonRoot': True, 'runAsUser': 65532, 'runAsGroup': 65532, 'seccompProfile': {'type': 'RuntimeDefault'}},
                'containers': [{'name': 'tests', 'image': IMAGE, 'imagePullPolicy': 'IfNotPresent',
                    'command': ['python', '-B', '/work/checks.py'],
                    'env': [{'name': 'PYTHONDONTWRITEBYTECODE', 'value': '1'}],
                    'securityContext': {'readOnlyRootFilesystem': True, 'allowPrivilegeEscalation': False, 'capabilities': {'drop': ['ALL']}},
                    'resources': {'requests': {'cpu': '100m', 'memory': '64Mi'}, 'limits': {'cpu': '1', 'memory': '128Mi'}},
                    'volumeMounts': [{'name': 'source', 'mountPath': '/work', 'readOnly': True}]}],
                'volumes': [{'name': 'source', 'configMap': {'name': config}}]}}}}

def execute(source, script, backend, *, trusted_fixture=False):
    if len(source.encode()) > 32_000:
        raise ValueError('Candidate exceeds 32 KB limit')
    validate_source(source)
    if backend == 'fixture' and not trusted_fixture:
        raise ValueError('Host execution is restricted to built-in fixtures')
    started = time.monotonic()
    if backend == 'kubernetes':
        if not shutil.which('kubectl'):
            raise RuntimeError('kubectl is missing; follow docs/SETUP.md')
        name = 'repair-' + uuid.uuid4().hex[:12]
        config = {'apiVersion': 'v1', 'kind': 'ConfigMap', 'metadata': {'name': name, 'namespace': 'patchpilot'}, 'data': {'candidate.py': source, 'checks.py': script}}
        def kubectl(args, **kw):
            return subprocess.run(['kubectl', '--context', os.environ.get('PATCHPILOT_KUBE_CONTEXT', 'kind-patchpilot'), '-n', 'patchpilot', *args], capture_output=True, text=True, timeout=45, **kw)
        try:
            for resource in (config, job_manifest(name, name)):
                result = kubectl(['create', '-f', '-'], input=json.dumps(resource))
                if result.returncode:
                    raise RuntimeError(result.stderr[:2000])
            deadline = time.monotonic() + 40
            while time.monotonic() < deadline:
                result = kubectl(['get', 'job', name, '-o', 'json'])
                if result.returncode:
                    raise RuntimeError(result.stderr[:2000])
                status = json.loads(result.stdout).get('status', {})
                if status.get('succeeded') or status.get('failed'):
                    logs = kubectl(['logs', 'job/' + name, '--limit-bytes=12000']).stdout
                    return checked_result(bool(status.get('succeeded')), logs, started)
                time.sleep(.5)
            raise RuntimeError('Kubernetes execution timed out')
        finally:
            kubectl(['delete', 'job,configmap', name, '--ignore-not-found', '--wait=false'])
    scratch = Path.home() / '.patchpilot' / 'scratch'
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='run-', dir=scratch) as directory:
        root = Path(directory)
        root.chmod(0o755)
        (root / 'candidate.py').write_text(source)
        (root / 'checks.py').write_text(script)
        if backend == 'fixture':
            import sys
            command = [sys.executable, '-B', 'checks.py']
        elif backend == 'docker':
            if not shutil.which('docker'):
                raise RuntimeError('Docker is missing; follow docs/SETUP.md')
            name = 'patchpilot-' + uuid.uuid4().hex[:12]
            command = ['docker', '--context', os.environ.get('PATCHPILOT_DOCKER_CONTEXT', 'colima-patchpilot'), 'run', '--name', name, '--rm', '--log-driver', 'none', '--network', 'none', '--read-only', '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--user', '65532:65532', '--pids-limit', '64', '--memory', '128m', '--cpus', '1', '-v', f'{directory}:/work:ro', '-w', '/work', IMAGE, 'python', '-B', 'checks.py']
        else:
            raise ValueError('Unknown execution backend')
        try:
            returncode, logs = bounded_process(command, root)
            if backend == 'docker' and returncode in (125, 126, 127):
                raise RuntimeError(logs)
            return checked_result(returncode == 0, logs[-12000:], started)
        finally:
            if backend == 'docker':
                subprocess.run(['docker', '--context', os.environ.get('PATCHPILOT_DOCKER_CONTEXT', 'colima-patchpilot'), 'rm', '-f', name], capture_output=True, timeout=10)
