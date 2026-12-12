"""R49 retrospective, predeclared 18-segment prefix PLA and anchored fiber search.
Usage: python extend.py <R47R1 extracted root> <output dir>. No new field evidence.
"""
import sys,csv,hashlib,json,struct,datetime as dt,zipfile
from pathlib import Path
from collections import defaultdict,Counter
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import diags,vstack
root=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]).resolve();out.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(root/'code'));import frozen_engine as f
N=f.N; J=f.J; K=f.K
sha=lambda b:hashlib.sha256(b).hexdigest()
report=json.loads((root/'source_evidence/FINAL_REPORT.json').read_text());files={}
for s in report['sources']:
 p=next((root/'inputs').glob('*'+{'SCADA':'DISPATCH_UNIT_SCADA','REGISTRY':'DUDETAILSUMMARY','PRICE':'DISPATCHPRICE'}[s['key']]+'*.zip'));assert p.stat().st_size==s['bytes'] and sha(p.read_bytes())==s['sha256'] and zipfile.ZipFile(p).testzip() is None;files[s['key']]=p
ids={r['DUID']:r for r in f.registry(files['REGISTRY'])[0]};groups=defaultdict(list)
for r in f.source_rows(files['SCADA'],'UNIT_SCADA',['SETTLEMENTDATE','DUID','SCADAVALUE']):
 if r['DUID'] not in ids:continue
 t=f.parse_time(r['SETTLEMENTDATE'])-dt.timedelta(minutes=5)
 if f.START<=t<f.END:
  assert t.minute%5==0 and t.second==0;groups[r['DUID'],str(t.date())].append((t.hour*12+t.minute//5,f.scaled(r['SCADAVALUE'],f.X)))
assert len(groups)==930;print('raw scan done',len(groups),flush=True)
old={(r['DUID'],r['date']):r for r in csv.DictReader((root/'results/days.csv').open()) if r['contract']=='cum5'}
W=defaultdict(list)
for r in csv.DictReader((root/'results/r47r1/unresolved_witness_audit.csv').open()):W[r['DUID'],r['date']].append(r)
assert sum(map(len,W.values()))==17922

def encode(x):
 assert np.all(x>=0) and x.sum()>0
 h=max(1,(int(x.max())+30)//31);p=np.r_[0,np.cumsum(x)];q=(2*p+h)//(2*h);d=np.diff(q);assert np.all((d>=0)&(d<=31));return b'\1'+struct.pack('<Q',h)+f.cum['packcodes'](d,5),h,p,q
# 1 tag + 8 global ceiling error bytes + 18 (uint16 index,uint64 exact prefix) = 189 bytes.
# Greedy largest absolute interpolation residual, earliest tie, fixed 18 segments, no query labels.
def pla(p):
 knots=[0,N]
 for _ in range(17):
  best=None
  for a,b in zip(knots[:-1],knots[1:]):
   den=b-a
   if den<=1:continue
   j=np.arange(a+1,b);v=np.abs(p[j]*den-(p[a]*(b-j)+p[b]*(j-a)));i=int(v.argmax());num=int(v[i])
   if best is None or num*best[1]>best[0]*den:best=(num,den,int(j[i]))
  knots.append(best[2]);knots.sort()
 err=0
 for a,b in zip(knots[:-1],knots[1:]):
  den=b-a;j=np.arange(a+1,b);v=np.abs(p[j]*den-(p[a]*(b-j)+p[b]*(j-a)))
  if len(v):err=max(err,(int(v.max())+den-1)//den)
 dat=b'\1'+struct.pack('<Q',err)+b''.join(struct.pack('<HQ',j,int(p[j])) for j in knots[1:]);assert len(dat)==189;return dat

def decode(dat):
 assert len(dat)==189 and dat[0]==1;err=struct.unpack('<Q',dat[1:9])[0];knots=[(0,0)]+list(struct.iter_unpack('<HQ',dat[9:]));assert len(knots)==19 and knots[-1][0]==N
 lo=np.zeros(N+1,dtype=np.int64);hi=lo.copy()
 for (a,v),(b,w) in zip(knots[:-1],knots[1:]):
  assert a<b and v<=w;den=b-a;j=np.arange(a,b+1);num=v*(b-j)+w*(j-a);lo[j]=np.maximum(0,(num+den-1)//den-err);hi[j]=num//den+err;lo[a]=hi[a]=v;lo[b]=hi[b]=w
 lo=np.maximum.accumulate(lo);hi=np.minimum.accumulate(hi[::-1])[::-1];lo[-1]=max(1,lo[-1]);assert np.all(lo<=hi);return lo,hi,err
D=diags([np.ones(N),-np.ones(N-1)],[0,-1],shape=(N,N),format='csr');A=vstack([D,-D],format='csr')
results=[];witnesses=[];const_count=0;old_count=0;new_count=0;candidate_count=0
for key,raw in sorted(groups.items()):
 vals=sorted(raw);assert [i for i,v in vals]==list(range(N));x=np.array([max(0,v) for i,v in vals],dtype=np.int64);S=int(x.sum());r=old[key];assert int(r['positive'])==int(S>0);const=bool(np.all(x==x[0]))
 if not S:
  results.append(dict(DUID=key[0],date=key[1],constant=int(const),positive=0,payload_bytes=1,queries=0,pla_resolved=0,cumulative_resolved=0,pla_error_micro_MW=0,pla_sha256=sha(b'\0')));continue
 payload,h,p,q=encode(x);T=N*(p[J+K]-p[J])-K*S
 rel,L,U,size=f.get_rel(x,'cum5',1,5);unc=(L<0)&(U>=0);assert int(unc.sum())==int(r['unresolved'])==len(W[key]);assert np.all((L<=T)&(T<=U))
 dat=pla(p);lo,hi,err=decode(dat);assert np.all((lo<=p)&(p<=hi));lp,up=f.cum['bounds'](lo,hi);assert np.all((lp<=T)&(T<=up));resolved=(lp>=0)|(up<0);assert np.all((lp[resolved]>=0)==(T[resolved]>=0))
 results.append(dict(DUID=key[0],date=key[1],constant=int(const),positive=1,payload_bytes=len(dat),queries=len(T),pla_resolved=int(resolved.sum()),cumulative_resolved=int((~unc).sum()),pla_error_micro_MW=err,pla_sha256=sha(dat)))
 if const:const_count+=len(W[key]);continue
 l=np.maximum(0,((2*q-1)*h+1)//2);u=((2*q+1)*h-1)//2;l[0]=u[0]=0;l[-1]=max(1,l[-1]);assert np.all((l<=p)&(p<=u))
 m=int(np.argmax(x));cap=31*h;rhs=np.r_[np.full(N,cap),np.zeros(N)];rhs[m]=int(x[m]);rhs[N+m]=-int(x[m]);shift=p[1:];bounds=list(zip((l[1:]-shift).tolist(),(u[1:]-shift).tolist()));ub=rhs-A@shift
 for w in W[key]:
  if int(w['opposite_same_payload']):old_count+=1;continue
  a=int(w['start']);k=int(w['window_points']);b=a+k;truth=N*(int(p[b])-int(p[a]))-k*S;assert truth==int(w['truth']);candidate_count+=1
  c=np.zeros(N);c[b-1]+=N;c[-1]-=k
  if a:c[a-1]-=N
  if truth<0:c=-c
  opt=linprog(c,A_ub=A,b_ub=ub,bounds=bounds,method='highs');status='NO_WITNESS';altsha='';ta='';delta=''
  if opt.success:
   z=np.r_[0,shift+np.rint(opt.x).astype(np.int64)];xx=np.diff(z)
   if np.all(xx>=0) and int(xx.sum())>0 and np.all(xx<=cap) and xx[m]==x[m]:
    alt,hh,pp,qq=encode(xx);tt=N*(int(pp[b])-int(pp[a]))-k*int(pp[-1])
    if alt==payload and (tt>=0)!=(truth>=0):status='VERIFIED';altsha=sha(alt);ta=tt;new_count+=1;delta=json.dumps([[int(i),int(xx[i]-x[i])] for i in np.flatnonzero(xx!=x)],separators=(',',':'))
  else:status='SOLVER_NO_WITNESS'
  witnesses.append(dict(DUID=key[0],date=key[1],start=a,window_points=k,original_truth=truth,status=status,alternative_truth=ta,step=h,fixed_max_index=m,payload_sha256=sha(payload),alternative_payload_sha256=altsha,alternative_delta_json=delta))
 if len(results)%100==0:print('days',len(results),'new witnesses',new_count,flush=True)
assert (const_count,old_count,candidate_count)==(14940,848,2134),(const_count,old_count,candidate_count)
assert sum(r['queries'] for r in results)==482562 and sum(r['payload_bytes'] for r in results)==122378 and sum(r['cumulative_resolved'] for r in results)==464640
f.savecsv(out/'pla_day_results.csv',results);f.savecsv(out/'additional_witnesses_PRIVATE.csv',witnesses)
by={}
for name,rr in [('all',results),('positive_nonconstant',[r for r in results if r['positive'] and not r['constant']]),('positive_constant',[r for r in results if r['positive'] and r['constant']])]:
 a=[r for r in rr if r['positive']];by[name]=dict(days=len(rr),positive_days=len(a),queries=sum(r['queries'] for r in a),payload_bytes=sum(r['payload_bytes'] for r in rr),pla_resolved=sum(r['pla_resolved'] for r in a),cumulative_resolved=sum(r['cumulative_resolved'] for r in a),pla_wins=sum(r['pla_resolved']>r['cumulative_resolved'] for r in a),ties=sum(r['pla_resolved']==r['cumulative_resolved'] for r in a),cumulative_wins=sum(r['pla_resolved']<r['cumulative_resolved'] for r in a))
new=[r for r in witnesses if r['status']=='VERIFIED'];s=dict(status='PASS',cohort_days=len(groups),containment_checks=sum(r['queries'] for r in results),new_nonconstant_witnesses=len(new),new_witness_units=len(set(r['DUID'] for r in new)),new_outside_BRAEMAR5=sum(r['DUID']!='BRAEMAR5' for r in new),new_witness_days=len(set((r['DUID'],r['date']) for r in new)),new_by_unit=Counter(r['DUID'] for r in new),previous_nonconstant=848,previous_constant=14940,updated_proven=15788+len(new),remaining_unclassified=2134-len(new),unclassified_by_status=Counter(r['status'] for r in witnesses if r['status']!='VERIFIED'),baseline_unchanged=True,pla=by,scope='Retrospective post-hoc comparator and witness extension on frozen Jan 2026 traces; not a replication of a published PLA algorithm; unsuccessful searches remain unclassified. No raw records released.')
(out/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s,indent=2),flush=True)
