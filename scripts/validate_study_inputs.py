"""Separate data-audit process. Never passes evaluator-only fields to inference."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import pyarrow.parquet as pq
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.research_evidence import validate_agent_records
parser=argparse.ArgumentParser();parser.add_argument('--study',required=True,type=Path);parser.add_argument('--evaluation',action='store_true');args=parser.parse_args()
manifest=json.loads((args.study/'manifest.json').read_text());data=Path('.patchpilot/research/swe-lite-test.parquet')
if hashlib.sha256(data.read_bytes()).hexdigest()!=manifest['parquet_sha256']:raise ValueError('Dataset checksum differs from frozen protocol')
rows={r['instance_id']:r for r in pq.read_table(data).to_pylist()}
inputs=json.loads((args.study/'agent-inputs.json').read_text())
validate_agent_records(inputs,manifest['instances'],rows)
report={'canonical_fields_match':True,'reference_or_test_fields_in_agent_input':False,'agent_input_sha256':hashlib.sha256((args.study/'agent-inputs.json').read_bytes()).hexdigest(),'manifest_sha256':hashlib.sha256((args.study/'manifest.json').read_bytes()).hexdigest(),'issues':len(inputs)}
if args.evaluation:
 path=Path('.patchpilot/research/evaluations')/args.study.name/'dataset.json'
 expected=[rows[item['instance_id']] for item in manifest['instances']]
 if json.loads(path.read_text())!=expected:raise ValueError('Evaluator records differ from pinned canonical dataset')
 report.update(evaluation_records_canonical=True,evaluation_dataset_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
destination='evaluation-input-audit.json' if args.evaluation else 'input-audit.json'
(args.study/destination).write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
