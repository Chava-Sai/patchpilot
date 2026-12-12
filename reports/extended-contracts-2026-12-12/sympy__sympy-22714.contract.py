import json
from sympy import Point,I
try:
    Point(I,0,evaluate=False)
except ValueError:
    print(json.dumps({'probes_passed':1,'rejects_imaginary_coordinates':True}))
else:
    raise AssertionError('Regression: evaluate=False permits an imaginary coordinate that baseline rejects')
