"""Free macOS login service. The Mac must remain awake for repairs to run."""
import argparse
import json
import os
from pathlib import Path
import plistlib
import signal
import subprocess
import sys
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
LABEL='dev.patchpilot.worker'
PLIST=Path.home()/'Library/LaunchAgents'/f'{LABEL}.plist'
STATE=ROOT/'.patchpilot/service'


def command(*args,timeout=180):
    return subprocess.run(args,cwd=ROOT,capture_output=True,text=True,timeout=timeout,check=True)


def available(url):
    try:
        with urllib.request.urlopen(url,timeout=2) as response:return response.status==200
    except Exception:return False


def supervise():
    os.chdir(ROOT);STATE.mkdir(parents=True,exist_ok=True)
    os.umask(0o077)
    children=[];handles=[]
    def start(name,args,environment=None):
        log=STATE/(name+'.log')
        if log.exists() and log.stat().st_size>2_000_000:log.replace(log.with_suffix('.previous.log'))
        handle=log.open('a');handles.append(handle)
        child=subprocess.Popen(args,cwd=ROOT,stdout=handle,stderr=subprocess.STDOUT,env=environment)
        children.append(child);return child
    def stop(*_):
        for child in children:
            if child.poll() is None:child.terminate()
        for child in children:
            try:child.wait(timeout=10)
            except subprocess.TimeoutExpired:child.kill()
        raise SystemExit(0)
    signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
    try:
        try:command('docker','--context','colima-patchpilot','info',timeout=5)
        except Exception:command('colima','start','--profile','patchpilot')
        if not available('http://127.0.0.1:11434/api/tags'):
            start('ollama',['ollama','serve'],{**os.environ,'OLLAMA_NO_CLOUD':'1'})
        os.environ['PATCHPILOT_OTLP_ENDPOINT']='http://127.0.0.1:4318/v1/traces'
        command(sys.executable,'scripts/controller_identity.py')
        worker=start('worker',[sys.executable,'scripts/app_worker.py','--publish-drafts','--publish-checks'])
        if not available('http://127.0.0.1:8765/api/runtime'):
            start('dashboard',[sys.executable,'-c','from patchpilot.app_config import load_app_config;from patchpilot.server import serve;load_app_config();serve()'])
        renewed=time.monotonic()
        while True:
            if any(child.poll() is not None for child in children):raise RuntimeError('A service child exited; launchd will restart the service')
            if time.monotonic()-renewed>20*3600:
                # The owner supervisor renews credentials; the worker itself has no admin context.
                command(sys.executable,'scripts/controller_identity.py');renewed=time.monotonic()
            state={'supervisor_pid':os.getpid(),'worker_pid':worker.pid,'heartbeat_at':time.time(),
                   'model_available':available('http://127.0.0.1:11434/api/tags'),
                   'dashboard_available':available('http://127.0.0.1:8765/api/runtime'),
                   'hosting':'local Mac; unavailable during sleep, logout or disconnection'}
            health=STATE/'queue-health.json'
            if health.exists():
                try:state['github_queue']=json.loads(health.read_text())
                except (ValueError,OSError):state['github_queue']={'status':'health update unavailable'}
            (STATE/'status.json').write_text(json.dumps(state,indent=2))
            time.sleep(20)
    finally:
        for child in children:
            if child.poll() is None:child.terminate()
        for handle in handles:handle.close()


def main():
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['install','uninstall','status','run']);args=parser.parse_args()
    if args.action=='run':supervise();return
    domain=f'gui/{os.getuid()}'
    if args.action=='install':
        STATE.mkdir(parents=True,exist_ok=True);PLIST.parent.mkdir(parents=True,exist_ok=True)
        spec={'Label':LABEL,'ProgramArguments':[sys.executable,str(Path(__file__).resolve()),'run'],
              'WorkingDirectory':str(ROOT),'RunAtLoad':True,'KeepAlive':True,'ThrottleInterval':30,
              'EnvironmentVariables':{'PATH':'/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin'},
              'StandardOutPath':str(STATE/'supervisor.log'),'StandardErrorPath':str(STATE/'supervisor-error.log')}
        PLIST.write_bytes(plistlib.dumps(spec));PLIST.chmod(0o600)
        subprocess.run(['launchctl','bootout',domain,str(PLIST)],capture_output=True)
        command('launchctl','bootstrap',domain,str(PLIST),timeout=15)
        print('Installed login worker; the Mac must remain awake. Logs: .patchpilot/service/')
    elif args.action=='uninstall':
        subprocess.run(['launchctl','bootout',domain,str(PLIST)],capture_output=True)
        if PLIST.exists():PLIST.rename(PLIST.with_suffix('.disabled'))
        print('Disabled the PatchPilot login service.')
    else:
        path=STATE/'status.json'
        print(path.read_text() if path.exists() else 'Service has no heartbeat yet.')
        print('Freshness requirement: heartbeat less than 60 seconds old.')

if __name__=='__main__':main()
