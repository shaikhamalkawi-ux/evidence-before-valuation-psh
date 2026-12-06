from decimal import Decimal as D, getcontext
from itertools import product
import json
getcontext().prec=70
B=list(map(D,'0.152091 0.155392 0.154974 0.156824 0.182412 0.162496 0.159471'.split()))
M=list(map(D,'7.9073 6.4680 7.1863 4.2468 3.4730 3.8612'.split()))
C=[D(0),D('0.031733')]; Q=list(map(D,'32.148 40 50 60 80 100 150 200'.split()))
F=D('1421')/D('3.6725'); A=lambda r:sum((1+r)**(-j) for j in range(1,81))
expected=[[0,0,24,5,1,6],[0,0,24,6,2,4],[0,3,21,8,3,1],[3,2,19,11,1,0],[8,3,13,12,0,0],[11,1,12,12,0,0],[15,6,3,12,0,0],[23,1,0,12,0,0]]
out=[]; stable=0; cases=0
for q in Q:
    row=[]
    for op in [False,True]:
        count=[0,0,0]
        for m,c,r in product(M,C,[D(0)] if op else [D(0),D('0.0408')]):
            k=m+(0 if op else F/A(r)); v=[(b-c)*q-k for b in B]; lo=min(v);hi=max(v)
            count[0 if lo>0 else 1 if hi>0 else 2]+=1;cases+=1
            tol=q*(D('0.0000005')+(D('0.0000005') if c else D(0)))+D('0.00005')
            stable+=int(all(x-tol>0 if x>0 else x+tol<0 for x in (lo,hi)))
        row+=count
    out.append(row)
assert out==expected and stable==cases==288
print(json.dumps({'table_rows':out,'case_combinations':cases,'state_margins':cases*7,'sign_checks':cases*2,'rounding_stable_cases':stable,'status':'PASS'},indent=2))
