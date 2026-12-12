"""Independent byte and decision verification for R49. Separate parser and integer serialization.
Use original archive and result CSVs. No imported encoder or solver result trusted for witness acceptance.
"""
from pathlib import Path
from collections import defaultdict,Counter
import csv,json,sys,zipfile,io,hashlib,struct,datetime as dt
from decimal import Decimal
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import diags,vstack
root=Path(sys.argv[1]);out=Path(sys.argv[2]);sha=lambda b:hashlib.sha256(b).hexdigest()
cohort={r['DUID'] for r in csv.DictReader((root/'results/cohort.csv').open())};assert len(cohort)==30
p=next((root/'inputs').glob('*DISPATCH_UNIT_SCADA*.zip'));assert sha(p.read_bytes())=='0ef066eb67aedeba5886270398eafcf4f14e4cf18a9a127e1accd9a20415aed0';d=defaultdict(dict)
with zipfile.ZipFile(p) as z, z.open(z.namelist()[0]) as f:
 for r in csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')):
  if len(r)<4:continue
  if r[0]=='I' and r[2]=='UNIT_SCADA': cols={k:i for i,k in enumerate(r)};continue
  if r[0]!='D' or r[2]!='UNIT_SCADA':continue
  u=r[cols['DUID']]
  if u not in cohort:continue
  t=dt.datetime.strptime(r[cols['SETTLEMENTDATE']],'%Y/%m/%d %H:%M:%S')-dt.timedelta(minutes=5)
  if not(dt.datetime(2026,1,1)<=t<dt.datetime(2026,2,1)):continue
  j=t.hour*12+t.minute//5;key=(u,str(t.date()));v=Decimal(r[cols['SCADAVALUE']])*10**6;assert v==v.to_integral_value() and j not in d[key];d[key][j]=max(0,int(v))
assert len(d)==930 and all(set(x)==set(range(288)) for x in d.values());d={key:[v[j] for j in range(288)] for key,v in d.items()}
N=288
from itertools import accumulate
def enc(x):
 assert len(x)==N and min(x)>=0 and sum(x)>0
 h=max(1,(max(x)+30)//31);p=[0]+list(accumulate(x));q=[(2*s+h)//(2*h) for s in p];ds=[q[i+1]-q[i] for i in range(N)];assert min(ds)>=0 and max(ds)<=31
 accum=0
 for a in reversed(ds):accum=(accum<<5)|a
 return b'\1'+h.to_bytes(8,'little')+accum.to_bytes(180,'little'),h,p,q

def contrast(p,a,k):return N*(p[a+k]-p[a])-k*p[-1]
old=list(csv.DictReader((root/'results/r47r1/unresolved_witness_audit.csv').open()));new=list(csv.DictReader((out/'additional_witnesses_PRIVATE.csv').open()));oldmap={(r['DUID'],r['date'],int(r['start']),int(r['window_points'])):r for r in old};seen=set();n=0;un=[]
for r in new:
 key=(r['DUID'],r['date']);a,k=int(r['start']),int(r['window_points']);assert (*key,a,k) not in seen;seen.add((*key,a,k));assert int(oldmap[*key,a,k]['opposite_same_payload'])==0
 x=d[key];raw,h,p,q=enc(x);t=contrast(p,a,k);assert t==int(r['original_truth']) and sha(raw)==r['payload_sha256'] and h==int(r['step']) and len(set(x))>1
 if r['status']!='VERIFIED':un.append(r);continue
 alt=x.copy();delta=json.loads(r['alternative_delta_json']);assert len({i for i,v in delta})==len(delta)
 for i,v in delta:alt[i]+=v
 ar,hh,pp,qq=enc(alt);tt=contrast(pp,a,k);assert raw==ar and sha(ar)==r['alternative_payload_sha256'] and tt==int(r['alternative_truth']) and (t>=0)!=(tt>=0);n+=1
assert len(new)==2134 and n==2133 and len(un)==1
print('Independent byte checks',n,flush=True)
# Stronger full-fiber relaxation for the sole remaining query: omit the lower bound on max;
# all actual fiber members still satisfy exact integer cells and 0<=increments<=31*h.
r=un[0];key=r['DUID'],r['date'];a,k=int(r['start']),int(r['window_points']);x=d[key];raw,h,p,q=enc(x);p=np.array(p,dtype=np.int64);q=np.array(q,dtype=np.int64)
l=np.maximum(0,((2*q-1)*h+1)//2);u=((2*q+1)*h-1)//2;l[0]=u[0]=0;l[-1]=max(1,l[-1]);shift=p[1:];lb=l[1:]-shift;ub=u[1:]-shift
D=diags([np.ones(N,dtype=np.int64),-np.ones(N-1,dtype=np.int64)],[0,-1],shape=(N,N),format='csr',dtype=np.int64);A=vstack([D,-D],format='csr');rhs=np.r_[np.full(N,31*h,dtype=np.int64),np.zeros(N,dtype=np.int64)]-A@shift
c=np.zeros(N,dtype=np.int64);c[a+k-1]+=N;c[-1]-=k
if a:c[a-1]-=N
assert contrast(p,a,k)>0
res=linprog(c,A_ub=A,b_ub=rhs,bounds=list(zip(lb,ub)),method='highs');assert res.success
Y=np.rint(res.ineqlin.marginals).astype(np.int64);L=np.rint(res.lower.marginals).astype(np.int64);U=np.rint(res.upper.marginals).astype(np.int64)
valid=bool(np.all(Y<=0) and np.all(L>=0) and np.all(U<=0) and np.array_equal(A.T@Y+L+U,c));bound=int(Y@rhs+L@lb+U@ub+c@shift) if valid else None
z=np.r_[0,shift+np.rint(res.x).astype(np.int64)];feas=bool(np.all(z>=l) and np.all(z<=u) and np.all(np.diff(z)>=0) and np.all(np.diff(z)<=31*h));val=contrast(z,a,k) if feas else None
direct=288*(int(l[13])-31*h)-12*int(u[-1]);assert a==1 and k==12 and direct==97446792 and direct==bound
status='UNCLASSIFIED'
if valid and bound>=0: status='CERTIFIED_AFFIRMATIVE_FULL_FIBER_RELAXATION'
elif feas and val<0:
 xx=np.diff(z).tolist();ar,hh,pp,qq=enc(xx)
 if ar==raw:status='VERIFIED_EXTRA_OPPOSITE';r['additional_delta_json']=json.dumps([[i,int(v-x[i])] for i,v in enumerate(xx) if v!=x[i]],separators=(',',':'))
certificate=dict(status=status,DUID=key[0],date=key[1],start=a,window_points=k,truth=contrast(p,a,k),step=h,dual_valid=valid,integer_lower_bound=bound,direct_lower_bound=direct,lower_prefix_13=int(l[13]),upper_prefix_288=int(u[-1]),maximum_increment=31*h,attained_relaxation=val,original_payload_sha256=sha(raw),dual_inequality_nonzero=[[i,int(v)] for i,v in enumerate(Y) if v],dual_lower_nonzero=[[i,int(v)] for i,v in enumerate(L) if v],dual_upper_nonzero=[[i,int(v)] for i,v in enumerate(U) if v],extra_delta_json=r.get('additional_delta_json',''))
(out/'last_query_certificate_PRIVATE.json').write_text(json.dumps(certificate,indent=2,default=int)+'\n');print(certificate,flush=True)
# independent aggregation of matched-budget scores; each CSV row is checked against the frozen prior ledger
base={(r['DUID'],r['date']):r for r in csv.DictReader((root/'results/days.csv').open()) if r['contract']=='cum5'};rr=list(csv.DictReader((out/'pla_day_results.csv').open()));assert len(rr)==len(base)==930
for r in rr:
 key=r['DUID'],r['date'];assert int(r['cumulative_resolved'])==int(base[key]['resolved']) and int(r['payload_bytes'])==int(base[key]['payload_bytes']);assert int(r['constant'])==int(len(set(d[key]))==1);assert 0<=int(r['pla_resolved'])<=int(r['queries'])
# Independent scalar greedy selection and exact sign bound evaluation for every day.
pla_checks=0; sums=Counter()
for row in rr:
 key=row['DUID'],row['date'];x=d[key];P=[0]+list(accumulate(x));S=P[-1]
 if not S:assert row['pla_sha256']==sha(b'\0') and int(row['pla_resolved'])==0;continue
 knots=[0,N]
 for _ in range(17):
  m=-1;denbest=1;idx=None
  for i,j in zip(knots,knots[1:]):
   den=j-i
   for k in range(i+1,j):
    v=abs(den*P[k]-(j-k)*P[i]-(k-i)*P[j])
    if v*denbest>m*den:m,denbest,idx=v,den,k
  knots=sorted(knots+[idx])
 err=0
 for i,j in zip(knots,knots[1:]):
  den=j-i
  for k in range(i+1,j):err=max(err,(abs(den*P[k]-(j-k)*P[i]-(k-i)*P[j])+den-1)//den)
 dat=bytes([1])+err.to_bytes(8,'little')+b''.join(i.to_bytes(2,'little')+P[i].to_bytes(8,'little') for i in knots[1:]);assert len(dat)==189 and sha(dat)==row['pla_sha256'] and err==int(row['pla_error_micro_MW'])
 lo=[0]*(N+1);hi=lo.copy()
 for i,j in zip(knots,knots[1:]):
  den=j-i
  for k in range(i,j+1):
   num=(j-k)*P[i]+(k-i)*P[j];lo[k]=max(0,-((-num)//den)-err);hi[k]=num//den+err
  lo[i]=hi[i]=P[i];lo[j]=hi[j]=P[j]
 lo=list(accumulate(lo,max));hi=list(accumulate(hi[::-1],min))[::-1];assert lo[-1]==hi[-1]==S and all(a<=b<=c for a,b,c in zip(lo,P,hi))
 # Total is exact in this comparator. Direct window endpoint bounds.
 resolved=0
 for k in (12,36,72):
  for a in range(N-k+1):
   b=a+k;t=contrast(P,a,k);lower=N*max(0,lo[b]-hi[a])-k*S;upper=N*(hi[b]-lo[a])-k*S
   assert lower<=t<=upper
   if lower>=0 or upper<0:assert (lower>=0)==(t>=0);resolved+=1
   pla_checks+=1
 assert resolved==int(row['pla_resolved'])
assert pla_checks==482562
summary=dict(status='PASS',independent_PLA_query_checks=pla_checks,independent_verified_new_witnesses=n,days_read=len(d),same_payload_exact_bytes=True,checked_pla_day_counts=len(rr),remaining_query_status=status,last_relaxed_lower_bound=bound,finite_exact_checks_scope='Independent raw parser and byte serialization of new witnesses; PLA payloads, exact error ceilings, all defined query decisions and aggregate counts independently reimplemented.')
(out/'independent_QA.json').write_text(json.dumps(summary,indent=2)+'\n');print(summary,flush=True)
