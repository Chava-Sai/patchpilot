from pathlib import Path
import sys,json
sys.path.insert(0,str(Path.cwd()))
from patchpilot import repair_v7
from patchpilot.research_evidence import digest
p=Path('reports/development-v7c-2026-12-23');p.mkdir();(p/'policy.py').write_text(Path('patchpilot/repair_v7.py').read_text())
items=json.loads(Path('reports/development-v7b-2026-12-23/agent-inputs.json').read_text())
(p/'agent-inputs.json').write_text(json.dumps(items,indent=2)+'\n')
(p/'configuration.json').write_text(json.dumps(dict(scope='Exposed development with same exposed cases, structured output and original test examples, non-thinking coder',model='qwen2.5-coder:7b',code_sha256=digest('patchpilot/repair_v7.py')),indent=2)+'\n')
original=repair_v7.tracked_chat
def coder_chat(*args,**kw):
 kw['think']=False
 return original(*args,**kw)
repair_v7.tracked_chat=coder_chat
for item in items:repair_v7.run_issue(item,'qwen2.5-coder:7b',p)
