"""Credential-free OTLP/HTTP JSON export, suitable for an OpenTelemetry collector."""
import json
import time
from pathlib import Path


def export_trace(run):
    start = int(run.get('created_at',time.time()) * 1_000_000_000)
    elapsed = max(0,run.get('seconds',0))
    end = start + int(elapsed * 1_000_000_000)
    def attributes(values):
        return [{'key':str(k),'value':{'stringValue':str(v)}} for k,v in values.items() if v is not None]
    root = {'traceId':run['trace_id'],'spanId':run.get('root_span_id',run['trace_id'][:16]),
            'name':'patchpilot.repair','kind':1,'startTimeUnixNano':str(start),'endTimeUnixNano':str(end),
            'attributes':attributes({'patchpilot.run_id':run['id'],'patchpilot.status':run['status'],
                 'patchpilot.backend':run.get('backend'),'gen_ai.request.model':run.get('model'),
                 'gen_ai.usage.input_tokens':run.get('tokens',{}).get('input_tokens'),
                 'gen_ai.usage.output_tokens':run.get('tokens',{}).get('output_tokens')}),
            'status':{'code':1 if run['status']=='ready_for_review' else 2,'message':run['status']}}
    spans=[root]
    for event in run.get('events',[]):
        offset=max(0,event.get('offset_seconds',0));duration=max(0,event.get('seconds',0))
        spans.append({'traceId':run['trace_id'],'spanId':event['span_id'],'parentSpanId':root['spanId'],
                      'name':event['label'],'kind':1,'startTimeUnixNano':str(start+int(offset*1e9)),
                      'endTimeUnixNano':str(start+int((offset+duration)*1e9)),
                      'attributes':attributes({'test.passed':event.get('passed')}), 'status':{'code':0}})
    return {'resourceSpans':[{'resource':{'attributes':attributes({'service.name':'patchpilot','service.version':'0.2.0'})},
                             'scopeSpans':[{'scope':{'name':'patchpilot.verification'},'spans':spans}]}]}


def write_trace(run, directory):
    if not run.get('trace_id'):
        return
    root=Path(directory);root.mkdir(parents=True,exist_ok=True)
    path=root/(run['id']+'.otlp.json')
    temporary=path.with_suffix('.tmp');temporary.write_text(json.dumps(export_trace(run),indent=2));temporary.replace(path)
    return path


def send_trace(run, endpoint):
    """Optional local collector only; export never includes issue/source/log bodies."""
    from urllib.parse import urlsplit
    import urllib.request
    url=urlsplit(endpoint)
    if url.scheme!='http' or url.hostname not in ('127.0.0.1','localhost') or url.path!='/v1/traces' or url.username or url.password:
        raise ValueError('Trace export requires a loopback OTLP/HTTP collector')
    request=urllib.request.Request(endpoint,data=json.dumps(export_trace(run)).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(request,timeout=2) as response:
        return {'status':response.status,'response':json.loads(response.read() or b'{}')}
