"""Replay a locally signed sample issue through the real HTTP queue and worker.

Requires the explicit GitHub repository allowlist and local/App authentication.
This does not prove delivery from GitHub's servers or create a pull request.
"""
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import sys
import threading
import time
import urllib.request
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot import server

repository = 'Chava-Sai/patchpilot-sample'
secret = secrets.token_hex(32)
os.environ['GITHUB_WEBHOOK_SECRET'] = secret
os.environ['PATCHPILOT_ENABLE_WEBHOOK_REPAIRS'] = '1'
server.DB = Path('.patchpilot/webhook-check.sqlite3')
threading.Thread(target=server.worker, daemon=True).start()
http = server.ThreadingHTTPServer(('127.0.0.1', 0), server.Handler)
threading.Thread(target=http.serve_forever, daemon=True).start()
body = json.dumps({'action':'opened','repository':{'full_name':repository},'issue':{'number':1}}).encode()
signature = 'sha256=' + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
responses=[]
try:
    for delivery in ['local-replay-one','local-replay-two']:
        request=urllib.request.Request(f'http://127.0.0.1:{http.server_port}/webhooks/github', data=body, headers={'X-Hub-Signature-256':signature,'X-GitHub-Event':'issues','X-GitHub-Delivery':delivery})
        with urllib.request.urlopen(request) as response: responses.append(json.load(response))
    assert responses[0]['run_id'] == responses[1]['run_id'], 'Semantic duplicate queued twice'
    deadline=time.monotonic()+240
    while time.monotonic()<deadline:
        with server.connect() as con:
            run=json.loads(con.execute('SELECT data FROM runs WHERE id=?',(responses[0]['run_id'],)).fetchone()[0])
        if run['status'] not in ('queued','running'): break
        time.sleep(.5)
    else: raise TimeoutError('Repair did not finish')
    Path('reports/webhook-replay.json').write_text(json.dumps({'scope':'Local signed HTTP replay, not external GitHub delivery','responses':responses,'run':run},indent=2))
    print(json.dumps({'status':run['status'],'seconds':run['seconds'],'semantic_deduplication':True}))
    assert run['status']=='ready_for_review', run.get('error',run['status'])
finally:
    http.shutdown();http.server_close()
