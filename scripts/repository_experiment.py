"""Run a predeclared repository repair policy; evaluator data is never an input."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
import time
import urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.repository_agent import read_sources,generate_patch


def token_usage(calls):
    complete=all(type(call.get(key)) is int and call[key]>=0 for call in calls for key in ('input_tokens','output_tokens'))
    observed={key:sum(call[key] for call in calls if type(call.get(key)) is int and call[key]>=0)
              for key in ('input_tokens','output_tokens')}
    return {'model_calls':len(calls),'token_usage_complete':complete,
            'observed_input_tokens':observed['input_tokens'],'observed_output_tokens':observed['output_tokens'],
            'input_tokens':observed['input_tokens'] if complete else None,
            'output_tokens':observed['output_tokens'] if complete else None}


def run(output):
    manifest_path=output/'manifest.json';manifest=json.loads(manifest_path.read_text())
    if (output/'predictions.jsonl').exists() or (output/'generation-provenance.json').exists():raise ValueError('Run already started; preserve partial evidence and declare a new run')
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags') as response:models=json.load(response)['models']
    model=next(m for m in models if m['name']==manifest['model'])
    if model.get('remote_host') or model.get('remote_model'):raise ValueError('Only installed local models are allowed')
    if model['digest']!=manifest['model_digest']:raise ValueError('Installed model differs from frozen digest')
    input_bytes=(output/'agent-inputs.json').read_bytes();input_digest=hashlib.sha256(input_bytes).hexdigest()
    if manifest.get('agent_input_sha256') and input_digest!=manifest['agent_input_sha256']:raise ValueError('Agent input differs from frozen digest')
    items=json.loads(input_bytes)
    for item in items:
        if set(item)!={'instance_id','repo','base_commit','problem_statement'}:raise ValueError('Unexpected agent input fields')
        if not re.fullmatch(r'[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+',item['repo']) or any(p in ('.','..') for p in item['repo'].split('/')):raise ValueError('Invalid repository name')
        if not re.fullmatch(r'[0-9a-f]{40}',item['base_commit']):raise ValueError('Expected pinned Git commit')
        if not re.fullmatch(r'[A-Za-z0-9_-]+',item['instance_id']):raise ValueError('Invalid instance ID')
    provenance={'agent_input_sha256':input_digest,'model_digest':model['digest'],'manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        'agent_sha256':hashlib.sha256((Path(__file__).resolve().parents[1]/'patchpilot/repository_agent.py').read_bytes()).hexdigest(),'started_at':time.time()}
    if manifest.get('agent_sha256') and manifest['agent_sha256']!=provenance['agent_sha256']:raise ValueError('Policy code differs from frozen protocol')
    runner_digest=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if manifest.get('runner_sha256') and manifest['runner_sha256']!=runner_digest:raise ValueError('Runner differs from frozen protocol')
    policy = generate_patch
    if manifest.get('policy') == 'adaptive-v6':
        from patchpilot.adaptive import generate_patch as policy
        for name in ('adaptive', 'verification'):
            path = Path(__file__).resolve().parents[1]/'patchpilot'/(name+'.py')
            provenance[name+'_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
            if provenance[name+'_sha256'] != manifest[name+'_sha256']:
                raise ValueError('Changed '+name+' policy')
    provenance['runner_sha256']=runner_digest
    with (output/'generation-provenance.json').open('x') as handle:handle.write(json.dumps(provenance,indent=2)+'\n')
    predictions=[];records=[]
    for item in items:
        started=time.monotonic();record={'instance_id':item['instance_id'],'started_at':time.time(),'api_cost_usd':0,'compute_cost_usd':None}
        patch=''
        try:
            directory=Path('.patchpilot/research/repos')/item['repo'].replace('/','__');directory.parent.mkdir(parents=True,exist_ok=True)
            if not directory.exists():subprocess.run(['git','init','--bare',str(directory)],capture_output=True,check=True)
            result=subprocess.run(['git','--git-dir',str(directory),'cat-file','-e',item['base_commit']],capture_output=True)
            if result.returncode:subprocess.run(['git','--git-dir',str(directory),'fetch','--depth=1','https://github.com/'+item['repo']+'.git',item['base_commit']],capture_output=True,check=True,timeout=120)
            sources=read_sources(directory,item['base_commit'])
            patch,metadata=policy(item,sources,manifest['model'],manifest['options'],max_calls=manifest['max_model_calls'],output=output/(item['instance_id']+'.agent.json'))
            record.update(status='patch_generated' if patch else 'edit_error' if metadata['validation_error'] else 'abstained',
                          validation_error=metadata['validation_error'],changed_files=metadata['changed_files'],
                          **token_usage(metadata['calls']))
        except Exception as error:
            record.update(status='generation_error',error=type(error).__name__+': '+str(error)[:500])
            journal=output/(item['instance_id']+'.agent.json')
            if journal.exists():
                try:record.update(token_usage(json.loads(journal.read_text()).get('calls',[])))
                except (ValueError,TypeError):record.update(token_usage_complete=False)
        record['seconds']=round(time.monotonic()-started,3);records.append(record)
        predictions.append({'instance_id':item['instance_id'],'model_name_or_path':manifest['prediction_label'],'model_patch':patch})
        (output/'generation.json').write_text(json.dumps(records,indent=2)+'\n')
        (output/(item['instance_id']+'.patch')).write_text(patch)
        print(item['instance_id'],record['status'],record['seconds'],flush=True)
    (output/'predictions.jsonl').write_text(''.join(json.dumps(p)+'\n' for p in predictions))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);args=parser.parse_args();run(args.output)
