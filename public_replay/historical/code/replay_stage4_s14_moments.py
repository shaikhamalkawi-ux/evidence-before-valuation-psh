"""S14.2 exact-moment quarter LP with rational primal and dual checks.
SciPy proposes a basis, exact arithmetic is the admission gate. No numerical tolerance classifies a query.
"""
import argparse,csv,json,itertools,math
from pathlib import Path
from fractions import Fraction as F
import numpy as np
from scipy.optimize import linprog
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True)
A=np.load(a.cohort);M=A['metadata'];N=288;idx=[i for i,r in enumerate(M) if r[3]!='load' and r[1]!='2022-07-05'];assert len(idx)==480
# Gaussian elimination over exact rationals; rectangular basis selector.
def basis_indices(rows,limit=None):
 basis=[];inds=[]
 for i,rr in enumerate(rows):
  v=list(map(F,map(int,rr)))
  for j,u in basis:
   z=v[j]
   if z:v=[x-z*y for x,y in zip(v,u)]
  j=next((k for k,x in enumerate(v) if x),None)
  if j is not None:
   z=v[j];v=[x/z for x in v];basis.append((j,v));inds.append(i)
   if limit is not None and len(inds)>=limit:break
 return inds
def solve(A,b):
 m=len(b);a=[[F(int(t)) for t in row]+[rhs if isinstance(rhs,F) else F(int(rhs))] for row,rhs in zip(A,b)]
 for j in range(m):
  q=next((k for k in range(j,m) if a[k][j]),None)
  if q is None:return None
  a[j],a[q]=a[q],a[j];z=a[j][j];a[j]=[x/z for x in a[j]]
  for k in range(m):
   if k==j:continue
   z=a[k][j]
   if z:a[k]=[u-z*v for u,v in zip(a[k],a[j])]
 return [row[-1] for row in a]
def exact_check(B,b,c,support,dual_approx,scales,initcols=None):
 k=len(b);chosen=list(support);c=list(map(int,c))
 D=np.asarray(B,dtype=float)/scales[:,None];slack=np.asarray(c,dtype=float)-dual_approx@D
 order=chosen+[int(i) for i in np.argsort(np.abs(slack),kind='stable') if i not in chosen]
 bidx=basis_indices(B[:,order].T,limit=k);cols=[order[i] for i in bidx]
 if initcols is not None:cols=list(initcols)
 if len(cols)!=k:return None,'basis_rank'
 # Numerical proposal may be only approximately optimal. Exact revised simplex with Bland's
 # rule certifies the endpoint without any numerical threshold or change to the LP.
 for it in range(1000):
  primal=solve(B[:,cols],b);dual=solve(B[:,cols].T,[c[i] for i in cols]);
  if primal is None or dual is None:return None,'singular'
  if any(v<0 for v in primal):return None,'negative_primal'
  denom=math.lcm(*(z.denominator for z in dual));du=[int(z*denom) for z in dual]
  reduced=[denom*c[i]-sum(int(B[j,i])*du[j] for j in range(k)) for i in range(N)]
  entering=next((i for i,v in enumerate(reduced) if v<0),None)
  if entering is None:
   pv=sum(F(c[i])*z for i,z in zip(cols,primal));dv=sum(d*z for d,z in zip(dual,b));assert pv==dv
   assert all(sum(F(int(B[j,i]))*z for i,z in zip(cols,primal))==b[j] for j in range(k))
   return (pv,cols,primal,dual),'exact'
  dr=solve(B[:,cols],list(map(int,B[:,entering])));assert dr is not None
  eligible=[(primal[j]/z,cols[j],j) for j,z in enumerate(dr) if z>0]
  if not eligible:return None,'unbounded'
  _,_,j=min(eligible);cols[j]=entering
 return None,'pivot_limit'
def reduce_to_basis(B,x,S):
 k=B.shape[0];z={i:F(int(v),S) for i,v in enumerate(x) if v>0};order=list(z)+[i for i in range(N) if i not in z];cols=[order[j] for j in basis_indices(B[:,order].T,limit=k)];assert len(cols)==k
 for i in cols:z.setdefault(i,F(0))
 # Maintain the exact observed moment vector while eliminating nonbasic positive weights.
 while True:
  j=next((i for i,v in z.items() if v>0 and i not in cols),None)
  if j is None:return cols
  d=solve(B[:,cols],list(map(int,B[:,j])));assert d is not None
  t=z[j];leave=None
  for q,v in zip(cols,d):
   if v<0 and z[q]/(-v)<t:t=z[q]/(-v);leave=q
  for q,v in zip(cols,d):z[q]+=t*v;assert z[q]>=0
  z[j]-=t;assert z[j]>=0
  if leave is not None:assert z[leave]==0;cols[cols.index(leave)]=j
  else:assert z[j]==0
rows=[];wits=[];failed=[];maxerr=0;zero=0;resolved=0;num_resolved=0;total=0
for n,i in enumerate(idx):
 u,day,region,cl=map(str,M[i]);x=np.maximum(0,A['y'][i]);S=int(x.sum())
 if not S:zero+=4;continue
 p0=A['rrp'][i];o=A['rop'][i];h=(p0>=200*10**5).astype(np.int64);j=np.repeat(p0.reshape(-1,12).sum(1),12);allB=np.array([np.ones(N,dtype=np.int64),p0,h,j,o]);inds=basis_indices(allB);B=allB[inds];b=[F(sum(int(t)*int(z) for t,z in zip(row,x)),S) for row in B];scales=np.maximum(1,np.max(np.abs(B),axis=1)).astype(float);Aeq=B/scales[:,None];beq=np.array([float(z)/s for z,s in zip(b,scales)])
 for q in range(4):
  c=np.zeros(N,dtype=np.int64);c[q*72:(q+1)*72]=1;truth=F(int(x[q*72:(q+1)*72].sum()),S);vals=[];num=[];flags=[]
  for sign in (1,-1):
   cc=c*sign;r=linprog(cc,A_eq=Aeq,b_eq=beq,bounds=(0,None),method='highs-ds',options={'dual_feasibility_tolerance':1e-9,'primal_feasibility_tolerance':1e-9});total+=1
   if not r.success:raise RuntimeError((u,day,q,sign,r.message))
   num.append(sign*r.fun);sup=np.flatnonzero(r.x>1e-10).tolist();cert,why=exact_check(B,b,cc,sup,r.eqlin.marginals,scales)
   if cert is None:
    initial=reduce_to_basis(B,x,S);cert,why=exact_check(B,b,cc,[],r.eqlin.marginals,scales,initcols=initial)
   if cert is None:
    failed.append(dict(DUID=u,date=day,quarter=q+1,sign=sign,reason=why,solver_value=float(sign*r.fun)));vals.append(None);flags.append(False);continue
   pv,cols,primal,dual=cert;v=sign*pv;vals.append(v);flags.append(True);maxerr=max(maxerr,abs(float(v)-sign*r.fun));wits.append(dict(DUID=u,date=day,quarter=q+1,sign=sign,exact_share=str(v),basis_rows=';'.join(map(str,inds)),primal_support=';'.join(f'{i}:{z}' for i,z in zip(cols,primal) if z),dual=';'.join(map(str,dual)),numerical_share=sign*r.fun))
  L,U=vals;is_res=None
  if all(flags):
   assert L<=truth<=U;is_res=L>=F(1,4) or U<F(1,4);resolved+=is_res
  num_resolved+=num[0]>=.25-1e-9 or num[1]<.25-1e-9
  rows.append(dict(DUID=u,date=day,quarter=q+1,reference=str(truth),lower=str(L) if L is not None else '',upper=str(U) if U is not None else '',exact_verified=all(flags),resolved='' if is_res is None else int(is_res),numerical_lower=num[0],numerical_upper=num[1]))
 if n%60==59:print(n+1,'days','verified endpoints',len(wits),'fail',len(failed),'positive resolved',resolved,flush=True)
def save(name,r):
 with (O/name).open('w',newline='') as f:
  if r:w=csv.DictWriter(f,fieldnames=list(r[0]));w.writeheader();w.writerows(r)
save('S14_exact_moment_quarter_bounds.csv',rows);save('S14_exact_moment_endpoint_witnesses.csv',wits);save('S14_exact_moment_failed_witnesses.csv',failed)
Q=dict(scope='Original S14.2 exact five-moment completion family; exact rational primal/dual admission after independent numerical basis proposal. Reconstructed implementation.',positive_queries=len(rows),undefined_queries=zero,endpoints=total,exact_endpoints=len(wits),failed=len(failed),exact_verified_queries=sum(r['exact_verified'] for r in rows),positive_resolved_exact=resolved,total_resolved_exact=resolved+zero,expected_total_resolved=505,expected_total_unresolved=1415,max_exact_numeric_difference=maxerr,numerical_positive_resolved_diagnostic=int(num_resolved),status='PASS' if len(failed)==0 and resolved+zero==505 else 'HOLD');(O/'S14_moment_QA.json').write_text(json.dumps(Q,indent=2));print(Q,flush=True)
