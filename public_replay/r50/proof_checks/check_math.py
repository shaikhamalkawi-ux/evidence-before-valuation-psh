"""R50R15 small-domain adversarial proof checks (synthetic only, not source-data replays)."""
import itertools as I, collections as C, json, random
from fractions import Fraction as F
from pathlib import Path
from math import ceil
rng=random.Random(20261211); counts=C.Counter()
# Binary event witness counts, all placements for fixed canonical inside slots.
for m in range(1,7):
 for e in range(m+1):
  for nested in (False,True):
   groups=C.defaultdict(set)
   for pairs in I.product(((0,0),(1,0),(1,1)) if nested else ((0,0),(0,1),(1,0),(1,1)),repeat=m):
    A=sum(a for a,r in pairs); R=sum(r for a,r in pairs); d=sum(a*(1-r) for a,r in pairs[:e]); groups[A,R].add(d)
   for (A,R),v in groups.items():
    lo=max(0,A-R-(m-e)); hi=min(A-R,e) if nested else min(e,A,m-R)
    assert v==set(range(lo,hi+1)); counts['event_count_feasible_margins']+=1
# Capped energy allocation: exhaust all small grid allocations. Grid includes 1/kappa for kappa=1,2,3.
for M in range(4):
 for k in (1,2,3):
  grid=list(I.product(range(7), repeat=M))
  for Q6 in range(0,6*M+7):
   for B,c,K in I.product((F(0),F(1),F(3,2)),(F(0),F(1,2),F(2)),(F(0),F(1))):
    opts=[B*sum(min(1,F(k*v,6)) for v in z)-c*F(sum(z),6)-K for z in grid if sum(z)<=Q6]
    formula=max(0,k*B-c)*min(F(Q6,6),F(M,k))-K
    assert max(opts)==formula; counts['capped_allocation_grid']+=1
# Signed box/sum-band: exhaustive lattice reference for integer bounds and weights.
for n in range(1,5):
 for _ in range(100):
  l=rng.randint(-2,2); u=l+rng.randint(0,4); A,B=sorted((rng.randint(n*l,n*u),rng.randint(n*l,n*u))); w=[rng.randint(-3,3) for _ in range(n)]
  vals=[sum(a*b for a,b in zip(w,x)) for x in I.product(range(l,u+1),repeat=n) if A<=sum(x)<=B]
  def fmin(w):
   S=min(B,max(A,n*l+sum(v<0 for v in w)*(u-l))); rem=S-n*l; val=l*sum(w)
   for v in sorted(w):d=min(rem,u-l);val+=d*v;rem-=d
   assert rem==0;return val
  assert (min(vals),max(vals))==(fmin(w),-fmin([-a for a in w]));counts['signed_summary_extrema']+=1
# Nondecreasing prefix boxes: compare formula and arbitrary signed-weight suffix levels with exhaustive reference.
for N in range(2,6):
 for _ in range(100):
  L=sorted(rng.choices(range(6),k=N)); U=sorted(rng.choices(range(7),k=N)); U=[max(a,b) for a,b in zip(L,U)]; L[-1]=max(L[-1],1);U[-1]=max(U[-1],L[-1]); L=[0]+L;U=[0]+U
  paths=[(0,)+p for p in I.combinations_with_replacement(range(U[-1]+1),N) if all(L[j]<=v<=U[j] for j,v in enumerate((0,)+p))]; assert paths
  for a in range(N):
   for e in range(a+1,N+1):
    k=e-a; v=[N*(p[e]-p[a])-k*p[N] for p in paths]
    if e<N: lo=N*max(0,L[e]-U[a])-k*U[N];hi=N*(U[e]-L[a])-k*max(L[N],U[e])
    else:s=min(U[N],max(L[N],U[a]));lo=(N-k)*s-N*min(U[a],s);hi=(N-k)*U[N]-N*L[a]
    assert (lo,hi)==(min(v),max(v));counts['window_prefix_extrema']+=1
  w=[rng.randint(-3,3) for j in range(N)]+[0];v=[sum(w[j-1]*(p[j]-p[j-1]) for j in range(1,N+1)) for p in paths]
  bounds=[]
  for z in range(1,U[-1]+1):
   a=next((j for j in range(1,N+1) if U[j]>=z),N+1);b=next((j for j in range(1,N+1) if L[j]>=z),N+1);opts=w[a-1:b];bounds.append((min(opts),max(opts)))
  assert (min(v),max(v))==tuple(map(sum,zip(*bounds)));counts['signed_prefix_suffix_extrema']+=1
# Exact encoder preimages: finite toy version, same half-up/adaptive max logic, N=4 and 2-bit increments.
N=4; Cmax=3; traces=list(I.product(range(7),repeat=N)); groups=C.defaultdict(set)
def enc(x):
 if not sum(x):return None
 h=max(1,(max(x)+Cmax-1)//Cmax); q=tuple((2*p+h)//(2*h) for p in I.accumulate(x));return h,q
for x in traces:
 if sum(x):groups[enc(x)].add(x)
for (h,q), group in groups.items():
 cells=[range(max(0,ceil(F((2*t-1)*h,2))),ceil(F((2*t+1)*h,2))) for t in q]
 compatible=set()
 for p in I.product(*cells):
  x=tuple(b-a for a,b in zip((0,)+p,p));
  if sum(x)>0 and min(x)>=0 and max(x)<=Cmax*h and (h==1 or max(x)>Cmax*(h-1)):compatible.add(x)
 assert compatible==group;counts['exact_preimage_groups']+=1
 for a in range(N):
  for e in range(a+1,N+1):
   k=e-a; signs={N*sum(x[a:e])-k*sum(x)>=0 for x in group}; counts['preimage_query_classifications']+=1
   # Direct actual encoder membership is the reference, not the relaxed decoder box.
   assert signs=={N*sum(x[a:e])-k*sum(x)>=0 for x in compatible}
for N in (4,5):
 for x in I.product(range(5),repeat=N):
  if not sum(x):continue
  y=tuple(v-min(x) for v in x)
  for a in range(N):
   for e in range(a+1,N+1):
    k=e-a;assert N*sum(x[a:e])-k*sum(x)==N*sum(y[a:e])-k*sum(y);counts['offset_identity']+=1
# Nonuniform strict pointwise positivity does not imply a positive infimum (analytical example in report).
# Arbitrary ratio threshold is not invariant: x=(2,1), y=(1,0), t=3/4.
assert F(2,3)<F(3,4)<=F(1)
# Positive branch max-step lower constraint matters: h=2, max 3 gives h=1, although rounding cells and cap may fit.
assert enc((3,1,0,0))[0]==1
out={'scope':'synthetic finite-domain checks; no empirical results or code performance claim','seed':20261211,'counts':dict(counts),'total':sum(counts.values()),'status':'PASS'}
print(json.dumps(out,indent=2));Path(__file__).with_name('math_checks.json').write_text(json.dumps(out,indent=2)+'\n')
