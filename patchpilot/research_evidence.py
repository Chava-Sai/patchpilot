"""Bind evaluated candidates to the original generation evidence."""
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def validate_agent_records(inputs, instances, canonical):
    if [item['instance_id'] for item in inputs]!=[item['instance_id'] for item in instances]:
        raise ValueError('Agent issue IDs or order differ from frozen cohort')
    for item in inputs:
        if set(item)!={'instance_id','repo','base_commit','problem_statement'}:
            raise ValueError('Unexpected agent input fields')
        if item!={key:canonical[item['instance_id']][key] for key in item}:
            raise ValueError('Agent input differs from pinned canonical fields')


def seal_predictions(study):
    study=Path(study)
    manifest=json.loads((study/'manifest.json').read_text())
    provenance=json.loads((study/'generation-provenance.json').read_text())
    if provenance['manifest_sha256']!=digest(study/'manifest.json'):
        raise ValueError('Manifest changed after generation began')
    for field in ('model_digest','agent_sha256','runner_sha256'):
        if manifest.get(field) and provenance.get(field)!=manifest[field]:
            raise ValueError('Generation provenance differs from frozen '+field)
    input_digest=digest(study/'agent-inputs.json')
    if provenance.get('agent_input_sha256') and provenance['agent_input_sha256']!=input_digest:
        raise ValueError('Agent inputs changed after generation began')
    if manifest.get('agent_input_sha256') and manifest['agent_input_sha256']!=input_digest:
        raise ValueError('Agent inputs differ from frozen digest')
    predictions=[json.loads(line) for line in (study/'predictions.jsonl').read_text().splitlines()]
    expected=[item['instance_id'] for item in manifest['instances']]
    if len(set(expected))!=len(expected):raise ValueError('Duplicate frozen issue IDs')
    if [item.get('instance_id') for item in predictions]!=expected:
        raise ValueError('Prediction IDs or order differ from frozen issues')
    patches={}
    for item in predictions:
        if set(item)!={'instance_id','model_name_or_path','model_patch'}:
            raise ValueError('Unexpected prediction fields')
        if item['model_name_or_path']!=manifest['prediction_label'] or not isinstance(item['model_patch'],str):
            raise ValueError('Prediction label or patch type differs from frozen protocol')
        # Never use an untrusted ID as a path without checking it against the frozen list.
        if not item['instance_id'] or any(c not in 'abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-' for c in item['instance_id']):
            raise ValueError('Unsafe issue ID')
        patch_path=study/(item['instance_id']+'.patch')
        if patch_path.read_text()!=item['model_patch']:
            raise ValueError('Patch artifact differs from sealed prediction')
        patches[item['instance_id']]=hashlib.sha256(item['model_patch'].encode()).hexdigest()
    seal={'manifest_sha256':digest(study/'manifest.json'),'agent_input_sha256':input_digest,
          'generation_provenance_sha256':digest(study/'generation-provenance.json'),
          'predictions_sha256':digest(study/'predictions.jsonl'),'patch_sha256':patches,
          'generation_sha256':digest(study/'generation.json'),
          'agent_journal_sha256':{item:digest(study/(item+'.agent.json')) for item in expected
                                 if (study/(item+'.agent.json')).exists()}}
    destination=study/'candidate-seal.json'
    if destination.exists():
        if json.loads(destination.read_text())!=seal:raise ValueError('Evaluated candidates changed after sealing')
    else:
        with destination.open('x') as handle:handle.write(json.dumps(seal,indent=2)+'\n')
    return seal
