"""Run each official evaluator stage once and retain its exact invocation."""
import argparse
import difflib
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.repository_agent import read_sources
from patchpilot.research_evidence import seal_predictions


def evaluate(study, round_number, stages):
    manifest=json.loads((study/'manifest.json').read_text())
    dataset=Path('.patchpilot/research/evaluations')/study.name/'dataset.json'
    if not dataset.exists():raise ValueError('Missing private evaluator dataset')
    subprocess.run(['.patchpilot/research/venv/bin/python','scripts/validate_study_inputs.py',
                    '--study',str(study),'--evaluation'],check=True)
    if 'model' in stages and not (study/'predictions.jsonl').exists():raise ValueError('Generation must finish and seal predictions first')
    if 'model' in stages:seal_predictions(study)
    baseline=study/'baseline.jsonl'
    if 'baseline' in stages and not baseline.exists():
        predictions=[]
        for item in json.loads((study/'agent-inputs.json').read_text()):
            sources=read_sources(Path('.patchpilot/research/repos')/item['repo'].replace('/','__'),item['base_commit'])
            path=sorted(sources)[0];source=sources[path]
            modified='# PatchPilot unchanged-behavior evaluator control.\n'+source
            patch=''.join(difflib.unified_diff(source.splitlines(True),modified.splitlines(True),fromfile='a/'+path,tofile='b/'+path))
            predictions.append({'instance_id':item['instance_id'],'model_name_or_path':f'unchanged-baseline-v{round_number}','model_patch':patch})
        with baseline.open('x') as handle:handle.write(''.join(json.dumps(p)+'\n' for p in predictions))
    mapping={
        'reference':('gold',f'patchpilot-repository-v{round_number}-positive-control','gold'),
        'model':(str(study/'predictions.jsonl'),f'patchpilot-repository-v{round_number}-model',manifest['prediction_label']),
        'baseline':(str(baseline),f'patchpilot-repository-v{round_number}-baseline',f'unchanged-baseline-v{round_number}'),
    }
    for stage in stages:
        prediction_path,run_id,label=mapping[stage]
        output=study/f'evaluation-{stage}.json'
        aggregate=Path(f'{label}.{run_id}.json')
        if aggregate.exists() or output.exists():raise ValueError(f'Stage already started or evaluated: {stage}; retain evidence and use a new run for any diagnostic repeat')
        command=[str(Path('.patchpilot/research/venv/bin/python')),'-m','swebench.harness.run_evaluation',
                 '--dataset_name',str(dataset),'--predictions_path',prediction_path,'--max_workers','1','--namespace','',
                 '--timeout',str(manifest['evaluation_timeout_seconds']),'--cache_level','instance','--run_id',run_id]
        dataset_digest=hashlib.sha256(dataset.read_bytes()).hexdigest()
        record={'command':command,'started_at':time.time(),'stage':stage,'cache_scope':'instance images only; each stage creates new containers','evaluation_dataset_sha256':dataset_digest}
        with output.open('x') as handle:handle.write(json.dumps(record,indent=2)+'\n')
        started=time.monotonic()
        result=subprocess.run(command,env={**os.environ,'DOCKER_HOST':os.environ.get('DOCKER_HOST','unix:///Users/sai/.colima/patchpilot/docker.sock')})
        record.update(returncode=result.returncode,seconds=round(time.monotonic()-started,3),aggregate_report=str(aggregate))
        output.write_text(json.dumps(record,indent=2)+'\n')
        if result.returncode:raise RuntimeError(f'Evaluator stage {stage} failed; preserve its evidence')
        try:
            if hashlib.sha256(dataset.read_bytes()).hexdigest()!=dataset_digest:raise ValueError('Evaluator input changed during grading')
            if stage=='model':seal_predictions(study)
        except Exception as error:
            record['integrity_error']=str(error);output.write_text(json.dumps(record,indent=2)+'\n');raise
        record['inputs_unchanged_after_grading']=True
        output.write_text(json.dumps(record,indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--study',type=Path,required=True);parser.add_argument('--round',type=int,required=True)
    parser.add_argument('--stage',choices=['all','reference','model','baseline'],default='all')
    args=parser.parse_args();evaluate(args.study,args.round,['reference','model','baseline'] if args.stage=='all' else [args.stage])
