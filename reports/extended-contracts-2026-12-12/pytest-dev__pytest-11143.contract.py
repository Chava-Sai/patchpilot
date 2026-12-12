import json
from _pytest.assertion.rewrite import AssertionRewriter
values=['','ordinary','PYTEST_DONT_REWRITE',0,1,3.5,True,b'bytes',None]
for value in values:
    expected=isinstance(value,str) and 'PYTEST_DONT_REWRITE' in value
    assert AssertionRewriter.is_rewrite_disabled(value)==expected
print(json.dumps({'probes_passed':len(values)}))
