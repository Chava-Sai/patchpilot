"""Single-worker, durable GitHub label queue with explicit recovery."""
import json
import os
import threading
import time
import uuid
from datetime import datetime
from .github import api, repair_issue, publish_draft
from .checks import publish_checks
from .control import requested
from .server import connect, save

REPOSITORY = 'Chava-Sai/patchpilot-sample'
AUTHOR = 'Chava-Sai'


def configure():
    global REPOSITORY, AUTHOR
    repository=os.environ.get('PATCHPILOT_REPOSITORIES','')
    if ',' in repository:raise ValueError('This worker supports exactly one controlled repository')
    from .github import allowed_repository
    allowed_repository(repository)
    REPOSITORY=repository;AUTHOR=os.environ.get('PATCHPILOT_ISSUE_AUTHOR',repository.split('/')[0])


def label(number, terminal):
    labels=api(f'/repos/{REPOSITORY}/issues/{number}/labels')
    kept=[item['name'] for item in labels if not item['name'].startswith('patchpilot:')]
    api(f'/repos/{REPOSITORY}/issues/{number}/labels',{'labels':kept+[terminal]},'PUT')


def heartbeat(identifier, stop):
    while not stop.wait(15):
        with connect() as con:
            row=con.execute('SELECT data FROM runs WHERE id=?',(identifier,)).fetchone()
            if row:
                run=json.loads(row[0]);run['heartbeat_at']=time.time()
                con.execute('UPDATE runs SET data=? WHERE id=?',(json.dumps(run),identifier))


def recover(number, reason):
    if not reason or len(reason.strip())<8:
        raise ValueError('A recovery reason of at least eight characters is required')
    key=f'{REPOSITORY}#{number}'
    with connect() as con:
        old=con.execute('SELECT run_id FROM issue_jobs WHERE issue_key=?',(key,)).fetchone()
        if not old:raise ValueError('No previous claim exists')
        row=con.execute('SELECT data FROM runs WHERE id=?',old).fetchone()
        run=json.loads(row[0]) if row else {}
        if run.get('status')=='ready_for_review' or run.get('pull_request_url'):
            raise ValueError('A verified or published proposal cannot be retried through recovery')
        if run.get('status')=='running' and time.time()-run.get('heartbeat_at',run.get('created_at',0))<120:
            raise ValueError('The claim is still live; cancel it or wait for its lease to expire')
        audit={'issue_key':key,'previous_run_id':old[0],'reason':reason.strip(),'recovered_at':time.time()}
        # Queue label first; a failed API call leaves the previous durable claim intact.
        label(number,'patchpilot:queued')
        if run:
            run.update(status='interrupted',stage='Explicitly recovered by owner')
            con.execute('UPDATE runs SET data=? WHERE id=?',(json.dumps(run),old[0]))
        con.execute('DELETE FROM issue_jobs WHERE issue_key=?',(key,))
        con.execute('INSERT INTO recovery_audit VALUES (?,?)',(uuid.uuid4().hex,json.dumps(audit)))
    return audit


def cycle(publish=False, checks=False):
    issues=api(f'/repos/{REPOSITORY}/issues?state=open&labels=patchpilot%3Aqueued&per_page=20')
    for issue in issues:
        if issue.get('pull_request') or issue['user']['login']!=AUTHOR:continue
        number=issue['number'];key=f'{REPOSITORY}#{number}'
        with connect() as con:
            old=con.execute('SELECT run_id FROM issue_jobs WHERE issue_key=?',(key,)).fetchone()
            if old:
                row=con.execute('SELECT data FROM runs WHERE id=?',old).fetchone();prior=json.loads(row[0]) if row else {}
            else:
                identifier=uuid.uuid4().hex[:12];con.execute('INSERT INTO issue_jobs VALUES (?,?)',(key,identifier));prior=None
        if prior is not None:
            label(number,'patchpilot:done' if prior.get('status')=='ready_for_review' else 'patchpilot:failed')
            continue
        claimed=time.time()
        created=datetime.fromisoformat(issue['created_at'].replace('Z','+00:00')).timestamp()
        context={'worker_kind':'app','claimed_at':claimed,'issue_created_at':created,'heartbeat_at':claimed,
                 'timing_scope':'issue creation to terminal; includes delivery and queue delay',
                 'repository':REPOSITORY,'issue_number':number}
        save({'id':identifier,'status':'running','title':issue['title'],'created_at':claimed,'events':[],
              'patch':'','review':'pending','kind':'ai','stage':'Claimed by App worker',**context})
        stop=threading.Event();thread=threading.Thread(target=heartbeat,args=(identifier,stop),daemon=True);thread.start()
        def progress(run):
            run.update(context);run['heartbeat_at']=time.time();save(run)
        try:
            label(number,'patchpilot:running')
            run=repair_issue(REPOSITORY,number,'kubernetes',os.environ.get('PATCHPILOT_MODEL','qwen2.5-coder:3b'),
                             on_update=progress,run_id=identifier,should_cancel=lambda:requested(identifier))
            if requested(identifier):run.update(status='cancelled',stage='Cancellation requested')
            progress(run)
            if run['status']=='ready_for_review' and publish and not requested(identifier):
                publish_draft(run);progress(run)
                if checks:
                    try:publish_checks(run)
                    except Exception as error:
                        run['check_publication_error']=type(error).__name__+'; inspect App Checks permission and retry publication explicitly'
            run['terminal_at']=time.time();run['completion_seconds']=round(run['terminal_at']-created,3)
            progress(run)
            label(number,'patchpilot:done' if run['status']=='ready_for_review' else 'patchpilot:failed')
            print(json.dumps({'issue':number,'status':run['status'],'id':identifier,'completion_seconds':run['completion_seconds']}),flush=True)
        except Exception as error:
            with connect() as con:
                row=con.execute('SELECT data FROM runs WHERE id=?',(identifier,)).fetchone()
            run=json.loads(row[0]);run.update(status='integration_error',stage='Stopped; explicit recovery required',
                                            error=type(error).__name__,terminal_at=time.time())
            run['completion_seconds']=round(run['terminal_at']-created,3);save(run)
            try:label(number,'patchpilot:failed')
            except Exception:pass
            print(json.dumps({'issue':number,'status':'integration_error','id':identifier}),flush=True)
        finally:
            stop.set();thread.join(timeout=1)
