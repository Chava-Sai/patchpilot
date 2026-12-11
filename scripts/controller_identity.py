"""Issue a short-lived namespace-only controller identity; never print its token."""
import json
import os
from pathlib import Path
import subprocess

def kubectl(*args):
    return subprocess.check_output(['kubectl','--context','kind-patchpilot',*args],text=True)

original=json.loads(kubectl('config','view','--minify','--raw','-o','json'))
token=kubectl('-n','patchpilot','create','token','patchpilot-controller','--duration=24h').strip()
config={'apiVersion':'v1','kind':'Config','clusters':[{'name':'patchpilot','cluster':original['clusters'][0]['cluster']}],
    'users':[{'name':'controller','user':{'token':token}}],
    'contexts':[{'name':'patchpilot-controller','context':{'cluster':'patchpilot','user':'controller','namespace':'patchpilot'}}],
    'current-context':'patchpilot-controller'}
path=Path('.patchpilot/controller.kubeconfig')
temporary=path.with_suffix('.tmp')
fd=os.open(temporary,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f:json.dump(config,f)
temporary.chmod(0o600)
temporary.replace(path)
print('Created namespace-only controller credentials, valid for up to 24 hours.')
