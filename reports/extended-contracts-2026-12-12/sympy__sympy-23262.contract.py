import ast,json
from sympy.utilities.lambdify import _recursive_to_string
values=[(),(1,),(1,2),((1,),),[(1,)],((1,2),),([],),(None,),([1,2],),((1,),[2])]
for value in values:
    actual=ast.literal_eval(_recursive_to_string(repr,value))
    assert actual==value, (value,actual)
print(json.dumps({'probes_passed':len(values)}))
