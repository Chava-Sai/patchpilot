"""Outbound-only worker. No credentials or arbitrary code enter public endpoints."""
import argparse
import fcntl
import json
import os
from pathlib import Path
import sys
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from patchpilot.app_config import load_app_config
from patchpilot.worker import cycle, recover, configure
from patchpilot.control import cancel
from patchpilot.server import connect


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--once',action='store_true');parser.add_argument('--publish-drafts',action='store_true')
    parser.add_argument('--publish-checks',action='store_true');parser.add_argument('--recover',type=int)
    parser.add_argument('--reason');parser.add_argument('--cancel');parser.add_argument('--status',action='store_true')
    args=parser.parse_args();load_app_config();configure()
    if args.cancel:print(json.dumps(cancel(args.cancel)));return
    if args.status:
        with connect() as con:
            runs=[json.loads(r[0]) for r in con.execute('SELECT data FROM runs')]
        print(json.dumps([{k:r.get(k) for k in ('id','status','worker_kind','heartbeat_at','issue_number','completion_seconds')} for r in runs if r.get('worker_kind')=='app'],indent=2));return
    identity=Path('.patchpilot/controller.kubeconfig').resolve()
    if not identity.exists():raise SystemExit('Run python3 scripts/controller_identity.py first')
    os.environ['KUBECONFIG']=str(identity);os.environ['PATCHPILOT_KUBE_CONTEXT']='patchpilot-controller'
    with Path('.patchpilot/app-worker.lock').open('w') as lock:
        try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BlockingIOError:raise SystemExit('Another worker owns the lock; stop it before maintenance')
        if args.recover:
            print(json.dumps(recover(args.recover,args.reason)));return
        failures=0;last_success=None
        health=Path('.patchpilot/service/queue-health.json');health.parent.mkdir(parents=True,exist_ok=True)
        while True:
            error=None
            try:
                cycle(args.publish_drafts,args.publish_checks);failures=0;last_success=time.time()
            except Exception as failure:
                failures+=1;error={'type':type(failure).__name__,'http_status':getattr(failure,'code',None)}
                print(json.dumps({'event':'queue_poll_failed','consecutive_failures':failures,**error}),flush=True)
            state={'checked_at':time.time(),'last_success_at':last_success,'consecutive_failures':failures,'error':error}
            temporary=health.with_suffix('.tmp');temporary.write_text(json.dumps(state));temporary.replace(health)
            if args.once:break
            time.sleep(min(300,20*2**min(failures,4)))

if __name__=='__main__':main()
