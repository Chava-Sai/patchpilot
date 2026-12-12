import json
from sympy import Point,I,Rational,sqrt,pi,E,oo,nan,zoo
real=[0,1,-1,Rational(1,2),sqrt(2),pi,E,oo,-oo]
nonreal=[I,1+I,nan,zoo]
count=0
for evaluate in [True,False]:
    for value in real:
        point=Point(value,0,evaluate=evaluate)
        assert point[0]==value
        count+=1
    for value in nonreal:
        try:Point(value,0,evaluate=evaluate)
        except ValueError:pass
        else:raise AssertionError(('Accepted non-real coordinate',value,evaluate))
        count+=1
print(json.dumps({'probes_passed':count}))
