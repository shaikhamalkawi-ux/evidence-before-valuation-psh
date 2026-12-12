"""Independent source read, encoding and bound/witness verification for the holdout.
Does not import the producer or its serialization functions. No empirical promotion.
"""
import csv,io,zipfile,hashlib,json,datetime as dt,sys,statistics,struct
from pathlib import Path
from decimal import Decimal
from collections import defaultdict,Counter
from itertools import accumulate
import numpy as np
import independent_codec as v
ROOT=Path(__file__).resolve().parent
N=288; J=v.J; K=v.K
METHODS=('cum5','ind10','pla18','offset_exact_first')
COHORT={r['DUID']:r for r in csv.DictReader((ROOT/'cohort.csv').open())}
sha=lambda x:hashlib.sha256(x).hexdigest()
def dicts(p):return list(csv.DictReader(p.open()))
def read_records(paths,table,keys):
 for path in paths:
  with zipfile.ZipFile(path) as z,z.open(z.namelist()[0]) as ff:
   n=0;idx=None;endcount=None
   for r in csv.reader(io.TextIOWrapper(ff,encoding='utf-8-sig',newline='')):
    n+=1
    if r[:2]==['C','END OF REPORT']:endcount=int(r[2]);continue
    assert endcount is None
    if r[0]=='I':assert r[2]==table;idx=[r.index(s) for s in keys]
    elif r[0]=='D':assert r[2]==table and idx is not None;yield tuple(r[i] for i in idx)
   assert endcount==n and idx is not None

def get_data(month,paths):
 yr,mo=map(int,month.split('-'));start=dt.datetime(yr,mo,1);end=dt.datetime(yr+(mo==12),mo%12+1,1)
 parse=lambda x:dt.datetime.fromisoformat(x.replace('/','-'))
 rmap=defaultdict(list)
 for u,a,b,reg,station,role,sched in read_records(paths['REGISTRY'],'DUDETAILSUMMARY',['DUID','START_DATE','END_DATE','REGIONID','STATIONID','DISPATCHTYPE','SCHEDULE_TYPE']):
  if u in COHORT:
   l=parse(a);h=parse(b) if b else dt.datetime.max
   if l<end and h>start:rmap[u].append((l,h,(reg,station,role,sched)))
 statuses={}
 for u in COHORT:
  r=rmap[u];old=COHORT[u]
  if len(r)!=1:s='HOLD_REGISTRY_MULTIPLICITY_OR_MISSING'
  elif not r[0][0]<=start<end<=r[0][1]:s='HOLD_REGISTRY_COVERAGE'
  elif r[0][2]!=tuple(old[k] for k in ('region','station','role','schedule')):s='HOLD_IDENTITY_CHANGED'
  else:s='ADMIT'
  statuses[u]=s
 vals=defaultdict(dict);nrows=Counter();bad=Counter();off=Counter();neg=Counter()
 for u,t,s in read_records(paths['SCADA'],'UNIT_SCADA',['DUID','SETTLEMENTDATE','SCADAVALUE']):
  if u not in COHORT:continue
  tm=parse(t)-dt.timedelta(minutes=5)
  if not start<=tm<end:continue
  key=u,tm.date().isoformat();j=tm.hour*12+tm.minute//5
  if tm.minute%5 or tm.second:off[key]+=1;continue
  nrows[key]+=1
  try:
   a=Decimal(s)*1000000; assert a.is_finite() and a==int(a) and abs(a)<=10**12; a=int(a)
  except (ValueError,ArithmeticError,AssertionError):a=None;bad[key]+=1
  neg[key]+=int(a is not None and a<0);vals[key][j]=a
 data={};cov={}
 for u in COHORT:
  for i in range((end-start).days):
   key=u,(start+dt.timedelta(days=i)).date().isoformat();reason=statuses[u];d=vals[key]
   if reason=='ADMIT' and (nrows[key]!=N or set(d)!=set(range(N)) or bad[key] or off[key]):reason='HOLD_INCOMPLETE_DUPLICATE_OFFGRID_OR_INVALID'
   if reason=='ADMIT':data[key]=[max(0,d[j]) for j in range(N)]
   cov[key]=(reason,nrows[key],len(d),bad[key],off[key],neg[key])
 return data,cov,statuses

def scalar_truth(x,a,k):return N*sum(x[a:a+k])-k*sum(x)
def encode_old(x):
 if not any(x):return b'\0'
 h=max(1,(max(x)+30)//31);p=[0]+list(accumulate(x));q=[(2*s+h)//(2*h) for s in p];return struct.pack('<BQ',1,h)+v.bitstream([b-a for a,b in zip(q[:-1],q[1:])],5)
def encode_ind(x):
 s=[x[i]+x[i+1] for i in range(0,N,2)];h=max(1,(max(s)+1022)//1023);q=[(2*z+h)//(2*h) for z in s];return struct.pack('<BQ',1,h)+v.bitstream(q,10)
def ind_bounds(dat):
 h=struct.unpack_from('<Q',dat,1)[0];bits=np.unpackbits(np.frombuffer(dat[9:],dtype=np.uint8),bitorder='little').reshape(144,10);q=bits@np.array([1<<i for i in range(10)],dtype=np.int64);l=np.maximum(0,((2*q-1)*h+1)//2);u=((2*q+1)*h)//2
 # Full inside, full outside, and straddling blocks; sharp under original independent-block family.
 b0=np.arange(144)*2;b1=b0+2;over=np.maximum(0,np.minimum((J+K)[:,None],b1)-np.maximum(J[:,None],b0));kk=K[:,None]
 lo=np.where(over==2,(N-kk)*l,-kk*u).sum(axis=1);hi=np.where(over==0,-kk*l,(N-kk)*u).sum(axis=1);return lo,hi

def pla_scalar(x):
 P=[0]+list(accumulate(x));knots=[0,N]
 # Separate scalar implementation from R49 verification.
 for _ in range(17):
  m=-1;denbest=1;idx=None
  for i,j in zip(knots[:-1],knots[1:]):
   den=j-i
   for k in range(i+1,j):
    a=abs(den*P[k]-(j-k)*P[i]-(k-i)*P[j])
    if a*denbest>m*den:m,denbest,idx=a,den,k
  knots=sorted(knots+[idx])
 err=0;lo=[0]*(N+1);hi=lo.copy()
 for i,j in zip(knots[:-1],knots[1:]):
  den=j-i
  for k in range(i+1,j):err=max(err,(abs(den*P[k]-(j-k)*P[i]-(k-i)*P[j])+den-1)//den)
 dat=struct.pack('<BQ',1,err)+b''.join(struct.pack('<HQ',i,P[i]) for i in knots[1:])
 for i,j in zip(knots[:-1],knots[1:]):
  den=j-i
  for k in range(i,j+1):
   z=(j-k)*P[i]+(k-i)*P[j];lo[k]=max(0,-((-z)//den)-err);hi[k]=z//den+err
  lo[i]=hi[i]=P[i];lo[j]=hi[j]=P[j]
 lo=np.array(list(accumulate(lo,max)),dtype=np.int64);hi=np.array(list(accumulate(hi[::-1],min))[::-1],dtype=np.int64)
 assert lo[-1]==hi[-1]==P[-1] and np.all(lo<=P) and np.all(P<=hi)
 return dat,(N*np.maximum(0,lo[J+K]-hi[J])-K*P[-1],N*(hi[J+K]-lo[J])-K*P[-1])

def resolve(t,l,u):
 assert np.all(l<=t) and np.all(t<=u);ok=(l>=0)|(u<0);assert np.all((l[ok]>=0)==(t[ok]>=0));return ok

def independently_evaluate(x):
 if not any(x):return {m:b'\0' for m in METHODS},{m:np.zeros(747,bool) for m in METHODS},'zero'
 p=np.r_[0,np.cumsum(x,dtype=np.int64)];t=N*(p[J+K]-p[J])-K*p[-1];old=encode_old(x);ind=encode_ind(x);pla,plab=pla_scalar(x);new,mode,y=v.enc(x)
 if mode in ('RLE','palette'):
  n=new[1]
  if new[0]==2:
   z=[];prev=0
   for end,val in struct.iter_unpack('<HQ',new[2:2+10*n]):z.extend([val]*(end-prev));prev=end
   assert prev==N and not any(new[2+10*n:])
  else:
   pal=struct.unpack_from('<'+'Q'*n,new,2);b=(n-1).bit_length();pos=2+8*n;nb=(N*b+7)//8
   idx=np.unpackbits(np.frombuffer(new[pos:pos+nb],dtype=np.uint8),bitorder='little')[:N*b].reshape(N,b)@np.array([1<<i for i in range(b)],dtype=np.int64) if b else np.zeros(N,dtype=np.int64)
   z=[pal[i] for i in idx];assert not any(new[pos+nb:])
  assert z==x;cert=np.ones(747,bool)
 else:
  ll,uu=v.prefix_bounds(new);P=np.r_[0,np.cumsum(y,dtype=np.int64)];assert np.all(ll<=P) and np.all(P<=uu);assert np.array_equal(t,N*(P[J+K]-P[J])-K*P[-1]);cert=resolve(t,*v.window_bounds(ll,uu))
 payload=dict(cum5=old,ind10=ind,pla18=pla,offset_exact_first=new);assert {len(b) for b in payload.values()}=={189}
 masks=dict(cum5=resolve(t,*v.window_bounds(*v.prefix_bounds(old))),ind10=resolve(t,*ind_bounds(ind)),pla18=resolve(t,*plab),offset_exact_first=cert)
 return payload,masks,mode

def exact_fiber_proof(x,raw,r):
 a,k=int(r['start']),int(r['window_points']);e=a+k;original=scalar_truth(x,a,k);assert original==int(r['original_contrast']) and sha(raw)==r['payload_sha256'];st=r['status'];m=r['method']
 if st=='AMBIGUOUS':
  d=json.loads(r['alternate_delta_json']);alt=x.copy();assert len({j for j,z in d})==len(d)
  for j,z in d:assert 0<=j<N and isinstance(z,int);alt[j]+=z
  assert min(alt)>=0 and sum(alt)>0;altbytes=encode_old(alt) if m=='cum5' else v.enc(alt)[0];t=scalar_truth(alt,a,k);assert raw==altbytes and t==int(r['alternate_contrast']) and (t>=0)!=(original>=0);return st
 if st=='UNCLASSIFIED':return st
 assert st in ('AFFIRMATIVE','NEGATIVE') and (st=='AFFIRMATIVE')==(original>=0)
 # Independent exact half-open rounding-cell relaxation.
 h=struct.unpack_from('<Q',raw,1)[0];bits=np.unpackbits(np.frombuffer(raw[9:],dtype=np.uint8),bitorder='little').reshape(N,5);q=[0]+list(accumulate(map(int,bits@np.array([1,2,4,8,16],dtype=np.int64))));l=[max(0,((2*z-1)*h+1)//2) for z in q];u=[((2*z+1)*h-1)//2 for z in q];l[0]=u[0]=0;l[-1]=max(l[-1],1)
 if r['construction']=='exact_integer_cells':
  if e<N:L=N*max(0,l[e]-u[a])-k*u[N];U=N*(u[e]-l[a])-k*max(l[N],u[e])
  else:s=min(u[N],max(l[N],u[a]));L=(N-k)*s-N*min(u[a],s);U=(N-k)*u[N]-N*l[a]
  bound=L if st=='AFFIRMATIVE' else U
 else:
  assert r['construction']=='full_relaxation_exact_dual';d=json.loads(r['dual_json']);Y=[0]*(2*N);L=[0]*N;U=[0]*N
  for name,arr in [('Y',Y),('L',L),('U',U)]:
   assert len({j for j,z in d[name]})==len(d[name]);
   for j,z in d[name]:assert 0<=j<len(arr) and isinstance(z,int);arr[j]=z
  assert max(Y)<=0 and min(L)>=0 and max(U)<=0
  obj=[0]*N;obj[e-1]+=N;obj[-1]-=k
  if a:obj[a-1]-=N
  sign=1 if st=='AFFIRMATIVE' else -1;obj=[sign*z for z in obj]
  Z=[Y[j]-Y[N+j] for j in range(N)];lhs=[Z[j]-(Z[j+1] if j+1<N else 0)+L[j]+U[j] for j in range(N)];assert lhs==obj
  # Undo the translated-prefix dual by exact algebra; direct unshifted b=(31h,0), boxes l,u.
  dual=sum(Y[:N])*31*h+sum(z*b for z,b in zip(L,l[1:]))+sum(z*b for z,b in zip(U,u[1:]));bound=sign*dual
 assert bound==int(r['certified_bound']) and (bound>=0 if st=='AFFIRMATIVE' else bound<0);return st

def verify(month,paths,out):
 data,cov,ids=get_data(month,paths);reported={(r['DUID'],r['date']):r for r in dicts(out/'coverage.csv')};assert set(cov)==set(reported)
 for key,expected in cov.items():
  r=reported[key];assert expected==(r['status'],*[int(r[k]) for k in ('rows','unique_labels','invalid','offgrid','negative')]),key
 assert {r['DUID']:r['status'] for r in dicts(out/'identity.csv')}==ids
 days={(r['DUID'],r['date']):r for r in dicts(out/'days_PRIVATE.csv')};assert set(days)==set(data)
 wr=dicts(out/'fibers_PRIVATE.csv');wm={(r['DUID'],r['date'],r['method'],int(r['start']),int(r['window_points'])):r for r in wr};assert len(wr)==len(wm);seen=set();qa=Counter();stcounts=defaultdict(Counter)
 for key,x in sorted(data.items()):
  dat,rr,mode=independently_evaluate(x);r=days[key];pos=int(any(x));assert r['mode']==mode and int(r['positive'])==pos and int(r['defined'])==747*pos and int(r['undefined'])==747*(1-pos) and int(r['constant'])==int(pos and len(set(x))==1);assert sha(np.asarray(x,dtype='<i8').tobytes())==r['source_vector_sha256']
  for name in METHODS:
   assert sha(dat[name])==r[name+'_payload_sha256'] and len(dat[name])==int(r['bytes']) and int(rr[name].sum())==int(r[name+'_resolved'])
   assert int((rr[name]&~rr['cum5']).sum())==int(r[name+'_gained']) and int((~rr[name]&rr['cum5']).sum())==int(r[name+'_lost']);qa['defined_query_checks']+=747*pos;qa['payload_checks']+=1
  if pos:
   for name in ('cum5','offset_exact_first'):
    for i in np.flatnonzero(~rr[name]):
     wk=(*key,name,int(J[i]),int(K[i]));assert wk in wm and wk not in seen;seen.add(wk);st=exact_fiber_proof(x,dat[name],wm[wk]);stcounts[name][st]+=1
  qa['admitted_days']+=1
  if qa['admitted_days']%100==0:print(month,'independent',qa['admitted_days'],'days',flush=True)
 assert len(seen)==len(wr)
 # Recompute primary and stratified count summaries from the independently verified rows.
 for s in dicts(out/'summary.csv'):
  name=s['method'];scope=s['scope'];rs=list(days.values())
  if scope=='nonconstant':rs=[r for r in rs if int(r['positive']) and not int(r['constant'])]
  elif scope=='constant':rs=[r for r in rs if int(r['constant'])]
  elif scope=='omit_BRAEMAR5_and_BARRON-1':rs=[r for r in rs if r['DUID'] not in ('BRAEMAR5','BARRON-1')]
  elif scope.startswith('leave_out:'):rs=[r for r in rs if r['DUID']!=scope.split(':',1)[1]]
  elif scope!='all':field,val=scope.split(':',1);rs=[r for r in rs if r[field]==val]
  assert len(rs)==int(s['admitted_days']);assert sum(int(r['defined']) for r in rs)==int(s['defined']);assert sum(int(r[name+'_resolved']) for r in rs)==int(s['resolved']);assert sum(int(r['bytes']) for r in rs)==int(s['bytes']);assert int(s['defined'])-int(s['resolved'])==int(s['unresolved'])
  if name in ('cum5','offset_exact_first'):
   keys={(r['DUID'],r['date']) for r in rs};subset=[w for w in wr if w['method']==name and (w['DUID'],w['date']) in keys];cnt=Counter(w['status'] for w in subset);assert len(subset)==int(s['unresolved'])
   for st,k in [('AMBIGUOUS','proven_ambiguous'),('AFFIRMATIVE','stronger_affirmative'),('NEGATIVE','stronger_negative'),('UNCLASSIFIED','unclassified')]:assert cnt[st]==int(s[k])
   u=Counter(w['DUID'] for w in subset if w['status']=='AMBIGUOUS');n=sum(u.values());ad=len({(w['DUID'],w['date']) for w in subset if w['status']=='AMBIGUOUS'});assert ad==int(s['proven_ambiguity_days']);pd=sum(int(r['positive']) for r in rs)
   if pd:assert abs(ad/pd-float(s['ambiguity_day_fraction_positive']))<1e-12
   if n:assert abs(sum(z*z for z in u.values())/n**2-float(s['hhi']))<1e-12
  qa['summary_rows_checked']+=1
 ans={'status':'PASS_INDEPENDENT_EXECUTION' if data else 'HOLD_NO_ADMITTED_DAYS','month':month,**qa,'coverage_rows':len(cov),'fiber_classification':{k:dict(s) for k,s in stcounts.items()},'note':'No result promoted; unclassified cases retained; no physical counterfactual.'};(out/'INDEPENDENT_QA.json').write_text(json.dumps(ans,indent=2)+'\n');print(ans,flush=True);return ans
if __name__=='__main__':
 month,inp,manifest,out=sys.argv[1:];folder=Path(inp);m=json.loads(Path(manifest).read_text())[month];paths={}
 assert m['status']=='ACQUIRED_COMPLETE_LISTING'
 for key in ('SCADA','REGISTRY'):
  paths[key]=[]
  for r in m['sources'][key]:
   p=folder/r['local_name'];assert p.stat().st_size==r['bytes'] and sha(p.read_bytes())==r['sha256'];paths[key].append(p)
 verify(month,paths,Path(out))
