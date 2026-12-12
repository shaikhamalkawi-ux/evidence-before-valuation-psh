"""Retrospective exact-first codec pilot on frozen R49 panel. No manuscript changes.
Usage: python analyze.py <R47 extracted root> <R49 Private_QA> <output dir>
Rule fixed before evaluation: positive day 189 bytes; exact run-length or exact palette if fits; shortest format, RLE tie. Otherwise original cumulative. No outcome/identifier-based selection.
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
base={(r['DUID'],r['date']):r for r in load(R/'results/days.csv') if r['contract']=='cum5'}
old={(r['DUID'],r['date'],int(r['start']),int(r['window_points'])):r for r in load(R/'results/r47r1/unresolved_witness_audit.csv')}
new={(r['DUID'],r['date'],int(r['start']),int(r['window_points'])):r for r in load(Q/'additional_witnesses_PRIVATE.csv')};last=json.loads((Q/'FINAL_R49_CLASSIFICATION.json').read_text());assert last['necessary_abstentions']==17921
pla={(r['DUID'],r['date']):r for r in load(Q/'pla_day_results.csv')}
def orig_alts(p,l,u,a,k,which):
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
by_day=[];wc=Counter();residual=[];nchecks=0;newchecks=0;oldchecks=0
for key,x in d.items():
 p=[0]+list(accumulate(x));S=p[-1];runs,pal,b,rl,pl=forms(x);c=Counter();raw=encode(x);kind,dec=decode(raw);assert len(raw)==int(base[key]['payload_bytes']);assert (S>0)==(int(base[key]['positive'])==1)
 old_res=hy_res=0
 if not S:assert kind=='zero'
 else:
  orig=cumulative(x);_,(l,u)=decode(orig);assert all(a<=v<=b for a,v,b in zip(l,p,u))
  if kind=='cum':assert raw==orig and dec==(l,u)
  else:assert dec==x and encode(dec)==raw
  for k in (12,36,72):
   for a in range(N-k+1):
    nchecks+=1;truth=N*(p[a+k]-p[a])-k*S;L,U=bounds(l,u,a,k);assert L<=truth<=U;old_r=L>=0 or U<0
    if old_r:assert (L>=0)==(truth>=0)
    else:
     row=old[*key,a,k];assert int(row['truth'])==truth and int(row['lower'])==L and int(row['upper'])==U
     if len(pal)==1:status='constant'
     elif int(row['opposite_same_payload']):status='old_nonconstant'
     elif new[*key,a,k]['status']=='VERIFIED':status='new_nonconstant'
     else:status='certified_one'
     c[status]+=1
     if kind=='cum' and status in ('old_nonconstant','new_nonconstant'):
      if status=='new_nonconstant':
       alt=x.copy();r=new[*key,a,k];assert hashlib.sha256(orig).hexdigest()==r['payload_sha256']
       for i,v in json.loads(r['alternative_delta_json']):alt[i]+=v
       alts=[alt];newchecks+=1
      else:alts=orig_alts(p,l,u,a,k,'min' if truth>=0 else 'max');oldchecks+=1
      old_ok=False;hy_ok=False
      for alt in alts:
       if min(alt)<0 or sum(alt)<=0:continue
       t2=N*sum(alt[a:a+k])-k*sum(alt)
       if cumulative(alt)==orig and (t2>=0)!=(truth>=0):
        old_ok=True
        if encode(alt)==raw:hy_ok=True
      assert old_ok,(key,a,k,status)
      if hy_ok:c['hybrid_proven']+=1
      else:residual.append(dict(DUID=key[0],date=key[1],start=a,window_points=k,reason='retained alternatives now use exact branch'))
    hy_r=old_r or kind!='cum';old_res+=int(old_r);hy_res+=int(hy_r)
    if kind!='cum':assert N*sum(dec[a:a+k])-k*sum(dec)==truth
  assert old_res==int(base[key]['resolved']) and sum(c[t] for t in ('constant','old_nonconstant','new_nonconstant','certified_one'))==747-old_res
 wc.update(c)
 by_day.append(dict(DUID=key[0],date=key[1],region=cohort[key[0]]['region'],schedule=cohort[key[0]]['schedule'],role=cohort[key[0]]['role'],positive=int(S>0),distinct=len(pal),runs=len(runs),mode=kind,bytes=len(raw),defined=747*int(S>0),baseline_resolved=old_res,hybrid_resolved=hy_res,pla_resolved=int(pla[key]['pla_resolved']),constant_proven=c['constant'],nonconstant_proven=c['old_nonconstant']+c['new_nonconstant'],stronger_bound_one=c['certified_one'],hybrid_proven=c['hybrid_proven']))
assert nchecks==482562 and wc['constant']==14940 and wc['old_nonconstant']==848 and wc['new_nonconstant']==2133 and wc['certified_one']==1
save('day_diagnostics_PRIVATE.csv',by_day)
def agg(label,rows):
 n=sum(r['defined'] for r in rows);pos=[r for r in rows if r['positive']];non=[r for r in pos if r['distinct']>1];nc=sum(r['nonconstant_proven'] for r in rows);hy=sum(r['hybrid_resolved'] for r in rows);orig=sum(r['baseline_resolved'] for r in rows)
 return dict(scope=label,units=len(set(r['DUID'] for r in rows)),positive_units=len(set(r['DUID'] for r in pos)),positive_days=len(pos),nonconstant_days=len(non),defined=n,constant_proven=sum(r['constant_proven'] for r in rows),nonconstant_proven=nc,nonconstant_witness_units=len(set(r['DUID'] for r in non if r['nonconstant_proven'])),nonconstant_witness_days=sum(r['nonconstant_proven']>0 for r in non),nonconstant_proven_pct=round(100*nc/sum(r['defined'] for r in non),8) if non else '',baseline_resolved=orig,hybrid_resolved=hy,pla_resolved=sum(r['pla_resolved'] for r in rows),gain=hy-orig,hybrid_unresolved=n-hy,hybrid_proven=sum(r['hybrid_proven'] for r in rows),bytes=sum(r['bytes'] for r in rows),exact_positive_days=sum(r['positive'] and r['mode']!='cum' for r in rows),exact_rle_days=sum(r['mode']=='RLE' for r in rows),exact_palette_days=sum(r['mode']=='palette' for r in rows))
scopes=[('all',by_day),('positive_nonconstant',[r for r in by_day if r['positive'] and r['distinct']>1]),('positive_constant',[r for r in by_day if r['positive'] and r['distinct']==1]),('without_BRAEMAR5',[r for r in by_day if r['DUID']!='BRAEMAR5']),('without_BARRON-1',[r for r in by_day if r['DUID']!='BARRON-1']),('without_both',[r for r in by_day if r['DUID'] not in ('BRAEMAR5','BARRON-1')])]
summary=[agg(a,r) for a,r in scopes];save('scope_summary.csv',summary)
units=[agg(u,[r for r in by_day if r['DUID']==u]) for u in sorted(cohort)];save('unit_summary.csv',units)
strata=[agg(f'{col}={v}',[r for r in by_day if r[col]==v]) for col in ['region','schedule','role'] for v in sorted(set(r[col] for r in by_day))];save('strata_summary.csv',strata)
loo=[agg('omit_'+u,[r for r in by_day if r['DUID']!=u]) for u in sorted(cohort)];save('leave_one_identifier_out.csv',loo)
if residual:save('residual_witness_recheck_PRIVATE.csv',residual)
assert summary[0]['baseline_resolved']==464640 and summary[0]['bytes']==122378 and summary[0]['pla_resolved']==461879 and summary[0]['gain']>=14940
macro=[float(r['nonconstant_proven_pct']) for r in units if r['nonconstant_proven_pct']!=''];counts=[r['nonconstant_proven'] for r in units if r['nonconstant_proven']];hhi=sum((n/sum(counts))**2 for n in counts);res=dict(status='PASS',raw_sha256=info['sha256'],query_checks=nchecks,day_rows=len(by_day),reencoded_new_nonconstant_witnesses=newchecks,reencoded_old_nonconstant_witnesses=oldchecks,retained_same_hybrid_payload_witnesses=wc['hybrid_proven'],fallback_witnesses_not_reestablished=len(residual),macro_nonconstant_proven_pct=statistics.mean(macro),median_nonconstant_proven_pct=statistics.median(macro),nonconstant_witness_HHI=hhi,effective_witness_identifiers=1/hhi,scopes=summary,scope_note='Same archived Jan 2026 cohort, post-hoc codec pilot; no independent temporal or physical validation. Positive-part point records, ties affirmative; byte budget excludes metadata/transport as prior. No change to R49.')
(O/'QA.json').write_text(json.dumps(res,indent=2)+'\n');print(json.dumps(res,indent=2),flush=True)
