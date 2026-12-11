"""Package only the compiled frontend; credentials and local records stay private."""
import json
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'web/dist'
target = ROOT / 'deploy/vercel/public'
if not (source / 'index.html').is_file():
    raise SystemExit('Run npm run build before packaging the public site.')
evidence = json.loads((source / 'evidence.json').read_text())
if 'token' in evidence or any(run.get('repository') for run in evidence['runs']):
    raise SystemExit('Public evidence must not contain session tokens or private repositories.')
if target.exists():
    shutil.rmtree(target)
shutil.copytree(source, target)
print('Packaged the compiled UI and curated evidence only.')
