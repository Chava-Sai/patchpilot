import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.repair_v7 import run_issue
from patchpilot.research_evidence import digest
p=Path('reports/development-v7b-2026-12-23');p.mkdir()
items=json.loads(Path('reports/adaptive-v6-2026-12-23/agent-inputs.json').read_text())
selected=[i for i in items if i['instance_id'].endswith(('21614','24909','22840'))]
(p/'agent-inputs.json').write_text(json.dumps(selected,indent=2)+'\n')
(p/'configuration.json').write_text(json.dumps({'scope':'Exposed development','code_sha256':digest('patchpilot/repair_v7.py'),'model':'qwen3.5:9b'},indent=2)+'\n')
for item in selected:run_issue(item,'qwen3.5:9b',p)
