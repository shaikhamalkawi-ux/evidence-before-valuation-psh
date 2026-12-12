"""Run the frozen Feb/Aug 2026 protocol. No manuscript promotion.
All input archive names, hashes and admission decisions are explicit.
"""
import csv,io,zipfile,hashlib,json,datetime as dt,sys,statistics
from pathlib import Path
from decimal import Decimal
from collections import defaultdict,Counter
import numpy as np
import codec as c
import frozen_engine as f
from scipy.optimize import linprog
ROOT=Path(__file__).resolve().parent
COHORT={r['DUID']:r for r in csv.DictReader((ROOT/'cohort.csv').open())}
assert len(COHORT)==30
N=c.N; J=c.J; K=c.K
MONTHS=('2026-02','2026-08')
METHODS=('cum5','ind10','pla18','offset_exact_first')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def write_json(p,r):p.write_text(json.dumps(r,indent=2,sort_keys=True,default=str)+'\n')
def write_csv(p,rs,fields=None):
 rs=list(rs);fields=fields or (list(rs[0]) if rs else [])
 with p.open('w',newline='') as g:
  w=csv.DictWriter(g,fieldnames=fields);w.writeheader();w.writerows(rs)
def time(s):return dt.datetime.strptime(s,'%Y/%m/%d %H:%M:%S')
def month_bounds(month):
 y,m=map(int,month.split('-')); return dt.datetime(y,m,1),dt.datetime(y+(m==12),m%12+1,1)
def rows(paths,table,required):
 for p in paths:
  with zipfile.ZipFile(p) as z:
   if len(z.namelist())!=1 or not z.namelist()[0].lower().endswith('.csv'):raise ValueError(f'Unexpected members {p.name}')
   with z.open(z.namelist()[0]) as ff:
    head=None; count=0;footer=None
    for row in csv.reader(io.TextIOWrapper(ff,encoding='utf-8-sig',newline='')):
     count+=1
     if footer is not None:raise ValueError('Rows after footer')
     if len(row)>=3 and row[0]=='C' and row[1]=='END OF REPORT':footer=int(row[2]);continue
     if len(row)<4:raise ValueError('Short MMS row')
     if row[0]=='I':
      if row[2]!=table or head is not None:raise ValueError('Unexpected table or repeated header')
      head=row[4:];assert len(set(head))==len(head) and set(required)<=set(head)
     elif row[0]=='D':
      if head is None or row[2]!=table or len(row[4:])!=len(head):raise ValueError('Table/header mismatch')
      yield dict(zip(head,row[4:]))
    if head is None or footer!=count:raise ValueError(f'MMS header/footer mismatch {p.name}: {footer} != {count}')
def input_paths(manifest,folder,month):
 m=manifest[month]; assert m['status']=='ACQUIRED_COMPLETE_LISTING'
 out={}
 for key in ('SCADA','REGISTRY'):
  out[key]=[]
  for a in m['sources'][key]:
   p=folder/a['local_name'];assert p.stat().st_size==a['bytes'] and sha(p)==a['sha256'];out[key].append(p)
  assert out[key]
 return out

def extract(month,paths):
 start,end=month_bounds(month); regs=defaultdict(list)
 for r in rows(paths['REGISTRY'],'DUDETAILSUMMARY',['DUID','START_DATE','END_DATE','REGIONID','STATIONID','DISPATCHTYPE','SCHEDULE_TYPE']):
  if r['DUID'] not in COHORT:continue
  a=time(r['START_DATE']);b=time(r['END_DATE']) if r['END_DATE'] else dt.datetime.max
  if a<end and b>start:regs[r['DUID']].append((a,b,r))
 # Use R47's original whole-month single-row identity admission, not an adaptive per-day rule.
 identity={};idrows=[]
 for u,old in sorted(COHORT.items()):
  rr=regs[u];why='ADMIT'; r=rr[0][2] if len(rr)==1 else None
  if len(rr)!=1:why='HOLD_REGISTRY_MULTIPLICITY_OR_MISSING'
  elif rr[0][0]>start or rr[0][1]<end:why='HOLD_REGISTRY_COVERAGE'
  elif any(r[a]!=old[b] for a,b in [('REGIONID','region'),('STATIONID','station'),('DISPATCHTYPE','role'),('SCHEDULE_TYPE','schedule')]):why='HOLD_IDENTITY_CHANGED'
  identity[u]=why;idrows.append(dict(DUID=u,month=month,status=why,overlap_rows=len(rr),expected_region=old['region'],expected_station=old['station'],expected_role=old['role'],expected_schedule=old['schedule'],observed_region=r['REGIONID'] if r else '',observed_station=r['STATIONID'] if r else '',observed_role=r['DISPATCHTYPE'] if r else '',observed_schedule=r['SCHEDULE_TYPE'] if r else '',observed_start=r['START_DATE'] if r else '',observed_end=r['END_DATE'] if r else ''))
 dd=defaultdict(list); bad_clock=Counter()
 for r in rows(paths['SCADA'],'UNIT_SCADA',['DUID','SETTLEMENTDATE','SCADAVALUE']):
  u=r['DUID']
  if u not in COHORT:continue
  t=time(r['SETTLEMENTDATE'])-dt.timedelta(minutes=5)
  if not start<=t<end:continue
  key=u,t.date().isoformat();j=t.hour*12+t.minute//5
  if t.minute%5 or t.second:bad_clock[key]+=1;continue
  try:
   q=Decimal(r['SCADAVALUE'])*10**6
   v=int(q) if q.is_finite() and q==q.to_integral_value() and abs(q)<=10**12 else None
  except (ArithmeticError,ValueError):v=None
  dd[key].append((j,v))
 coverage=[];data={}
 for u in sorted(COHORT):
  for i in range((end-start).days):
   key=u,(start+dt.timedelta(days=i)).date().isoformat();rr=sorted(dd.get(key,[]),key=lambda t:t[0]);labels=[t[0] for t in rr];bad=sum(t[1] is None for t in rr);neg=sum(t[1] is not None and t[1]<0 for t in rr)
   why=identity[u]
   if why=='ADMIT' and (bad_clock[key] or bad or labels!=list(range(N))):why='HOLD_INCOMPLETE_DUPLICATE_OFFGRID_OR_INVALID'
   if why=='ADMIT':data[key]=[max(0,t[1]) for t in rr]
   coverage.append(dict(DUID=u,date=key[1],month=month,rows=len(rr),unique_labels=len(set(labels)),invalid=bad,offgrid=bad_clock[key],negative=neg,status=why))
 return data,idrows,coverage

def truth(x):
 p=np.r_[0,np.cumsum(np.asarray(x,dtype=np.int64))];return N*(p[J+K]-p[J])-K*p[-1]
def check_bounds(t,L,U):
 L=np.asarray(L,dtype=np.int64);U=np.asarray(U,dtype=np.int64);assert np.all(L<=t) and np.all(t<=U);r=(L>=0)|(U<0);assert np.all((L[r]>=0)==(t[r]>=0));return r

def temporal_bounds(lo,hi):
 a=np.array([c.bounds(lo,hi,int(j),int(k)) for j,k in zip(J,K)],dtype=np.int64);return a[:,0],a[:,1]
def eval_day(x):
 if not any(x):return {k:np.zeros(len(J),bool) for k in METHODS},{k:b'\0' for k in METHODS},'zero'
 a=np.asarray(x,dtype=np.int64);t=truth(x);p=np.r_[0,a.cumsum()]
 old=c.cumulative(x);_,dec=c.decode(old);L,U=temporal_bounds(*dec); rr={'cum5':check_bounds(t,L,U)}
 # Exactly frozen independent 10-min, 10-bit block comparator.
 _,L,U,size=f.get_rel(a,'ind10',2,10);rr['ind10']=check_bounds(t,L,U);s=a.reshape(-1,2).sum(axis=1);h=max(1,(int(s.max())+1022)//1023);q=(2*s+h)//(2*h);ind=b'\1'+h.to_bytes(8,'little')+c.pack(q,10);assert len(ind)==size==189
 pla=c.pla(p);l,u,_=c.decode_pla(pla);assert np.all(l<=p) and np.all(p<=u);rr['pla18']=check_bounds(t,*temporal_bounds(l,u))
 new=c.offset_encode(x);mode,dec=c.decode_offset(new)
 if mode in ('cum','offset'):
  y=[v-min(x) for v in x] if mode=='offset' else x;assert np.array_equal(t,truth(y));rr['offset_exact_first']=check_bounds(t,*temporal_bounds(*dec))
 else:assert dec==x;rr['offset_exact_first']=np.ones(len(J),bool)
 payload=dict(cum5=old,ind10=ind,pla18=pla,offset_exact_first=new);assert {len(v) for v in payload.values()}=={189}
 return rr,payload,mode

# Preserve frozen pilot candidate ordering. Exact validation of any candidate uses actual serializer.
# Additional old-code witness classification uses the same relaxation, but without exact-first route constraints.
def fiber_search(x,dat,method,unresolved):
 assert method in ('cum5','offset_exact_first');kind,dec=c.decode_offset(dat);m=min(x) if kind=='offset' else 0;y=[v-m for v in x];p=[0]+list(c.accumulate(y));S=p[-1];h=int.from_bytes(dat[1:9],'little');q=[0]+list(c.accumulate(c.unpack(dat[9:],N,5)))
 l=[max(0,((2*v-1)*h+1)//2) for v in q];u=[((2*v+1)*h-1)//2 for v in q];l[0]=u[0]=0;l[-1]=max(1,l[-1]);assert all(a<=v<=b for a,v,b in zip(l,p,u))
 shift=np.array(p[1:],dtype=np.int64);lb=np.array(l[1:],dtype=np.int64)-shift;ub=np.array(u[1:],dtype=np.int64)-shift;rhs=np.r_[np.full(N,31*h,dtype=np.int64),np.zeros(N,dtype=np.int64)]-c.A@shift
 enc=c.cumulative if method=='cum5' else c.offset_encode
 for i in np.flatnonzero(unresolved):
  a,k=int(J[i]),int(K[i]);e=a+k;t=N*(p[e]-p[a])-k*S;which='min' if t>=0 else 'max';st='UNCLASSIFIED';how='';alt=None;cert=None;proof=None
  def accept(z):
   zz=[int(v)+m for v in z];tt=N*sum(zz[a:e])-k*sum(zz)
   if len(zz)==N and min(zz)>=0 and sum(zz)>0 and (tt>=0)!=(t>=0) and enc(zz)==dat:return zz,tt
  ll,uu=c.bounds(l,u,a,k)
  if ll>=0 or uu<0:st='AFFIRMATIVE' if ll>=0 else 'NEGATIVE';how='exact_integer_cells';cert=ll if ll>=0 else uu
  if st=='UNCLASSIFIED' and method=='cum5' and len(set(x))==1 and x[a]>1:
   z=x.copy();z[a]-=1;alt=accept(z)
   if alt:st='AMBIGUOUS';how='constant_decrement'
  if st=='UNCLASSIFIED':
   for z in c.candidate_anchors(p,l,u,a,k,which):
    alt=accept(z)
    if alt:st='AMBIGUOUS';how='prefix_construction';break
  if st=='UNCLASSIFIED':
   obj=np.zeros(N,dtype=np.int64);obj[e-1]+=N;obj[-1]-=k
   if a:obj[a-1]-=N
   sign=1 if t>=0 else -1;obj*=sign
   # Store exact dual components for independent integer proof checking; failure to find one is not impossibility.
   res=linprog(obj,A_ub=c.A,b_ub=rhs,bounds=list(zip(lb,ub)),method='highs',options={'time_limit':5})
   if res.success:
    dual=c.exact_dual(res,obj,rhs,lb,ub,shift,sign)
    if dual is not None and ((t>=0 and dual>=0) or (t<0 and dual>0)):
     st='AFFIRMATIVE' if t>=0 else 'NEGATIVE';how='full_relaxation_exact_dual';cert=int(dual*sign);proof={key:[[i,int(v)] for i,v in enumerate(np.rint(ar)) if v] for key,ar in [('Y',res.ineqlin.marginals),('L',res.lower.marginals),('U',res.upper.marginals)]}
    else:
     alt=accept(np.diff(np.r_[0,shift+np.rint(res.x).astype(np.int64)]))
     if alt:st='AMBIGUOUS';how='unanchored_LP'
   if st=='UNCLASSIFIED':
    modes=('max',) if method=='cum5' else ('minmax','forward','reverse','outside')
    for md in modes:
     ids=[y.index(max(y))] if md=='max' else sorted({y.index(0),y.index(max(y))}) if md=='minmax' else c.frozen_indices(y,a,k,md)
     rr=linprog(obj,A_ub=c.A,b_ub=rhs,A_eq=c.D[ids,:],b_eq=np.zeros(len(ids)),bounds=list(zip(lb,ub)),method='highs',options={'time_limit':5})
     if rr.success:
      alt=accept(np.diff(np.r_[0,shift+np.rint(rr.x).astype(np.int64)]))
      if alt:st='AMBIGUOUS';how='anchored_'+md;break
  if st in ('AFFIRMATIVE','NEGATIVE'):assert (st=='AFFIRMATIVE')==(t>=0)
  delta=[];tt=''
  if st=='AMBIGUOUS':
   zz,tt=alt;delta=[[i,v-x[i]] for i,v in enumerate(zz) if v!=x[i]]
  yield dict(method=method,start=a,window_points=k,status=st,construction=how,original_contrast=t,certified_bound=cert if cert is not None else '',alternate_contrast=tt,payload_sha256=hashlib.sha256(dat).hexdigest(),alternate_delta_json=json.dumps(delta,separators=(',',':')),dual_json=json.dumps(proof,separators=(',',':')) if proof else '')

def aggregate(ds,ws):
 def summarize(label,r):
  keys={(d['DUID'],d['date']) for d in r};n=sum(d['defined'] for d in r);pos=sum(d['positive'] for d in r);nn=sum(d['positive'] and not d['constant'] for d in r); out=[]
  for m in METHODS:
   totals=Counter(); by=defaultdict(Counter);amb_days=set()
   for w in ws:
    key=w['DUID'],w['date']
    if w['method']==m and key in keys:
     totals[w['status']]+=1
     if w['status']=='AMBIGUOUS':by[w['DUID']]['ambiguity']+=1;amb_days.add(key)
   rr=sum(d[m+'_resolved'] for d in r);rr0=sum(d[m+'_resolved'] for d in r if not d['constant']);amb=totals['AMBIGUOUS'];hhi=sum((b['ambiguity']/amb)**2 for b in by.values()) if amb else None
   vals=[]
   for u in sorted({d['DUID'] for d in r}):
    zz=[d for d in r if d['DUID']==u];q=sum(d['defined'] for d in zz)
    if q:vals.append(sum(d[m+'_resolved'] for d in zz)/q)
   out.append(dict(scope=label,method=m,admitted_days=len(r),positive_days=pos,nonconstant_positive_days=nn,defined=n,undefined=sum(d['undefined'] for d in r),bytes=sum(d['bytes'] for d in r),resolved=rr,unresolved=n-rr,coverage=rr/n if n else '',nonconstant_coverage=rr0/(nn*747) if nn else '',equal_unit_mean=statistics.mean(vals) if vals else '',equal_unit_median=statistics.median(vals) if vals else '',gained_vs_cum5=sum(d[m+'_gained'] for d in r),lost_vs_cum5=sum(d[m+'_lost'] for d in r),unresolved_days=sum(d['defined']>d[m+'_resolved'] for d in r),proven_ambiguous=amb if m in ('cum5','offset_exact_first') else '',stronger_affirmative=totals['AFFIRMATIVE'] if m in ('cum5','offset_exact_first') else '',stronger_negative=totals['NEGATIVE'] if m in ('cum5','offset_exact_first') else '',unclassified=totals['UNCLASSIFIED'] if m in ('cum5','offset_exact_first') else '',proven_ambiguity_days=len(amb_days) if m in ('cum5','offset_exact_first') else '',ambiguity_day_fraction_positive=len(amb_days)/pos if pos and m in ('cum5','offset_exact_first') else '',proven_ambiguity_identifiers=len(by) if m in ('cum5','offset_exact_first') else '',hhi=hhi if hhi is not None else '',effective_identifiers=1/hhi if hhi else '',largest_share=max(b['ambiguity'] for b in by.values())/amb if amb else ''))
   if m in ('cum5','offset_exact_first'):assert sum(totals.values())==n-rr
  return out
 scopes=[('all',ds),('nonconstant',[d for d in ds if d['positive'] and not d['constant']]),('constant',[d for d in ds if d['constant']]),('omit_BRAEMAR5_and_BARRON-1',[d for d in ds if d['DUID'] not in ('BRAEMAR5','BARRON-1')])]
 for field in ('DUID','region','schedule','role','month'):
  for v in sorted({d[field] for d in ds}):scopes.append((field+':'+v,[d for d in ds if d[field]==v]))
 for u in sorted(COHORT):scopes.append(('leave_out:'+u,[d for d in ds if d['DUID']!=u]))
 # Filter witness ledger once per scope (small, no raw outputs).
 return [z for a,r in scopes for z in summarize(a,r)]

def run_month(month,paths,out):
 out.mkdir(parents=True,exist_ok=True);data,ident,cover=extract(month,paths);write_csv(out/'identity.csv',ident);write_csv(out/'coverage.csv',cover); ds=[];ws=[]
 for (u,date),x in sorted(data.items()):
  rr,bytes_,mode=eval_day(x);pos=int(any(x));r=dict(DUID=u,date=date,month=month,region=COHORT[u]['region'],role=COHORT[u]['role'],schedule=COHORT[u]['schedule'],positive=pos,constant=int(pos and len(set(x))==1),mode=mode,defined=747*pos,undefined=747*(1-pos),bytes=len(bytes_['cum5']),source_vector_sha256=hashlib.sha256(np.asarray(x,dtype='<i8').tobytes()).hexdigest())
  for name in METHODS:
   r[name+'_resolved']=int(rr[name].sum());r[name+'_gained']=int((rr[name]&~rr['cum5']).sum());r[name+'_lost']=int((~rr[name]&rr['cum5']).sum());r[name+'_payload_sha256']=hashlib.sha256(bytes_[name]).hexdigest()
  ds.append(r)
  if pos:
   for name in ('cum5','offset_exact_first'):
    if (~rr[name]).any():
     ws.extend(dict(DUID=u,date=date,constant=r['constant'],**w) for w in fiber_search(x,bytes_[name],name,~rr[name]))
  if len(ds)%100==0:print(month,'processed',len(ds),'days',len(ws),'fiber records',flush=True)
 write_csv(out/'days_PRIVATE.csv',ds);write_csv(out/'fibers_PRIVATE.csv',ws,fields=['DUID','date','constant','method','start','window_points','status','construction','original_contrast','certified_bound','alternate_contrast','payload_sha256','alternate_delta_json','dual_json']);summ=aggregate(ds,ws);write_csv(out/'summary.csv',summ)
 qa={'status':'PRODUCER_PASS_PENDING_INDEPENDENT','month':month,'expected_days':len(cover),'admitted_days':len(ds),'coverage':dict(Counter(r['status'] for r in cover)),'primary':[r for r in summ if r['scope'] in ('all','nonconstant','constant')],'note':'Post-fiber certificates are separate from frozen coverage. No comparator retuning; no field or economic validation.'};write_json(out/'PRODUCER_QA.json',qa);print(json.dumps(qa,indent=2),flush=True);return qa
if __name__=='__main__':
 month,inp,manifest,out=sys.argv[1:];assert month in MONTHS;run_month(month,input_paths(json.loads(Path(manifest).read_text()),Path(inp),month),Path(out))
