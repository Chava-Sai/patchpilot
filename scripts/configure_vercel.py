"""Upload production-only configuration over CLI stdin, never process arguments."""
import argparse
import json
from pathlib import Path
import subprocess
root=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser();parser.add_argument('--scope',required=True);args=parser.parse_args()
config=json.loads((root/'.patchpilot/github-app.json').read_text())
values={'GITHUB_APP_ID':str(config['id']),'GITHUB_INSTALLATION_ID':str(config['installation_id']),'GITHUB_APP_PRIVATE_KEY':(root/'.patchpilot/github-app.pem').read_text(),'GITHUB_WEBHOOK_SECRET':config['webhook_secret'],'PATCHPILOT_REPOSITORY':config.get('repository',config['owner']['login']+'/patchpilot-sample'),'PATCHPILOT_ISSUE_AUTHOR':config.get('issue_author',config['owner']['login'])}
cli=root/'.patchpilot/tools/node_modules/.bin/vercel'
for name,value in values.items():
 result=subprocess.run([str(cli),'env','add',name,'--environment','production','--sensitive','--yes','--force','--scope',args.scope],cwd=root/'deploy/vercel',input=value,text=True,capture_output=True,timeout=60)
 if result.returncode:raise SystemExit('Failed to store '+name+'; secret output suppressed')
 print('Stored production secret: '+name,flush=True)
