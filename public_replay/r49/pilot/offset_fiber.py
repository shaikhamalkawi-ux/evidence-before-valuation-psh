"""Retrospective exact-fiber witness/outer-certificate audit of offset-invariant codec on frozen R49 panel. No manuscript changes.
Usage: python analyze.py <R47 extracted root> <R49 Private_QA> <output dir>
Rule fixed before evaluation: positive day 189 bytes; exact run-length or exact palette if fits; shortest format, RLE tie. Otherwise encode x-min(x) in the unchanged cumulative format with a distinct tag if min(x)>0. No outcome/identifier-based selection. This is restricted to temporal share thresholds k/N.
"""
import csv,hashlib,struct,zipfile,json,sys,datetime as dt,io,statistics
from collections import defaultdict,Counter
from itertools import accumulate
from pathlib import Path
from decimal import Decimal
R,Q,O=map(Path,sys.argv[1:]);O.mkdir(exist_ok=True,parents=True)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def load(p):return list(csv.DictReader(p.open()))
def save(name,rows):
 with (O/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
for manifest,base,paths in [(R/'R47R1_SHA256SUMS.txt',R,['results/r47r1/unresolved_witness_audit.csv','results/r47r1/day_window_margin.csv','results/days.csv','results/cohort.csv']),(Q.parent/'SHA256SUMS.txt',Q.parent,['Private_QA/additional_witnesses_PRIVATE.csv','Private_QA/FINAL_R49_CLASSIFICATION.json','Private_QA/pla_day_results.csv'])]:
 entries={l.split(maxsplit=1)[1].lstrip('*'):l.split()[0] for l in manifest.read_text().splitlines() if l.strip()}
 for path in paths:assert sha(base/path)==entries[path],path
cohort={r['DUID']:r for r in load(R/'results/cohort.csv')};assert len(cohort)==30
report=json.loads((R/'source_evidence/FINAL_REPORT.json').read_text());info=next(s for s in report['sources'] if s['key']=='SCADA');p=next((R/'inputs').glob('*DISPATCH_UNIT_SCADA*.zip'));assert p.stat().st_size==info['bytes'] and sha(p)==info['sha256']
d=defaultdict(dict)
with zipfile.ZipFile(p) as z:
 assert z.testzip() is None
 with z.open(z.namelist()[0]) as f:
  for row in csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')):
   if len(row)<4:continue
   if row[0]=='I' and row[2]=='UNIT_SCADA':cols={k:i for i,k in enumerate(row)};continue
   if row[0]!='D' or row[2]!='UNIT_SCADA':continue
   u=row[cols['DUID']]
   if u not in cohort:continue
   t=dt.datetime.strptime(row[cols['SETTLEMENTDATE']],'%Y/%m/%d %H:%M:%S')-dt.timedelta(minutes=5)
   if not dt.datetime(2026,1,1)<=t<dt.datetime(2026,2,1):continue
   j=t.hour*12+t.minute//5;key=(u,str(t.date()));v=Decimal(row[cols['SCADAVALUE']])*10**6;assert v==v.to_integral_value() and j not in d[key] and t.minute%5==0 and t.second==0;d[key][j]=max(0,int(v))
assert len(d)==930 and all(set(x)==set(range(288)) for x in d.values());d={key:[v[j] for j in range(288)] for key,v in sorted(d.items())};print('Raw input verified',len(d),flush=True)
N=288
def pack(v,b):return sum(int(x)<<(b*i) for i,x in enumerate(v)).to_bytes((len(v)*b+7)//8,'little')
def unpack(v,n,b):
 a=int.from_bytes(v,'little');return [(a>>(b*i))&((1<<b)-1) for i in range(n)]
def cumulative(x):
 h=max(1,(max(x)+30)//31);P=[0]+list(accumulate(x));q=[(2*s+h)//(2*h) for s in P];ds=[q[i+1]-q[i] for i in range(N)];assert min(ds)>=0 and max(ds)<=31
 return b'\x01'+h.to_bytes(8,'little')+pack(ds,5)
def forms(x):
 runs=[];v=x[0]
 for i in range(1,N):
  if x[i]!=v:runs.append((i,v));v=x[i]
 runs.append((N,v));pal=sorted(set(x));m=len(pal);b=(m-1).bit_length();return runs,pal,b,2+10*len(runs),2+8*m+(N*b+7)//8
def encode(x):
 assert len(x)==N and min(x)>=0
 if not any(x):return b'\x00'
 runs,pal,b,rl,pl=forms(x)
 if min(rl,pl)>189:return cumulative(x)
 if rl<=pl:
  assert len(runs)<=18;raw=bytes([2,len(runs)])+b''.join(struct.pack('<HQ',e,v) for e,v in runs)
 else:
  assert len(pal)<=8;idx={v:i for i,v in enumerate(pal)};raw=bytes([3,len(pal)])+b''.join(v.to_bytes(8,'little') for v in pal)+pack([idx[v] for v in x],b)
 return raw+bytes(189-len(raw))
def decode(payload):
 if payload==b'\x00':return 'zero',[0]*N
 assert len(payload)==189
 if payload[0]==1:
  h=int.from_bytes(payload[1:9],'little');assert h>0;q=[0]+list(accumulate(unpack(payload[9:],N,5)));l=[max(0,((2*v-1)*h+1)//2) for v in q];u=[((2*v+1)*h)//2 for v in q];l[0]=u[0]=0;l[-1]=max(1,l[-1]);return 'cum',(l,u)
 m=payload[1];assert m>0
 if payload[0]==2:
  assert m<=18;x=[];end=0;last=None
  for i in range(m):
   e,v=struct.unpack_from('<HQ',payload,2+10*i);assert end<e<=N and (last is None or v!=last);x.extend([v]*(e-end));end=e;last=v
  assert end==N and not any(payload[2+10*m:]);name='RLE'
 elif payload[0]==3:
  assert m<=8;pal=[int.from_bytes(payload[2+8*i:10+8*i],'little') for i in range(m)];assert pal==sorted(set(pal));b=(m-1).bit_length();pos=2+8*m;num=(N*b+7)//8;ids=unpack(payload[pos:pos+num],N,b);assert max(ids)<m and set(ids)==set(range(m));x=[pal[i] for i in ids];assert not any(payload[pos+num:]);name='palette'
 else:raise ValueError('tag')
 assert any(x);return name,x
def bounds(l,u,a,k):
 e=a+k
 if e<N:return N*max(0,l[e]-u[a])-k*u[N],N*(u[e]-l[a])-k*max(l[N],u[e])
 s=min(u[N],max(l[N],u[a]));return (N-k)*s-N*min(u[a],s),(N-k)*u[N]-N*l[a]

# Exact-first mode retains complete x. Offset fallback is scoped to the daily-share threshold only.
def offset_encode(x):
 raw=encode(x)
 if raw[0]!=1 or min(x)==0:return raw
 y=[v-min(x) for v in x];assert any(y) and min(y)==0
 return b'\x04'+cumulative(y)[1:]
def decode_offset(payload):
 if payload[0]!=4:return decode(payload)
 _,b=decode(b'\x01'+payload[1:]);return 'offset',b

# For each fallback tag, subtracting min is an exact decision invariance, not a physical model.
# Use exact integer rounding-cell constraints, nonnegative increments <=31*h, positive residual.
# Relaxation omits the minimum-zero, exact adaptive-step lower condition and exact-first routing.
# Opposite-answer witnesses must satisfy all routing conditions by full reserialization.
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import diags,vstack
D=diags([np.ones(N,dtype=np.int64),-np.ones(N-1,dtype=np.int64)],[0,-1],shape=(N,N),format='csr',dtype=np.int64)
A=vstack([D,-D],format='csr')
expected={(r['DUID'],r['date']):r for r in load(O/'offset_day_diagnostics_PRIVATE.csv')}
rows=[];counter=Counter();total=0;lp_calls=0
# First search simple exact integer prefix extrema; then anchored LP.
def candidate_anchors(p,l,u,a,k,which):
 e=a+k
 if which=='min':
  if e<N:anchors={0:0,a:u[a],e:max(l[e],u[a]),N:u[N]}
  else:t=min(u[N],max(l[N],u[a]));anchors={0:0,a:min(u[a],t),N:t}
 else:
  if e<N:anchors={0:0,a:l[a],e:u[e],N:max(l[N],u[e])}
  else:anchors={0:0,a:l[a],N:u[N]}
 z=list(l)
 for i,v in anchors.items():z[i]=v
 z=list(accumulate(z,max));assert all(lv<=v<=uv for lv,v,uv in zip(l,z,u)) and all(z[i]==v for i,v in anchors.items())
 y=p.copy();an=sorted(anchors.items())
 for (i,v),(j,w) in zip(an[:-1],an[1:]):
  for t in range(i,j+1):y[t]=min(w,max(v,y[t]))
 for i,v in an:y[i]=v
 return [[z[i+1]-z[i] for i in range(N)],[y[i+1]-y[i] for i in range(N)]]
def verified_alt(z,x,m,dat,a,k,t):
 # same actual offset is allowed, but not required by new payload. Test canonical encoder.
 alt=[int(v)+m for v in z];
 if len(alt)!=N or min(alt)<0 or sum(alt)<=0:return None
 tt=N*sum(alt[a:a+k])-k*sum(alt)
 if (tt>=0)==(t>=0):return None
 if offset_encode(alt)!=dat:return None
 return alt,tt

def exact_dual(res,c,b,lb,ub,shift,sign):
 Y=np.rint(res.ineqlin.marginals).astype(np.int64);L=np.rint(res.lower.marginals).astype(np.int64);U=np.rint(res.upper.marginals).astype(np.int64)
 if not (np.all(Y<=0) and np.all(L>=0) and np.all(U<=0) and np.array_equal(A.T@Y+L+U,c)):return None
 dot=lambda a,b:sum(int(i)*int(j) for i,j in zip(a,b))
 return dot(Y,b)+dot(L,lb)+dot(U,ub)+dot(c,shift)

def frozen_indices(y,a,k,mode):
 # Original fixed values preserve min, max, >8 distinct and >18 runs without assumptions about actual operational modes.
 ids=list(range(N));edges=[i for i in range(1,N) if y[i]!=y[i-1]];assert len(edges)>=18 and len(set(y))>=9
 if mode=='reverse':ids=ids[::-1];edges=edges[::-1]
 elif mode=='outside':ids.sort(key=lambda i:(a<=i<a+k,i));edges.sort(key=lambda i:(a<=i<a+k or a<=i-1<a+k,i))
 fixed={y.index(0),y.index(max(y))};distinct=set()
 for i in ids:
  if y[i] not in distinct:distinct.add(y[i]);fixed.add(i)
  if len(distinct)==9:break
 for i in edges[:18]:fixed.update((i-1,i))
 return sorted(fixed)
for key,x in d.items():
 dat=offset_encode(x);kind,dec=decode_offset(dat);day=expected[key];assert kind==day['mode'];n=0
 if kind not in ('cum','offset'):assert int(day['defined'])==int(day['offset_exact_first']);continue
 m=min(x) if kind=='offset' else 0;assert min(x)==m
 y=[v-m for v in x];p=[0]+list(accumulate(y));S=p[-1];h=int.from_bytes(dat[1:9],'little');q=[0]+list(accumulate(unpack(dat[9:],N,5)));l0,u0=dec
 l=[max(0,((2*v-1)*h+1)//2) for v in q];u=[((2*v+1)*h-1)//2 for v in q];l[0]=u[0]=0;l[-1]=max(1,l[-1]);assert all(a<=v<=b for a,v,b in zip(l,p,u))
 shift=np.array(p[1:],dtype=np.int64);lb=np.array(l[1:],dtype=np.int64)-shift;ub=np.array(u[1:],dtype=np.int64)-shift;rhs=np.r_[np.full(N,31*h,dtype=np.int64),np.zeros(N,dtype=np.int64)]-A@shift
 for k in (12,36,72):
  for a in range(N-k+1):
   L,U=bounds(l0,u0,a,k);t=N*(p[a+k]-p[a])-k*S
   if L>=0 or U<0:continue
   n+=1;total+=1;e=a+k;which='min' if t>=0 else 'max';st='UNCLASSIFIED';method='';alt=None;cert=None
   # Exact-cell relaxation gives a valid certificate even without branch constraints.
   ll,uu=bounds(l,u,a,k)
   if ll>=0:st='AFFIRMATIVE';method='exact_integer_cells';cert=ll
   elif uu<0:st='NEGATIVE';method='exact_integer_cells';cert=uu
   else:
    for z in candidate_anchors(p,l,u,a,k,which):
     alt=verified_alt(z,x,m,dat,a,k,t)
     if alt:st='AMBIGUOUS';method='prefix_construction';break
   if st=='UNCLASSIFIED':
    c=np.zeros(N,dtype=np.int64);c[e-1]+=N;c[-1]-=k
    if a:c[a-1]-=N
    sign=1 if t>=0 else -1;c*=sign
    # No branch-specific constraints in this relaxation: exact dual bound proves the entire fiber sign.
    res=linprog(c,A_ub=A,b_ub=rhs,bounds=list(zip(lb,ub)),method='highs');lp_calls+=1;assert res.success
    dual=exact_dual(res,c,rhs,lb,ub,shift,sign)
    if dual is not None and ((t>=0 and dual>=0) or (t<0 and dual>0)):
     st='AFFIRMATIVE' if t>=0 else 'NEGATIVE';method='full_relaxation_exact_dual';cert=dual*sign
    else:
     zz=np.r_[0,shift+np.rint(res.x).astype(np.int64)];alt=verified_alt(np.diff(zz),x,m,dat,a,k,t)
     if alt:st='AMBIGUOUS';method='unanchored_LP'
    # Fix one minimum and maximum; additionally freeze enough exact routing complexity if needed.
    if st=='UNCLASSIFIED':
     for anchor_mode in ('minmax','forward','reverse','outside'):
      ids=sorted({y.index(0),y.index(max(y))}) if anchor_mode=='minmax' else frozen_indices(y,a,k,anchor_mode)
      B=D[ids,:];rr=linprog(c,A_ub=A,b_ub=rhs,A_eq=B,b_eq=np.zeros(len(ids)),bounds=list(zip(lb,ub)),method='highs');lp_calls+=1;assert rr.success
      zz=np.r_[0,shift+np.rint(rr.x).astype(np.int64)];alt=verified_alt(np.diff(zz),x,m,dat,a,k,t)
      if alt:st='AMBIGUOUS';method='anchored_'+anchor_mode;break
   if st=='AMBIGUOUS':
    z,tt=alt;assert offset_encode(z)==dat and (tt>=0)!=(t>=0) and (tt==N*sum(z[a:a+k])-k*sum(z));delta=json.dumps([[i,v-x[i]] for i,v in enumerate(z) if v!=x[i]],separators=(',',':'))
   else:tt='';delta=''
   if st in ('AFFIRMATIVE','NEGATIVE'):assert (st=='AFFIRMATIVE')==(t>=0)
   counter[st]+=1;rows.append(dict(DUID=key[0],date=key[1],mode=kind,start=a,window_points=k,status=st,method=method,original_contrast=t,certified_bound=cert if cert is not None else '',alternate_contrast=tt,payload_sha256=hashlib.sha256(dat).hexdigest(),alternate_delta_json=delta))
 assert n==int(day['defined'])-int(day['offset_exact_first'])
assert total==1170 and sum(counter.values())==total
save('offset_fiber_witnesses_PRIVATE.csv',rows)
by=defaultdict(Counter)
for r in rows:by[r['DUID']][r['status']]+=1
save('offset_fiber_unit_summary.csv',[dict(DUID=u,unresolved=sum(c.values()),proven_ambiguous=c['AMBIGUOUS'],certified_affirmative=c['AFFIRMATIVE'],certified_negative=c['NEGATIVE'],unclassified=c['UNCLASSIFIED']) for u,c in sorted(by.items())])
qa=dict(status='PASS',unresolved_rechecked=total,counts=dict(counter),lp_calls=lp_calls,by_method=dict(Counter(r['method'] for r in rows)),ambiguous_identifiers=len({r['DUID'] for r in rows if r['status']=='AMBIGUOUS'}),ambiguous_unit_days=len({(r['DUID'],r['date']) for r in rows if r['status']=='AMBIGUOUS'}),scope='Exact full new payload witness or integer-relaxation certificate. Not a proof for unclassified cases. No alteration of pilot decoder results; separate stronger fiber adjudication.')
(O/'offset_fiber_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
