import ast
import difflib
import hashlib
import json
import time
import urllib.request
import uuid
from .cases import CASES
from .control import RepairCancelled
from .execution import execute, test_script


def generate(case, model):
    if not model or ':cloud' in model or model.endswith('-cloud'):
        raise ValueError('Choose an installed local Ollama model')
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=5) as response:
        installed = json.load(response)['models']
    info = next((m for m in installed if m['name'] == model), None)
    if not info or info.get('remote_host') or info.get('remote_model'):
        raise ValueError('Model must be installed locally; remote models are disabled')
    payload = {'model': model, 'stream': False, 'format': 'json', 'options': {'temperature': 0, 'num_predict': 2048, 'num_ctx': 4096, 'seed': 42}, 'messages': [
        {'role': 'system', 'content': 'Repair the supplied Python module. Return JSON with exactly one key, source, containing the complete repaired Python source. Do not change the public function signature.'},
        {'role': 'user', 'content': case['issue'] + '\n\n' + case['source']}]}
    req = urllib.request.Request('http://127.0.0.1:11434/api/chat', data=json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=180) as response:
        data = json.loads(response.read(256_000))
    source = json.loads(data['message']['content'])['source']
    if not isinstance(source, str) or len(source.encode()) > 32000:
        raise ValueError('Invalid candidate source')
    ast.parse(source)
    return source.rstrip() + '\n', {'model_digest': info.get('digest'), 'input_tokens': data.get('prompt_eval_count'), 'output_tokens': data.get('eval_count')}


def attempt(case_id, strategy='fixed', backend='fixture', model=None, *, on_update=None, run_id=None, case_override=None, should_cancel=None):
    if case_id not in CASES:
        raise ValueError('Unknown case')
    if strategy not in ('fixed', 'regression', 'noop', 'ollama'):
        raise ValueError('Unknown strategy')
    if strategy == 'ollama' and backend == 'fixture':
        raise ValueError('AI-generated code requires Docker or Kubernetes')
    if case_override and strategy != 'ollama':
        raise ValueError('External source requires the AI container path')
    case = case_override or CASES[case_id]
    start = time.monotonic()
    result = {'id': run_id or uuid.uuid4().hex[:12], 'case_id': case_id, 'title': case['title'], 'issue': case['issue'], 'strategy': strategy, 'backend': backend, 'model': model, 'kind': 'ai' if strategy == 'ollama' else 'scripted_demo', 'created_at': time.time(), 'status': 'running', 'events': [], 'patch': '', 'api_cost_usd': 0, 'compute_cost_usd': None, 'review': 'pending', 'tokens': {}}
    result['trace_id'] = uuid.uuid4().hex
    result['stage'] = 'Preparing verification'
    result['source_sha256'] = hashlib.sha256(case['source'].encode()).hexdigest()
    def publish(stage):
        result['stage'] = stage
        result['seconds'] = round(time.monotonic()-start, 3)
        if on_update:
            on_update(result.copy())
    def cancellation_point():
        if should_cancel and should_cancel():
            raise RepairCancelled('Cancellation requested; no further operations will run')
    def check(label, source, phase):
        cancellation_point()
        publish(label)
        evidence = execute(source, test_script(case, phase), backend, trusted_fixture=strategy != 'ollama')
        result['events'].append({'label': label, 'span_id': uuid.uuid4().hex[:16], 'offset_seconds': round(time.monotonic()-start-evidence['seconds'], 3), **evidence})
        publish(label)
        cancellation_point()
        return evidence['passed']
    try:
        cancellation_point()
        reproduced = not check('Original: reproduction test', case['source'], 'reproduction')
        baseline = check('Original: regression tests', case['source'], 'regression')
        if not reproduced or not baseline:
            result['status'] = 'baseline_failed'
            return result
        cancellation_point()
        publish('Generating a repair with the local model')
        source, tokens = generate(case, model) if strategy == 'ollama' else (case['source'] if strategy == 'noop' else case[strategy], {})
        result['tokens'] = tokens
        result['candidate_source'] = source
        result['patch'] = ''.join(difflib.unified_diff(case['source'].splitlines(True), source.splitlines(True), fromfile='a/candidate.py', tofile='b/candidate.py'))
        result['candidate_sha256'] = hashlib.sha256(source.encode()).hexdigest()
        fixed = check('Candidate: reproduction test', source, 'reproduction')
        preserved = check('Candidate: regression tests', source, 'regression')
        result['regression'] = not preserved
        result['status'] = 'ready_for_review' if fixed and preserved else 'regression_detected' if not preserved else 'not_resolved'
    except RepairCancelled as error:
        result['status'] = 'cancelled'
        result['error'] = str(error)
    except Exception as error:
        result['status'] = 'execution_error'
        result['error'] = str(error)[:2000]
    finally:
        publish('Completed')
    return result
