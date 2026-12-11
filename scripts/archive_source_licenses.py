"""Retain upstream notices for source excerpts used in repository-repair reports."""
import argparse
import json
from pathlib import Path
import subprocess
parser=argparse.ArgumentParser();parser.add_argument('--study',required=True,type=Path);args=parser.parse_args()
inputs=json.loads((args.study/'agent-inputs.json').read_text());destination=args.study/'upstream-licenses';destination.mkdir(exist_ok=True)
for item in inputs:
 repo=item['repo'];directory=Path('.patchpilot/research/repos')/repo.replace('/','__')
 if not directory.exists():continue
 paths=subprocess.check_output(['git','--git-dir',str(directory),'ls-tree','--name-only',item['base_commit']],text=True).splitlines()
 license_path=next((p for p in paths if p.lower() in ('license','license.txt','license.rst','copying')),None)
 if not license_path:continue
 content=subprocess.check_output(['git','--git-dir',str(directory),'show',item['base_commit']+':'+license_path],text=True)
 output=destination/(repo.replace('/','__')+'.txt')
 output.write_text('Source: https://github.com/'+repo+'/blob/'+item['base_commit']+'/'+license_path+'\n\n'+content)
