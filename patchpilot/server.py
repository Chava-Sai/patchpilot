"""Loopback-only workbench; not a production authentication boundary."""
import hashlib
from contextlib import contextmanager
import hmac
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import mimetypes
import os
from pathlib import Path
import sqlite3
import threading
import time
import queue
import uuid
from urllib.parse import urlsplit, unquote
from .cases import CASES
from .core import attempt
from .github import repair_issue, publish_draft, allowed_repository
from .runtime import runtime_status

ROOT = Path(__file__).resolve().parent.parent
DB = Path(os.environ.get('PATCHPILOT_DB', ROOT / '.patchpilot' / 'runs.sqlite3'))
LOCK = threading.Lock()
TOKEN = uuid.uuid4().hex
JOBS = queue.Queue(maxsize=8)

@contextmanager
def connect():
    DB.parent.mkdir(exist_ok=True)
    con = sqlite3.connect(DB)
    con.execute('CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, data TEXT NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS deliveries (id TEXT PRIMARY KEY, data TEXT NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS run_control (run_id TEXT PRIMARY KEY, cancel_requested INTEGER NOT NULL, requested_at REAL NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS recovery_audit (id TEXT PRIMARY KEY, data TEXT NOT NULL)')
    con.execute('CREATE TABLE IF NOT EXISTS issue_jobs (issue_key TEXT PRIMARY KEY, run_id TEXT NOT NULL)')
    try:
        with con:
            yield con
    finally:
        con.close()

def save(run):
    with connect() as con:
        con.execute('INSERT OR REPLACE INTO runs VALUES (?, ?)', (run['id'], json.dumps(run)))
    if run.get('status') not in ('queued','running'):
        from .telemetry import write_trace
        write_trace(run, DB.parent / 'traces')
        endpoint = os.environ.get('PATCHPILOT_OTLP_ENDPOINT')
        if endpoint:
            from .telemetry import send_trace
            try:send_trace(run, endpoint)
            except Exception:
                # Collector downtime must not lose or change repair evidence.
                pass

def submit(data, issue_key=None):
    if not isinstance(data, dict):
        raise ValueError('Expected a request object')
    if data.get('repository'):
        allowed_repository(data['repository'])
        number = data.get('issue_number')
        if type(number) is not int or number <= 0:
            raise ValueError('Issue number must be a positive integer')
        if data.get('strategy', 'ollama') != 'ollama':
            raise ValueError('GitHub issues require the AI container path')
    case_id = data.get('case_id', 'mean-empty')
    strategy = data.get('strategy', 'ollama')
    backend = data.get('backend', 'docker') if strategy == 'ollama' else 'fixture'
    if case_id not in CASES or strategy not in ('fixed', 'regression', 'noop', 'ollama'):
        raise ValueError('Invalid fixture or strategy')
    if strategy == 'ollama' and (backend not in ('docker','kubernetes') or not data.get('model')):
        raise ValueError('Choose a local model and container backend')
    identifier = uuid.uuid4().hex[:12]
    with LOCK:
        with connect() as con:
            if issue_key:
                old = con.execute('SELECT run_id FROM issue_jobs WHERE issue_key=?',(issue_key,)).fetchone()
                if old: return old[0]
            if JOBS.full():
                raise ValueError('Queue is full; wait for the current repairs')
            if issue_key:
                con.execute('INSERT INTO issue_jobs VALUES (?,?)',(issue_key,identifier))
            record = {'id':identifier,'case_id':case_id,'title':CASES[case_id]['title'], 'issue':CASES[case_id]['issue'], 'kind':'ai' if strategy=='ollama' else 'scripted_demo','strategy':strategy,'backend':backend,'model':data.get('model') if strategy=='ollama' else None, 'status':'queued','stage':'Waiting for the local worker','created_at':time.time(),'events':[],'patch':'','review':'pending','seconds':0,'api_cost_usd':0,'compute_cost_usd':None,'tokens':{}}
            con.execute('INSERT INTO runs VALUES (?,?)',(identifier,json.dumps(record)))
        JOBS.put_nowait((identifier, {**data,'case_id':case_id,'strategy':strategy,'backend':backend,'model':data.get('model') if strategy=='ollama' else None}))
    return identifier


def worker():
    while True:
        identifier, data = JOBS.get()
        try:
            from .control import requested
            cancellation = lambda: requested(identifier)
            if data.get('repository'):
                run = repair_issue(data['repository'], data['issue_number'], data['backend'], data['model'], on_update=save, run_id=identifier, should_cancel=cancellation)
            else:
                run = attempt(data['case_id'],data['strategy'],data['backend'],data.get('model'),on_update=save,run_id=identifier,should_cancel=cancellation)
            save(run)
        except Exception as error:
            with connect() as con:
                record = json.loads(con.execute('SELECT data FROM runs WHERE id=?',(identifier,)).fetchone()[0])
            record.update(status='execution_error', stage='Stopped', error=str(error)[:1500])
            save(record)
        finally:
            JOBS.task_done()


def webhook(body, signature, delivery, event, secret, allowed):
    if not secret:
        return 503, {'error': 'Webhook secret is not configured'}
    expected = 'sha256=' + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature or ''):
        return 401, {'error': 'Invalid signature'}
    if not delivery or len(delivery) > 128:
        return 400, {'error': 'Delivery ID required'}
    payload = json.loads(body)
    if event != 'issues' or payload.get('action') != 'opened':
        return 202, {'status': 'ignored'}
    repo = payload.get('repository', {}).get('full_name')
    if repo not in allowed:
        return 403, {'error': 'Repository is not allowlisted'}
    record = {'repository': repo, 'issue_number': payload.get('issue', {}).get('number'), 'status': 'awaiting_repository_adapter'}
    with connect() as con:
        cursor = con.execute('INSERT OR IGNORE INTO deliveries VALUES (?, ?)', (delivery, json.dumps(record)))
    if os.environ.get('PATCHPILOT_ENABLE_WEBHOOK_REPAIRS') == '1':
        # Semantic key prevents signed payload replays with changed delivery IDs.
        number = payload.get('issue', {}).get('number')
        if not isinstance(number, int) or number <= 0:
            raise ValueError('Invalid issue number')
        identifier = submit({'repository':repo,'issue_number':number,'strategy':'ollama','model':os.environ.get('PATCHPILOT_MODEL','qwen2.5-coder:3b'),'backend':os.environ.get('PATCHPILOT_BACKEND','kubernetes')},issue_key=f'{repo}#{number}')
        return 202, {'status':'queued','run_id':identifier,'repair_started':False}
    return 202, {'status': 'received' if cursor.rowcount else 'duplicate', 'repair_started': False}

class Handler(BaseHTTPRequestHandler):
    def respond(self, status, payload, content_type='application/json'):
        data = json.dumps(payload).encode() if content_type == 'application/json' else payload
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; style-src 'self'; script-src 'self'; frame-ancestors 'none'; base-uri 'none'")
        # A tab may leave during a slow runtime probe. Do not attempt to
        # send a second response on a socket the browser already closed.
        try:
            self.end_headers()
            self.wfile.write(data)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def local_host(self):
        # Reject DNS rebinding to the loopback service.
        host = self.headers.get('Host', '').split(':')[0]
        if host not in ('127.0.0.1', 'localhost'):
            self.respond(403, {'error': 'Loopback Host required'})
            return False
        return True

    def do_GET(self):
        if not self.local_host():
            return
        if self.path == '/api/runtime':
            return self.respond(200, runtime_status())
        if self.path == '/api/state':
            with connect() as con:
                runs = [json.loads(r[0]) for r in con.execute('SELECT data FROM runs ORDER BY rowid DESC LIMIT 100')]
            return self.respond(200, {'token': TOKEN, 'runs': runs, 'cases': [{'id': k, 'title': v['title'], 'issue': v['issue']} for k, v in CASES.items()]})
        # Serve only the compiled UI and its public assets. Never resolve workspace files.
        ui = ROOT / 'web' / 'dist'
        route = unquote(urlsplit(self.path).path)
        if ui.exists() and (route == '/' or route.startswith(('/assets/','/fonts/','/images/','/taste/')) or route in ('/evidence.json','/favicon.svg','/project-guide.html','/project-status.html','/testing-guide.html','/research-report.html','/project-docs.css','/social-card.png')):
            target = (ui / ('index.html' if route == '/' else route.lstrip('/'))).resolve()
            if target.is_relative_to(ui.resolve()) and target.is_file():
                mime = mimetypes.guess_type(target.name)[0] or 'application/octet-stream'
                return self.respond(200, target.read_bytes(), mime + '; charset=utf-8' if mime.startswith(('text/','application/json')) else mime)
            return self.respond(404, {'error':'Asset not found'})
        paths = {'/favicon.svg': ('favicon.svg', 'image/svg+xml'), '/': ('index.html', 'text/html; charset=utf-8'), '/app.js': ('app.js', 'text/javascript'), '/style.css': ('style.css', 'text/css')}
        if self.path in paths:
            name, mime = paths[self.path]
            return self.respond(200, (ROOT / 'web' / name).read_bytes(), mime)
        self.respond(404, {'error': 'Not found'})

    def do_POST(self):
        if not self.local_host():
            return
        try:
            size = int(self.headers.get('Content-Length', 0))
            if not 0 < size <= 256000:
                return self.respond(413, {'error': 'Body must be between 1 and 256000 bytes'})
            body = self.rfile.read(size)
            if self.path == '/webhooks/github':
                status, payload = webhook(body, self.headers.get('X-Hub-Signature-256'), self.headers.get('X-GitHub-Delivery'), self.headers.get('X-GitHub-Event'), os.environ.get('GITHUB_WEBHOOK_SECRET', ''), os.environ.get('PATCHPILOT_REPOSITORIES', '').split(','))
                return self.respond(status, payload)
            if not hmac.compare_digest(self.headers.get('X-PatchPilot-Token', ''), TOKEN):
                return self.respond(403, {'error': 'Invalid local session token'})
            data = json.loads(body)
            if self.path == '/api/cancel':
                from .control import cancel
                return self.respond(202, cancel(data.get('id')))
            if self.path == '/api/attempt':
                identifier = submit(data)
                return self.respond(202, {'id':identifier,'status':'queued'})
            if self.path == '/api/publish':
                with LOCK:
                    with connect() as con:
                        row = con.execute('SELECT data FROM runs WHERE id=?',(data.get('id'),)).fetchone()
                    if not row: return self.respond(404, {'error':'Attempt not found'})
                    run = publish_draft(json.loads(row[0]))
                    save(run)
                return self.respond(200, run)
            if self.path == '/api/review':
                if data.get('review') not in ('accepted', 'rejected'):
                    return self.respond(400, {'error': 'Invalid decision'})
                with connect() as con:
                    row = con.execute('SELECT data FROM runs WHERE id=?', (data.get('id'),)).fetchone()
                    if not row:
                        return self.respond(404, {'error': 'Attempt not found'})
                    run = json.loads(row[0])
                    if run['status'] != 'ready_for_review':
                        return self.respond(409, {'error': 'Verification must pass before review'})
                    run['review'] = data['review']
                    con.execute('UPDATE runs SET data=? WHERE id=?', (json.dumps(run), run['id']))
                return self.respond(200, run)
            self.respond(404, {'error': 'Not found'})
        except (ValueError, TypeError, KeyError, AttributeError) as error:
            self.respond(400, {'error': str(error)[:500] or 'Invalid request'})
        except Exception:
            self.respond(502, {'error': 'An integration failed. Check the local server logs and try again.'})


def serve(port=8765):
    # Do not silently re-spend work after a process restart.
    with connect() as con:
        for identifier, raw in con.execute('SELECT id,data FROM runs').fetchall():
            record = json.loads(raw)
            if record.get('status') in ('queued','running') and record.get('worker_kind') != 'app':
                record.update(status='interrupted',stage='Interrupted by server restart',error='Restart the attempt explicitly.')
                con.execute('UPDATE runs SET data=? WHERE id=?',(json.dumps(record),identifier))
    threading.Thread(target=worker,daemon=True).start()
    print(f'PatchPilot: http://127.0.0.1:{port}', flush=True)
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()
