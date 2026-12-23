"""Post-seal evaluation. Canonical tests never return to repair generation."""
import argparse,json,time
from importlib.metadata import version
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import sys
import pyarrow.parquet as pq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from scripts.run_v7 import check,artifacts
from scripts.grade_adaptive import make_offline_spec,grade
from patchpilot.research_evidence import digest,validate_agent_records
from scripts.verify_adaptive import write


def evaluate(study):
    manifest=check(study)
    if manifest['harness']!='swebench=='+version('swebench'):raise ValueError('Harness drift')
    seal=json.loads((study/'seal.json').read_text())
    if seal['files']!=artifacts(study):raise ValueError('Evidence drift')
    if digest('.patchpilot/research/swe-lite-test.parquet')!=manifest['parquet_sha256']:raise ValueError('Data drift')
    rows={r['instance_id']:r for r in pq.read_table('.patchpilot/research/swe-lite-test.parquet').to_pylist()}
    validate_agent_records(json.loads((study/'agent-inputs.json').read_text()),manifest['instances'],rows)
    folder=study/'grades';folder.mkdir()
    private=Path('.patchpilot/research/evaluations')/study.name;private.mkdir(parents=True)
    tasks=[]
    for item in manifest['instances']:
        key=item['instance_id'];row=rows[key];spec=make_offline_spec(row)
        variants=[('base',''),('reference',row['patch'])]
        record=json.loads((study/(key+'.json')).read_text())
        for c in record['candidates']:
            path=study/(key+f'.attempt-{c["attempt"]}.patch')
            if path.stat().st_size:variants.append((f'attempt-{c["attempt"]}',path.read_text()))
        tasks.extend((folder,private,row,spec,label,patch,180) for label,patch in variants)
    write(folder/'environment.json',dict(started_at=time.time(),seal_sha256=digest(study/'seal.json'),
        jobs=len(tasks),workers=2,image=manifest['image_id'],evaluator_sha256=digest(__file__)))
    with ThreadPoolExecutor(2) as pool:list(pool.map(grade,tasks))
    if seal['files']!=artifacts(study):raise ValueError('Evidence changed during grading')
    write(study/'grades-seal.json',dict(files={p.name:digest(p) for p in sorted(folder.glob('*.json'))}))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--study',type=Path,required=True)
    evaluate(parser.parse_args().study)
