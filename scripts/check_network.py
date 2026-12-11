"""Active policy test: same destination reachable by control, denied to runner."""
import json
import subprocess
import time
from pathlib import Path

def kube(*args, resource=None):
    return subprocess.check_output(['kubectl','--context','kind-patchpilot','-n','patchpilot',*args],input=json.dumps(resource).encode() if resource else None).decode()

def pod(name, command, labels):
    return {'apiVersion':'v1','kind':'Pod','metadata':{'name':name,'labels':labels},'spec':{'restartPolicy':'Never','automountServiceAccountToken':False,'securityContext':{'runAsUser':65532,'runAsGroup':65532,'runAsNonRoot':True,'seccompProfile':{'type':'RuntimeDefault'}},'containers':[{'name':'probe','image':'patchpilot-runner:local','imagePullPolicy':'Never','command':command,'securityContext':{'readOnlyRootFilesystem':True,'allowPrivilegeEscalation':False,'capabilities':{'drop':['ALL']}},'resources':{'requests':{'cpu':'100m','memory':'64Mi'},'limits':{'cpu':'1','memory':'128Mi'}}}]}}

names=['policy-test-server','policy-test-control','policy-test-denied']
try:
    kube('create','-f','-',resource=pod(names[0],['python','-m','http.server','8080'],{'app':'policy-test-server'}))
    kube('wait','--for=condition=Ready','pod/'+names[0],'--timeout=30s')
    ip=json.loads(kube('get','pod',names[0],'-o','json'))['status']['podIP']
    # A short delay lets the asynchronous policy controller observe the new pod.
    results={}
    for name,labels in [(names[1],{'app':'policy-test-control'}),(names[2],{'app':'patchpilot-runner'})]:
        code=f'import socket,time; time.sleep(3); s=socket.socket(); s.settimeout(2); result=s.connect_ex(({ip!r},8080)); print(result,flush=True)'
        kube('create','-f','-',resource=pod(name,['python','-c',code],labels))
        deadline=time.monotonic()+30
        while time.monotonic()<deadline:
            status=json.loads(kube('get','pod',name,'-o','json'))['status']['phase']
            if status in ('Succeeded','Failed'):break
            time.sleep(.5)
        results[name]=int(kube('logs',name).strip())
    assert results[names[1]]==0, 'Control could not reach destination; denial result inconclusive'
    assert results[names[2]]!=0, 'Runner egress was not blocked'
    report={'target':'same namespace pod TCP/8080','positive_control_connected':True,'runner_blocked':True,'connection_results':results,'checked_at':time.time()}
    Path('reports/network-policy.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
finally:
    kube('delete','pods',*names,'--ignore-not-found','--wait=false')
