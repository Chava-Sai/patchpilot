"""Fail before publication when tracked/staged source contains credential material."""
import re
import subprocess
from pathlib import Path
patterns=[rb'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',rb'\bgh[pousr]_[A-Za-z0-9]{30,}\b',rb'\bgithub_pat_[A-Za-z0-9_]{40,}\b',rb'\bsk-(?:proj-)?[A-Za-z0-9_-]{35,}\b']
files=subprocess.check_output(['git','ls-files','--cached','-z']).split(b'\0')
failures=[]
for raw in files:
    if not raw:continue
    path=Path(raw.decode())
    if not path.is_file():continue
    data=path.read_bytes()
    if any(re.search(p,data) for p in patterns):failures.append(str(path))
if failures:raise SystemExit('Credential-like content found in: '+', '.join(failures))
print('Tracked-source credential scan passed.')
