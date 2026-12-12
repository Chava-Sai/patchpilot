import itertools,json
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
