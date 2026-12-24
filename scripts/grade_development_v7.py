from pathlib import Path
import sys,json
sys.path.insert(0,str(Path.cwd()))
from scripts.grade_adaptive import grade,make_offline_spec
from scripts.verify_adaptive import write
from patchpilot.research_evidence import digest
from concurrent.futures import ThreadPoolExecutor

def run(name):
 p=Path('reports')/name
 dataset=json.loads(Path('.patchpilot/research/evaluations/adaptive-v6-2026-12-23/dataset.json').read_text())
 rows={r['instance_id']:r for r in dataset};folder=p/'grades';folder.mkdir()
 logs=Path('.patchpilot/research/evaluations')/name;logs.mkdir(parents=True)
 write(p/'generation-seal.json',{f.name:digest(f) for f in p.glob('sympy*') if f.is_file()})
 tasks=[]
 for r in json.loads((p/'agent-inputs.json').read_text()):
  key=r['instance_id'];row=rows[key];record=json.loads((p/(key+'.json')).read_text())
  for c in record['candidates']:
   path=p/(key+f'.attempt-{c["attempt"]}.patch')
   if path.stat().st_size:tasks.append((folder,logs,row,make_offline_spec(row),f'attempt-{c["attempt"]}',path.read_text(),180))
 with ThreadPoolExecutor(2) as pool:list(pool.map(grade,tasks))
for name in sys.argv[1:]:run(name)
