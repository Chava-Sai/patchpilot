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
        while True:
            try:cycle(args.publish_drafts,args.publish_checks)
            except Exception:print('Queue unavailable; will retry polling without re-running claimed work.',flush=True)
            if args.once:break
            time.sleep(20)

if __name__=='__main__':main()
