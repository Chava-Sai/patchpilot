"""One unprivileged, offline, ephemeral checkout per observation.

The only host input to the container is a pinned git archive and bounded
standard input. Neither model text nor repository text becomes a shell command.
"""
import contextlib
import os
from pathlib import Path
import re
import subprocess

REPO = Path('.patchpilot/research/repos/sympy__sympy')
IMAGE = 'sha256:9299b211e83aa160d6d67af3298b8f33113e93fc816654e658d8437778a86eeb'
PYTHON = '/opt/miniconda3/envs/testbed/bin/python'
DOCKER = ['docker', '--context', os.environ.get('PATCHPILOT_DOCKER_CONTEXT', 'colima-patchpilot')]
OPTIONS = [
    '--pull', 'never', '--read-only', '--network', 'none', '--user', '65532:65532',
    '--cap-drop', 'ALL', '--security-opt', 'no-new-privileges', '--pids-limit', '80',
    '--memory', '1200m', '--memory-swap', '1200m', '--cpus', '1', '--log-driver', 'none',
    '--tmpfs', '/tmp:rw,nosuid,nodev,noexec,size=480m,mode=1777', '--env', 'HOME=/tmp',
    '--env', 'PYTHONDONTWRITEBYTECODE=1', '--env', 'PYTHONPATH=/tmp/repo',
    '--env', 'PYTHONHASHSEED=0', '--env', 'PYTHONWARNINGS=ignore::UserWarning,ignore::SyntaxWarning',
    '--env', 'PATH=/opt/miniconda3/envs/testbed/bin:/usr/local/bin:/usr/bin:/bin',
    '--entrypoint', '/bin/sleep',
]


def docker(*args, data=b'', seconds=45, check=True):
    return subprocess.run(DOCKER + list(args), input=data, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, timeout=seconds, check=check)


@contextlib.contextmanager
def checkout(commit, *patches):
    if not re.fullmatch('[0-9a-f]{40}', commit):
        raise ValueError('Expected base SHA')
    archive = subprocess.check_output(['git', '--git-dir', str(REPO), 'archive', commit], timeout=60)
    container = docker('create', *OPTIONS, IMAGE, '360').stdout.decode().strip()
    if not re.fullmatch('[a-f0-9]{64}', container):
        raise RuntimeError('Expected a container ID')
    try:
        docker('start', container)
        docker('exec', container, 'mkdir', '/tmp/repo')

        def run(*args, **kw):
            return docker('exec', '-i', '-w', '/tmp/repo', container, *args, **kw)

        run('tar', '-xf', '-', '--no-same-owner', data=archive)
        del archive
        for patch in patches:
            if patch:
                run('git', 'apply', '--whitespace=nowarn', '-', data=patch.encode())
        yield run
    finally:
        docker('rm', '-f', container)
