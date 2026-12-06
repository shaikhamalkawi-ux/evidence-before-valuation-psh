"""New finite conformance checks of recovered mathematical formulas.
Not an empirical replay or a claim about the original archived test counts.
"""
from itertools import product, combinations, combinations_with_replacement
from fractions import Fraction as F
from functools import lru_cache
from collections import Counter
import json
C=Counter()
def ck(name,condition):
    if not condition: raise AssertionError(name)
    C[name]+=1
# S9: additive interval decision rule, exact threshold equality, refinement.
for E in product(((0,0),(-1,1),(1,3),(-2,-1)),repeat=3):
    A=list(product(*(range(l,u+1) for l,u in E))); L=sum(l for l,u in E); U=sum(u for l,u in E)
    ck('S9 additive extrema',(L,U)==(min(map(sum,A)),max(map(sum,A))))
    for q in range(-4,8): ck('S9 threshold decision',(L>=q or U<q)==(len({sum(x)>=q for x in A})==1))
    for x in A:
        for j in range(3):ck('S9 refinement',L<=L-E[j][0]+x[j]<=sum(x)<=U-E[j][1]+x[j]<=U)
for family in (tuple(product(range(2),repeat=3)),((0,0,0),(0,1,0),(1,0,1),(1,1,1)),((0,1,1),(1,0,0),(1,1,0))):
    for costs in ((1,1,1),(1,3,2),(4,1,3)):
        for thresholds in ((1,),(2,),(1,2,3)):
            ans=lambda x:tuple(sum(x)>=q for q in thresholds)
            @lru_cache(None)
            def rec(H):
                V=[x for x in family if all(x[j]==v for j,v in H)]
                if len(set(map(ans,V)))==1:return 0
                return min(costs[j]+max(rec(tuple(sorted(H+((j,v),)))) for v in {x[j] for x in V}) for j in range(3) if j not in dict(H))
            @lru_cache(None)
            def alt(I):
                X=[family[i] for i in I]
                if len(set(map(ans,X)))==1:return 0
                choices=[]
                for j in range(3):
                    g=[tuple(i for i in I if family[i][j]==v) for v in sorted({x[j] for x in X})]
                    if len(g)>1:choices.append(costs[j]+max(alt(k) for k in g))
                return min(choices)
            ck('S9 minimax recurrence',rec(())==alt(tuple(range(len(family)))))
# S10: finite capped nonnegative Lipschitz family; same envelope proof applies.
for N in (3,4,5):
 for r in (0,1,2):
    T=[x for x in product(range(4),repeat=N) if all(abs(x[i]-x[i-1])<=r for i in range(1,N))]
    for H in ((0,N-1),(1,),(0,1,N-1)):
     groups={}
     for x in T:groups.setdefault(tuple(x[j] for j in H),[]).append(x)
     for y,A in groups.items():
        l=[max(0,max(v-r*abs(i-j) for v,j in zip(y,H))) for i in range(N)];u=[min(3,min(v+r*abs(i-j) for v,j in zip(y,H))) for i in range(N)]
        ck('S10 envelopes',tuple(l) in A and tuple(u) in A)
        for w in (tuple(range(1,N+1)),tuple(-i for i in range(N)),tuple((-1)**i*(i+1) for i in range(N))):
            z=[sum(a*b for a,b in zip(w,x)) for x in A];L=sum(min(a*b,a*c) for a,b,c in zip(w,l,u));U=sum(max(a*b,a*c) for a,b,c in zip(w,l,u))
            ck('S10 signed containment',L<=min(z)<=max(z)<=U)
            if all(v>=0 for v in w) or all(v<=0 for v in w):ck('S10 uniform-sign sharpness',(L,U)==(min(z),max(z)))
# S11: exact interval-review residual width (equal cost).
for caps in product((0,1,3),repeat=4):
    w=(1,7,3,2);d=[a*b for a,b in zip(w,caps)]
    for k in range(5):ck('S11 residual width',sum(d)-sum(sorted(d,reverse=True)[:k])==min(sum(d)-sum(d[j] for j in I) for I in combinations(range(4),k)))
# S12.1: exact departure on a doubled integer lattice. Test all signed traces in a small domain.
for r in (0,1,2):
    feasible=[x for x in product(range(9),repeat=3) if all(abs(x[i]-x[i-1])<=2*r for i in (1,2))]
    for y in product(range(-2,4),repeat=3):
        d=max(0,max(-2*v for v in y),max(abs(y[j]-y[k])-r*abs(j-k) for j in range(3) for k in range(3)))
        ck('S12 minimum departure',d==min(max(abs(2*a-b) for a,b in zip(y,x)) for x in feasible))
# S12.2: greedy and dual signed extrema on a box with a sum band.
for l,u in ((-1,2),(0,2),(1,3),(2,2)):
 n=3;X=list(product(range(l,u+1),repeat=n));c=u-l
 for A in range(n*l,n*u+1):
  for B in range(A,n*u+1):
   Y=[x for x in X if A<=sum(x)<=B]
   for w in product((-2,0,3),repeat=n):
    z=[sum(a*b for a,b in zip(w,x)) for x in Y]
    def mn(w):
        rem=min(B,max(A,n*l+sum(a<0 for a in w)*c))-n*l;v=l*sum(w)
        for a in sorted(w):b=min(c,rem);v+=a*b;rem-=b
        assert rem==0
        return v
    L=mn(w);U=-mn(tuple(-a for a in w))
    ck('S12 greedy extrema',(L,U)==(min(z),max(z)))
    dual=max(min(q*A,q*B)+sum(min((a-q)*l,(a-q)*u) for a in w) for q in set(w)|{0})
    ck('S12 dual extrema',dual==L)
# S13: shared-input contrast and strict / non-strict decision distinction.
for X in (tuple(product(range(3),repeat=3)),((0,1,2),(2,1,0)),((0,0,0),),((2,1,1),)):
 for w in product((-1,0,2),repeat=3):
  for v in product((-1,0,1),repeat=3):
    f=[sum(a*b for a,b in zip(w,x)) for x in X];g=[sum(a*b for a,b in zip(v,x)) for x in X];h=[a-b for a,b in zip(f,g)]
    ck('S13 direct contrast',min(f)-max(g)<=min(h)<=max(h)<=max(f)-min(g))
    ck('S13 strict threshold',(min(h)>0 or max(h)<=0)==(len({z>0 for z in h})==1))
    for x,W in zip(X,f):
        if sum(x)>0:ck('S13 ratio identity',(F(W,sum(x))>=1)==(W-sum(x)>=0))
# S14.2/3: coupled exact-total and uncoupled window projection.
P=[]
for a,b,c,d in product(range(3),repeat=4):
 if a>b or c>d:continue
 for A in range(a+c,b+d+1):
  for B in range(A,b+d+1):
    X=tuple((x,y) for x in range(a,b+1) for y in range(c,d+1) if A<=x+y<=B)
    if not X:continue
    l=max(a,A-d);u=min(b,B-c);v=max(c,A-b);w=min(d,B-a)
    ck('S14 polygon marginal extrema',(l,u,v,w)==(min(x for x,y in X),max(x for x,y in X),min(y for x,y in X),max(y for x,y in X)))
    z=[3*x-2*y for x,y in X];ck('S14 uncoupled contrast',(3*l-2*min(d,B-l),3*u-2*max(c,A-u))==(min(z),max(z)))
    P.append((X,l,u,v,w))
for X,l,u,v,w in P:
 for Y,l2,u2,v2,w2 in P[::31]:
    Z=[(a+c,b+d) for a,b in X for c,d in Y]
    for S in {a+b for a,b in Z}:
        z=[a for a,b in Z if a+b==S]
        ck('S14 coupled-total sharpness',(max(l+l2,S-w-w2),min(u+u2,S-v-v2))==(min(z),max(z)))
# S14.5/7: monotone-prefix integer enclosure. Independent enumeration, not frozen-code replay.
for N in (3,4):
 Q=[(0,)+p for p in combinations_with_replacement(range(4),N)]
 for l in Q:
  for u in Q:
    if not all(a<=b for a,b in zip(l,u)) or l[-1]<1:continue
    X=[p for p in Q if all(a<=b<=c for a,b,c in zip(l,p,u))]
    if not X:continue
    for a in range(N):
     for e in range(a+1,N+1):
        k=e-a
        if e<N:L=N*max(0,l[e]-u[a])-k*u[-1];U=N*(u[e]-l[a])-k*max(l[-1],u[e])
        else:s=min(u[-1],max(l[-1],u[a]));L=(N-k)*s-N*min(u[a],s);U=(N-k)*u[-1]-N*l[a]
        z=[N*(p[e]-p[a])-k*p[-1] for p in X]
        ck('S14 prefix-window extrema',(L,U)==(min(z),max(z)))
    for w in (tuple(range(N)),tuple(-i for i in range(N)),tuple((-1)**i for i in range(N)),(0,)*N):
        z=[sum(w[i]*(p[i+1]-p[i]) for i in range(N)) for p in X];score=w+(0,);L=U=0
        for h in range(1,u[-1]+1):
            a=next((i for i in range(1,N+1) if u[i]>=h),N+1);b=next((i for i in range(1,N+1) if l[i]>=h),N+1)
            L+=min(score[a-1:b]);U+=max(score[a-1:b])
        ck('S14 weighted-prefix extrema',(L,U)==(min(z),max(z)))
# Historical totals only: cross-check arithmetic identities, not the originating data.
for a,b in [(6552+22+1860,8434),(4*8434,33736),(60*4,240),(240*4,960),(27+10,37),(37*4*4,592),(23*4,92),(40*288,11520),(120+2678,2798),(320+160,480),(34*3+324*4+5*5+117,1540),(363*747,271161),(117*747,87399),(363*189+117,68724),(249421-235123,14298),(249421-236858,12563),(54*747,40338),(54*189+4,10210),(40291-39968,323),(363*25+117,9192),(363*7+117*3,2892),(646*747,482562),(646*189+284,122378),(14940+848+2134,17922),(14940+848,15788)]:ck('Historical arithmetic consistency',a==b)
print(json.dumps({'scope':'Independent finite conformance checks of reconstructed formulas and arithmetic of reported totals; not replay of historic source data','status':'PASS','checks':dict(C),'total':sum(C.values())},indent=2))
