"""Retrospective offset-invariant exact-first temporal codec pilot on frozen R49 panel. No manuscript changes.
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

base={(r['DUID'],r['date']):r for r in load(R/'results/days.csv') if r['contract']=='cum5'}
oldhy={(r['DUID'],r['date']):r for r in load(O/'day_diagnostics_PRIVATE.csv')}
rows=[];checks=0;truth_equal=0;bytechecks=0;roundtrip=0
for key,x in d.items():
 old=encode(x);data=offset_encode(x);kind,dec=decode_offset(data);assert len(data)==int(base[key]['payload_bytes'])==len(old);bytechecks+=1
 positive=bool(sum(x));p=[0]+list(accumulate(x));S=p[-1];vmin=min(x);vmax=max(x);counts=Counter();new_h=0;old_h=0
 if positive:
  original=cumulative(x);_,(ol,ou)=decode(original);old_h=int.from_bytes(original[1:9],'little')
  if kind in ('cum','offset'):
   l,u=dec;y=[v-vmin for v in x] if kind=='offset' else x;yp=[0]+list(accumulate(y));sy=yp[-1];assert sy>0 and all(a<=v<=b for a,v,b in zip(l,yp,u));new_h=int.from_bytes(data[1:9],'little');assert new_h<=old_h
   assert data[0]!=(4 if vmin==0 else 1)
   if kind=='offset':
    assert data[1:]==cumulative(y)[1:] and min(y)==0 and (vmax-vmin+30)//31<=old_h
  else:
   assert dec==x and offset_encode(dec)==data;roundtrip+=1
   yp=p;sy=S
  for k in (12,36,72):
   for a in range(N-k+1):
    checks+=1;t=N*(p[a+k]-p[a])-k*S;ty=N*(yp[a+k]-yp[a])-k*sy;assert t==ty;truth_equal+=1
    aL,aU=bounds(ol,ou,a,k);orig_r=aL>=0 or aU<0;assert aL<=t<=aU
    if kind in ('cum','offset'):
     L,U=bounds(l,u,a,k);assert L<=ty<=U;resolved=L>=0 or U<0
     if resolved:assert (L>=0)==(t>=0)
    else:resolved=True;assert N*sum(dec[a:a+k])-k*sum(dec)==t
    counts['resolved']+=resolved;counts['orig']+=orig_r;counts['lost']+=orig_r and not resolved;counts['gained']+=resolved and not orig_r
  assert counts['orig']==int(base[key]['resolved'])
 else:assert kind=='zero'
 rows.append(dict(DUID=key[0],date=key[1],region=cohort[key[0]]['region'],schedule=cohort[key[0]]['schedule'],role=cohort[key[0]]['role'],positive=int(positive),constant=int(positive and vmax==vmin),mode=kind,defined=747*int(positive),bytes=len(data),original=int(base[key]['resolved']),exact_first=int(oldhy[key]['hybrid_resolved']),offset_exact_first=counts['resolved'],gained=counts['gained'],lost=counts['lost'],step_original=old_h,step_offset=new_h))
assert checks==482562 and truth_equal==checks and bytechecks==930
save('offset_day_diagnostics_PRIVATE.csv',rows)
def agg(label,rs):
 n=sum(r['defined'] for r in rs);a=sum(r['original'] for r in rs);b=sum(r['exact_first'] for r in rs);c=sum(r['offset_exact_first'] for r in rs);return dict(scope=label,units=len(set(r['DUID'] for r in rs)),positive_days=sum(r['positive'] for r in rs),defined=n,bytes=sum(r['bytes'] for r in rs),original=a,exact_first=b,offset_exact_first=c,original_unresolved=n-a,offset_unresolved=n-c,gained=sum(r['gained'] for r in rs),lost=sum(r['lost'] for r in rs),offset_days=sum(r['mode']=='offset' for r in rs),exact_days=sum(r['mode'] in ('RLE','palette') for r in rs),offset_pct=100*c/n if n else '')
scopes=[('all',rows),('nonconstant',[r for r in rows if r['positive'] and not r['constant']]),('constant',[r for r in rows if r['constant']]),('without_BRAEMAR5',[r for r in rows if r['DUID']!='BRAEMAR5']),('without_both',[r for r in rows if r['DUID'] not in ('BRAEMAR5','BARRON-1')])]
summary=[agg(a,r) for a,r in scopes];save('offset_scope_summary.csv',summary);units=[agg(u,[r for r in rows if r['DUID']==u]) for u in sorted(cohort)];save('offset_unit_summary.csv',units)
qa=dict(status='PASS',raw_sha256=info['sha256'],query_checks=checks,translation_identity_checks=truth_equal,byte_budget_checks=bytechecks,exact_roundtrip_days=roundtrip,scopes=summary,BARRON_1=next(r for r in units if r['scope']=='BARRON-1'),scope_note='New post-hoc temporal-only encoder; not applicable to gross/price queries without additional offset information; no new date cohort. Unresolved queries not automatically proven ambiguous in new encoder. No changes to R49.')
(O/'offset_QA.json').write_text(json.dumps(qa,indent=2)+'\n');print(json.dumps(qa,indent=2),flush=True)
