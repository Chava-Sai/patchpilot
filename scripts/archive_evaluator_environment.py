"""Capture the retained evaluator image and installed packages after grading."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

parser=argparse.ArgumentParser();parser.add_argument('--study',required=True,type=Path);args=parser.parse_args()
manifest=json.loads((args.study/'manifest.json').read_text())
env={**os.environ,'DOCKER_HOST':os.environ.get('DOCKER_HOST','unix:///Users/sai/.colima/patchpilot/docker.sock')}
directory=args.study/'evaluator-environments';directory.mkdir(exist_ok=True);records=[]
for item in manifest['instances']:
    tag='sweb.eval.arm64.'+item['instance_id']+':latest'
    info=json.loads(subprocess.check_output(['docker','image','inspect',tag],env=env,text=True))[0]
    command='source /opt/miniconda3/bin/activate && conda activate testbed && printf "SOURCE_COMMIT=" && git rev-parse HEAD && python --version && python -m pip freeze'
    installed=subprocess.check_output(['docker','run','--rm','--network','none','--read-only','--cap-drop','ALL','--security-opt','no-new-privileges','--pids-limit','64','--memory','512m','--cpus','1','--tmpfs','/tmp:rw,noexec,nosuid,size=16m','--env','PYTHONDONTWRITEBYTECODE=1',info['Id'],'/bin/bash','-c',command],env=env,text=True,timeout=45)
    if 'SOURCE_COMMIT='+item['base_commit'] not in installed:raise ValueError('Image source commit differs from frozen instance')
    output=directory/(item['instance_id']+'.txt');output.write_text(installed)
    records.append({'instance_id':item['instance_id'],'base_commit':item['base_commit'],'image_tag':tag,'image_id':info['Id'],'architecture':info['Architecture'],'os':info['Os'],'created':info['Created'],'installed_environment_sha256':hashlib.sha256(output.read_bytes()).hexdigest()})
report={'captured_at':time.time(),'scope':'Post-evaluation retained instance images, not pre-registered image digests. V3 reference images were removed and rebuilt for model grading; V4 uses the same cached instance images across reference/model/baseline. Each stage uses new containers.','images':records}
(args.study/'container-images.json').write_text(json.dumps(report,indent=2)+'\n')
print('Archived '+str(len(records))+' image IDs, exact source commits and installed package lists')
