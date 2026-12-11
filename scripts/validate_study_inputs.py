"""Separate data-audit process. Never passes evaluator-only fields to inference."""
import argparse
import hashlib
import json
from pathlib import Path
import pyarrow.parquet as pq
parser=argparse.ArgumentParser();parser.add_argument('--study',required=True,type=Path);args=parser.parse_args()
manifest=json.loads((args.study/'manifest.json').read_text());data=Path('.patchpilot/research/swe-lite-test.parquet')
assert hashlib.sha256(data.read_bytes()).hexdigest()==manifest['parquet_sha256']
rows={r['instance_id']:r for r in pq.read_table(data).to_pylist()}
inputs=json.loads((args.study/'agent-inputs.json').read_text())
assert [r['instance_id'] for r in inputs]==[r['instance_id'] for r in manifest['instances']]
for item in inputs:
 assert set(item)=={'instance_id','repo','base_commit','problem_statement'}
 assert item=={k:rows[item['instance_id']][k] for k in item}
report={'canonical_fields_match':True,'reference_or_test_fields_in_agent_input':False,'agent_input_sha256':hashlib.sha256((args.study/'agent-inputs.json').read_bytes()).hexdigest(),'manifest_sha256':hashlib.sha256((args.study/'manifest.json').read_bytes()).hexdigest(),'issues':len(inputs)}
(args.study/'input-audit.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
