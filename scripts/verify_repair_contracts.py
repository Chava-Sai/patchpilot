"""Post-hoc owner-authored contracts in bounded, network-disabled containers.

These checks do not replace official grades or count as fresh issue attempts.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports/extended-contracts-2026-12-12'
ENV={**os.environ,'DOCKER_HOST':os.environ.get('DOCKER_HOST','unix:///Users/sai/.colima/patchpilot/docker.sock')}
CASES=[
 ('repository-frozen-v3-2026-12-11','pytest-dev__pytest-11143', '''import json
from _pytest.assertion.rewrite import AssertionRewriter
values=['','ordinary','PYTEST_DONT_REWRITE',0,1,3.5,True,b'bytes',None]
for value in values:
    expected=isinstance(value,str) and 'PYTEST_DONT_REWRITE' in value
    assert AssertionRewriter.is_rewrite_disabled(value)==expected
print(json.dumps({'probes_passed':len(values)}))
'''),
 ('repository-frozen-v4-2026-12-11','sympy__sympy-23262', '''import ast,json
from sympy.utilities.lambdify import _recursive_to_string
values=[(),(1,),(1,2),((1,),),[(1,)],((1,2),),([],),(None,),([1,2],),((1,),[2])]
for value in values:
    actual=ast.literal_eval(_recursive_to_string(repr,value))
    assert actual==value, (value,actual)
print(json.dumps({'probes_passed':len(values)}))
'''),
 ('repository-frozen-v4-2026-12-11','sympy__sympy-22714', '''import json
from sympy import Point,I
try:
    Point(I,0,evaluate=False)
except ValueError:
    print(json.dumps({'probes_passed':1,'rejects_imaginary_coordinates':True}))
else:
    raise AssertionError('Regression: evaluate=False permits an imaginary coordinate that baseline rejects')
'''),
 ('repository-frozen-v5-2026-12-12','sympy__sympy-21847', '''import itertools,json
from sympy import symbols,S
from sympy.polys.monomials import itermonomials
count=0
for n in range(1,4):
    variables=symbols('x:'+str(n))
    for maximum in range(5):
        for minimum in range(maximum+1):
            expected=set()
            for powers in itertools.product(range(maximum+1),repeat=n):
                if minimum<=sum(powers)<=maximum:
                    value=S.One
                    for variable,power in zip(variables,powers):value*=variable**power
                    expected.add(value)
            actual=set(itermonomials(variables,maximum,min_degrees=minimum))
            assert actual==expected, (n,maximum,minimum,actual^expected)
            count+=1
x,y=symbols('x y')
assert set(itermonomials([x,y],[1,2],min_degrees=[0,1]))=={y,y**2,x*y,x*y**2}
print(json.dumps({'probes_passed':count+1}))
''')]


def command(args,**kwargs):
    return subprocess.run(['docker',*args],env=ENV,capture_output=True,text=True,timeout=60,**kwargs)


def probe(image_id,base_commit,patch,program):
    created=command(['create','--network','none','--cap-drop','ALL','--security-opt','no-new-privileges',
                     '--pids-limit','64','--memory','512m','--cpus','1','--tmpfs','/tmp:rw,noexec,nosuid,size=64m',
                     '--workdir','/testbed','--entrypoint','/bin/sleep',image_id,'120'],check=True)
    container=created.stdout.strip()
    try:
        command(['start',container],check=True)
        commit=command(['exec',container,'git','rev-parse','HEAD'],check=True).stdout.strip()
        if commit!=base_commit:raise ValueError('Contract image does not match frozen source commit')
        if patch:
            command(['exec','-i',container,'git','apply','--check','-'],input=patch,check=True)
            command(['exec','-i',container,'git','apply','-'],input=patch,check=True)
        started=time.monotonic()
        result=command(['exec','--env','PYTHONDONTWRITEBYTECODE=1',container,
                        '/opt/miniconda3/envs/testbed/bin/python','-c',program])
        return {'returncode':result.returncode,'stdout':result.stdout[-4000:],'stderr':result.stderr[-4000:],
                'seconds':round(time.monotonic()-started,3)}
    except subprocess.TimeoutExpired:
        return {'returncode':None,'timeout':True}
    finally:
        command(['rm','-f',container])


def main(destination=OUT):
    destination.mkdir(exist_ok=False)
    records=[]
    for study,identifier,program in CASES:
        folder=ROOT/'reports'/study
        image=next(i for i in json.loads((folder/'container-images.json').read_text())['images'] if i['instance_id']==identifier)
        patch=(folder/(identifier+'.patch')).read_text()
        (destination/(identifier+'.contract.py')).write_text(program)
        baseline=probe(image['image_id'],image['base_commit'],'',program)
        candidate=probe(image['image_id'],image['base_commit'],patch,program)
        regression=baseline['returncode']==0 and candidate['returncode']!=0
        records.append({'instance_id':identifier,'study':study,'image_id':image['image_id'],
                        'base_commit':image['base_commit'],'patch_sha256':hashlib.sha256(patch.encode()).hexdigest(),
                        'contract_sha256':hashlib.sha256(program.encode()).hexdigest(),'baseline':baseline,'candidate':candidate,
                        'regression_detected':regression,'ai_technical_disposition':'request_changes' if regression else 'contract_passed' if candidate['returncode']==0 else 'unverified'})
        (destination/'results.json').write_text(json.dumps({'scope':'Post-hoc additional contracts on exposed passing proposals; not fresh model accuracy or independent human acceptance','resources':{'network':'none','cpus':1,'memory':'512m','pids':64,'host_mounts':False,'timeout_seconds':60},'cases':records},indent=2)+'\n')
        print(identifier,'baseline',baseline['returncode'],'candidate',candidate['returncode'],'regression',regression,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,default=OUT);args=parser.parse_args();main(args.output)
