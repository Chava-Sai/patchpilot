"""One diagnostic retry per guided example. No SWE-bench data or logs as feedback."""
import json
from pathlib import Path
import sys
import time
import urllib.request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.guided_repair import STUDY, MODEL, PIN, PROMPT, CASES
from patchpilot.offline import REPO
from patchpilot.repository_agent import read_sources, tracked_chat, apply_anchored_edits
from patchpilot.research_evidence import digest
from scripts.verify_adaptive import write
import hashlib

# Analyst-supplied diagnostics on known cases. Never used for frozen scores.
NOTES = {
    '21614': 'The unchanged property expr returns the operand. Add the missing kind property to Derivative in this block. Preserve expr exactly. Both matrix and scalar operands have a kind attribute.',
    '23117': 'The first draft passes for empty lists, but an empty iterator is truthy. Check the materialized child results before unpacking. Read the input only once, including nested iterables.',
    '24909': 'The old code returns the scalar 1 when factors cancel even if other is a Quantity. Separate handling of Quantity from Prefix before evaluating the combined factor. Preserve all existing Prefix by Prefix arithmetic.',
}


def retry(source, output):
    with urllib.request.urlopen('http://127.0.0.1:11434/api/tags', timeout=10) as response:
        model = next(m for m in json.load(response)['models'] if m['name'] == MODEL)
    if model['digest'] != PIN or model.get('remote_host') or model.get('remote_model'):
        raise ValueError('Frozen local weights required')
    inputs = json.loads((STUDY/'agent-inputs.json').read_text())
    contracts = json.loads((source/'contracts.json').read_text())
    output.mkdir()
    options = dict(num_ctx=8192, num_predict=3200, temperature=0.2, seed=42)
    write(output/'plan.json', dict(scope='Assistant-guided exposed cases, one feedback call per case',
          model=MODEL, model_digest=PIN, options=options, think='medium', diagnostics=NOTES,
          code_sha256=digest(__file__), contracts_sha256=digest(source/'contracts.json'), started_at=time.time()))
    records = []
    for suffix, (path, start, end, _) in CASES.items():
        key = 'sympy__sympy-'+suffix
        item = next(i for i in inputs if i['instance_id'] == key)
        text = read_sources(REPO, item['base_commit'])[path]
        lines = text.splitlines(True)
        block = ''.join(lines[start-1:end])
        data = dict(issue=item['problem_statement'], checks=contracts[key], file=path,
                    scope=next(line for line in reversed(lines[:start-1]) if line.startswith('class ')),
                    previous_patch=(source/(key+'.patch')).read_text(), diagnostic=NOTES[suffix],
                    replace_only_this_block=block, indentation=len(block)-len(block.lstrip()))
        calls, patch, error = [], '', None
        journal = output/(key+'.agent.json')
        try:
            raw, record = tracked_chat(MODEL, [{'role': 'system', 'content': PROMPT},
                {'role': 'user', 'content': json.dumps(data)}], None, options, calls, journal,
                'diagnostic_revision', think='medium')
            if record['done_reason'] != 'stop':
                raise ValueError('Incomplete response')
            raw = raw.strip('\n')
            if raw.startswith('```') and raw.endswith('```'):
                raw = '\n'.join(raw.splitlines()[1:-1])
            new = raw.rstrip()+'\n'
            context = {path: {'sha256': hashlib.sha256(text.encode()).hexdigest(),
                              'blocks': [{'start_line': start, 'end_line': end}]}}
            patch, _ = apply_anchored_edits([dict(path=path, old=block, new=new)], {path: text}, context)
        except Exception as exc:
            error = type(exc).__name__+': '+str(exc)[:200]
        change = output/(key+'.patch')
        change.write_text(patch)
        records.append(dict(instance_id=key, error=error, sha256=digest(change),
                            journal_sha256=digest(journal), generated=bool(patch)))
        print(key, bool(patch), error, flush=True)
    write(output/'generated.json', records)


if __name__ == '__main__':
    retry(Path('reports/guided-development-2026-12-23'), Path('reports/guided-feedback-2026-12-23'))
