"""Local manifest registration callback. Never serves keys or logs query strings."""
import argparse
import html
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
from pathlib import Path
import secrets
import sys
from urllib.parse import urlparse, parse_qs
import urllib.request
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from patchpilot.app_config import CONFIG

parser=argparse.ArgumentParser();parser.add_argument('origin');parser.add_argument('--owner',required=True);parser.add_argument('--name',default='PatchPilot repair');args=parser.parse_args()
if not re.fullmatch(r'[A-Za-z0-9-]+',args.owner):raise SystemExit('Invalid GitHub owner')
repository=html.escape(args.owner+'/patchpilot-sample')
if not args.origin.startswith('https://') or not args.origin.endswith('.vercel.app'):
    raise SystemExit('Expected a Vercel HTTPS origin')
state=secrets.token_urlsafe(32)
manifest={'name':args.name,'url':args.origin,'description':'Controlled local AI repair with isolated verification and human-reviewed draft patches. No automatic merge.',
    'hook_attributes':{'url':args.origin+'/api/webhook','active':True},
    'redirect_url':'http://127.0.0.1:8768/callback',
    'setup_url':'http://127.0.0.1:8768/installed?state='+state,
    'public':False,'default_events':['issues'],
    'default_permissions':{'contents':'write','issues':'write','pull_requests':'write','checks':'write'},'request_oauth_on_install':False}

def private_write(path,content):
    path.parent.mkdir(parents=True,exist_ok=True)
    fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w') as f:f.write(content)
    path.chmod(0o600)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def respond(self,status,content):
        data=content.encode();self.send_response(status)
        self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Cache-Control','no-store')
        self.send_header('Content-Security-Policy',"default-src 'none'; form-action https://github.com; frame-ancestors 'none'; base-uri 'none'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        if self.headers.get('Host') not in ('127.0.0.1:8768','localhost:8768'):
            return self.respond(403,'Loopback only')
        parsed=urlparse(self.path);query=parse_qs(parsed.query)
        if parsed.path=='/':
            if CONFIG.exists():
                data=json.loads(CONFIG.read_text())
                return self.respond(200,'<h1>App registered</h1><p>Install only on '+repository+'.</p><a href="'+html.escape(data['html_url'])+'/installations/new">Install private App</a>')
            return self.respond(200,'<h1>Register private PatchPilot App</h1><p>Owner: '+html.escape(args.owner)+'. Select only patchpilot-sample when installing.</p><p>Permissions: Contents write for patch branches; Issues write for the durable queue; Pull requests write for drafts; Checks write for verification summaries. No administration permission. No auto-merge.</p><form method="post" action="https://github.com/settings/apps/new?state='+state+'"><input type="hidden" name="manifest" value="'+html.escape(json.dumps(manifest),quote=True)+'"><button>Review registration on GitHub</button></form>')
        if parsed.path not in ('/callback','/installed') or not secrets.compare_digest(query.get('state',[''])[0],state):
            return self.respond(403,'Invalid registration state')
        if parsed.path=='/callback':
            if CONFIG.exists():return self.respond(409,'Already registered; open the setup homepage')
            code=query.get('code',[''])[0]
            if not code.isalnum() or len(code)>200:return self.respond(400,'Invalid conversion code')
            try:
                req=urllib.request.Request('https://api.github.com/app-manifests/'+code+'/conversions',data=b'{}',headers={'Accept':'application/vnd.github+json','User-Agent':'PatchPilot'})
                with urllib.request.urlopen(req,timeout=30) as r:data=json.load(r)
                private_write(CONFIG.with_suffix('.pem'),data.pop('pem'))
                # OAuth client secrets are not used by this application.
                data.pop('client_secret',None)
                private_write(CONFIG,json.dumps(data))
                return self.respond(200,'<h1>App registered</h1><p>Keys stored locally with owner-only access. Install on the sample repository only.</p><a href="'+html.escape(data['html_url'])+'/installations/new">Install private App</a>')
            except Exception:return self.respond(502,'Registration conversion failed; no secrets were displayed. Retry setup.')
        identifier=query.get('installation_id',[''])[0]
        if not identifier.isdigit() or not CONFIG.exists():return self.respond(400,'Missing installation')
        data=json.loads(CONFIG.read_text());data['installation_id']=int(identifier);private_write(CONFIG,json.dumps(data))
        self.respond(200,'<h1>Installation received</h1><p>Return to the chat. PatchPilot will verify repository scope before activating repairs.</p>')

print('App registration: http://127.0.0.1:8768/',flush=True)
ThreadingHTTPServer(('127.0.0.1',8768),Handler).serve_forever()
