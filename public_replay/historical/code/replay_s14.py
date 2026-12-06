"""Historical July S14 replay on recovered official source bytes, using the archived R47 frozen encoding engine.
No new selection of method, workload, budget, or parameter. Original R46 executables not recovered.
"""
import sys,csv,argparse,json,collections,hashlib
from pathlib import Path
from fractions import Fraction as F
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--frozen-dir',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(a.frozen_dir));import frozen_engine as eng
A=np.load(a.cohort);M=A['metadata'];Y=A['y'];P=A['rrp'];ROP=A['rop'];X=10**6;N=288;J=eng.J;K=eng.K;aligned=J%3==0;assert aligned.sum()==251
idx=[i for i,r in enumerate(M) if r[3]!='load' and r[1]!='2022-07-05'];assert len(idx)==480
ranks=collections.Counter();rows=[];detail=[];moment_rows=[];cross=collections.Counter();byday={};checks=[]
def ck(label,actual,expected):checks.append({'check':label,'actual':actual,'expected':expected,'pass':actual==expected})
def exact_rank(rows):
 basis=[]
 for rr in rows:
  v=list(map(F,map(int,rr)))
  for j,u in basis:
   z=v[j]
   if z:v=[x-z*y for x,y in zip(v,u)]
  j=next((i for i,x in enumerate(v) if x),None)
  if j is not None:
   v=[x/v[j] for x in v];basis.append((j,v))
 return len(basis)
def released_count(l,u,truth):
 assert np.all(l<=truth)&np.all(truth<=u);r=(l>=0)|(u<0);assert np.all((l<0)|(truth>=0)) and np.all((u>=0)|(truth<0));return int(r[aligned].sum()),int(r[~aligned].sum()),int(r.sum())
def joint_release(x,w=24):
 c=x.reshape(-1,w);s=c.sum(1);l=np.maximum(0,2*X*((c.min(1)+X)//(2*X))-X);u=2*X*((c.max(1)+X)//(2*X))+X;mu=2*X*((s+w*X)//(w*2*X));A=np.maximum(w*l,w*(mu-X));B=np.minimum(w*u,w*(mu+X));assert np.all(A<=s)&np.all(s<=B);return A,B,l,u
# Aggregate exact comparison and per-day ledger.
for k,i in enumerate(idx):
 u,day,region,cl=map(str,M[i]);x=np.maximum(0,Y[i]);pr=P[i];o=ROP[i];S=int(x.sum());key=(u,day);pos=S>0;setid=1 if day>='2022-07-12' else 2
 row={'DUID':u,'date':day,'region':region,'class':cl,'set':setid,'positive':int(pos)};cross['days']+=1;cross['positive']+=pos;cross['negative_raw']+=int((Y[i]<0).sum());cross[f'identical_RRP_ROP_set{setid}']+=int(np.array_equal(pr,o));cross['positive_price_stage']+=sum(int(a)*int(b) for a,b in zip(pr-o,x))>0
 if not pos:
  for rel in ('daily_total','joint2h_total','exact2h','exact1h','exact30m','range2h','range1h'):
   row[rel+'_grid']=0;row[rel+'_quarter']=4;row[rel+'_bytes']=1
  row.update(moment_scalars=1,joint_domain_quarter=4,rank=0);ranks[0]+=1
 else:
  c=np.r_[0,x.cumsum()];truth=N*(c[J+K]-c[J])-K*S
  qj=np.array([0,72,144,216]);qk=np.array([72]*4);tq=N*(c[qj+qk]-c[qj])-qk*S
  # exact rank of five source-known coefficient rows, independent of the hidden x.
  h=(pr>=200*eng.P).astype(np.int64);j=np.repeat(pr.reshape(-1,12).sum(1),12);rank=exact_rank([np.ones(N,dtype=np.int64),pr,h,j,o]);ranks[rank]+=1;row['rank']=rank;row['moment_scalars']=rank
  row.update(daily_total_grid=0,daily_total_quarter=0,daily_total_bytes=9)
  aa,bb,l,u0=joint_release(x)
  for typ in ('domain','total'):
   L,U,_=eng.ind['bounds'](24,aa,bb,l,u0,S if typ=='total' else None,k=qk,j=qj);assert np.all(L<=tq)&np.all(tq<=U);row['joint_'+typ+'_quarter']=int(((L>=0)|(U<0)).sum())
  L,U,_=eng.ind['bounds'](24,aa,bb,l,u0,S);row['joint2h_total_grid']=released_count(L,U,truth)[0];row['joint2h_total_quarter']=row['joint_total_quarter'];row['joint2h_total_bytes']=153
  for name,w,kind in [('exact2h',24,'exact'),('exact1h',12,'exact'),('exact30m',6,'exact'),('range2h',24,'range'),('range1h',12,'range')]:
   rel=eng.ind['release'](x,w,kind,0);L,U,_=eng.ind['bounds'](w,*rel[:5]);v=released_count(L,U,truth);Lq,Uq,_=eng.ind['bounds'](w,*rel[:5],k=qk,j=qj);assert np.all(Lq<=tq)&np.all(tq<=Uq)
   row[name+'_grid']=v[0];row[name+'_quarter']=int(((Lq>=0)|(Uq<0)).sum());row[name+'_bytes']=rel[-1];row[name+'_native_aligned']=v[0];row[name+'_native_offgrid']=v[1];row[name+'_native_all']=v[2]
  # 15-min fixed 16-bit (and exact daily total sensitivity) and exact 15-min.
  rel=eng.ind['release'](x,3,'fixed',16);L,U,_=eng.ind['bounds'](3,*rel[:5]);v=released_count(L,U,truth);row.update(fixed15_aligned=v[0],fixed15_offgrid=v[1],fixed15_all=v[2],fixed15_bytes=rel[-1]);Lt,Ut,_=eng.ind['bounds'](3,*rel[:4],S);row['fixed15_total_grid']=released_count(Lt,Ut,truth)[0]
 # same preserved frozen release engine for prior and EXT1 workloads. Explicitly call historical July input, not 2026 cohort selection.
 r=eng.evaluate_day(x,pr);d={v['contract']:v for v in r}
 for name,w,b in eng.SPECS:
  if pos:
   rel,L,U,size=eng.get_rel(x,name,w,b);v=released_count(L,U,truth)
  else:v=(0,0,0)
  row.update({name+'_aligned':v[0],name+'_offgrid':v[1],name+'_all':v[2],name+'_bytes':d[name]['payload_bytes'],name+'_price':d[name]['price_resolved'],name+'_price_undefined':d[name]['price_undefined']})
  assert v[2]==d[name]['resolved'];detail.append(dict(DUID=u,date=day,region=region,dispatch_class=cl,**d[name]))
 row['hindsight_all']=max(row[n+'_all'] for n in ('ind5','ind10','ind15'));row['hindsight_price']=max(row[n+'_price'] for n in ('ind5','ind10','ind15'))
 row['tailored_bytes']=25 if pos else 1;row['tailored_price']=7 if pos else 3
 if not pos:
  for s in ('exact2h','exact1h','exact30m','range2h','range1h'):
   for w in ('aligned','offgrid','all'):row[s+'_native_'+w]=0
  row.update(fixed15_aligned=0,fixed15_offgrid=0,fixed15_all=0,fixed15_bytes=1,fixed15_total_grid=0,joint_total_quarter=4)
 rows.append(row)
 if k%100==99:print('Evaluated',k+1,flush=True)
# Table-level aggregate recovery.
sumv=lambda key:sum(r.get(key,0) for r in rows)
ck('positive days',cross['positive'],363);ck('negative raw transformed',cross['negative_raw'],2);ck('ranks',{str(k):v for k,v in sorted(ranks.items())},{'0':117,'3':34,'4':324,'5':5});ck('fixed-workload scalar count',sumv('moment_scalars'),1540);ck('identical price vectors by date set',[cross['identical_RRP_ROP_set1'],cross['identical_RRP_ROP_set2']],[304,152]);ck('positive strict price-stage answers',cross['positive_price_stage'],0)
ck('S37 joint/domain quarters',sumv('joint_domain_quarter'),1684);ck('S37 joint/total quarters',sumv('joint_total_quarter'),1734)
S38={'daily_total':(3384,468,0),'joint2h_total':(55656,1734,66798),'exact2h':(35328,1920,43255),'exact1h':(70176,1920,60741),'exact30m':(139872,1920,77133),'range2h':(70176,1920,70854),'range1h':(139872,1920,81172)}
for n,e in S38.items():ck('S38 '+n,(sumv(n+'_bytes'),sumv(n+'_quarter'),sumv(n+'_grid')),e)
for n,e in [('exact1h',(60741,99056,159797)),('range2h',(70854,139079,209933))]:ck('S39 '+n,tuple(sumv(n+'_native_'+k) for k in ('aligned','offgrid','all')),e)
ck('S39 fixed15',tuple(sumv('fixed15_'+k) for k in ('aligned','offgrid','all')),(83451,137200,220651));ck('S14.4 fixed15 plus total',sumv('fixed15_total_grid'),84479)
for n,e in [('ind5',(75965,150134,226099)),('ind10',(79092,156031,235123)),('ind15',(85796,139260,225056)),('cum5',(83820,165601,249421))]:ck('S39/S40 '+n,tuple(sumv(n+'_'+k) for k in ('aligned','offgrid','all')),e);ck('same budget '+n,sumv(n+'_bytes'),68724)
# Recover the other two cumulative resolutions, with the original identical block widths and bit widths.
for w,b,e in [(2,10,(79828,157452,237280)),(3,15,(85835,139264,225099))]:
 v=np.zeros(3,dtype=np.int64)
 for i in idx:
  x=np.maximum(0,Y[i]);S=int(x.sum());
  if not S:continue
  p=np.r_[0,x.cumsum()];truth=N*(p[J+K]-p[J])-K*S;l,u,size,h=eng.cum['release'](x,w,b);L,U=eng.cum['bounds'](l,u);v+=released_count(L,U,truth)
 ck('S40 cum'+str(w*5),tuple(map(int,v)),e)
rr=[r for r in rows if r['positive']];ck('hindsight time total',sumv('hindsight_all'),236858)
for base,e in [('ind10_all',(341,21,1)),('hindsight_all',(340,21,2)),('ind5_all',(342,21,0))]:
 d=[r['cum5_all']-r[base] for r in rr];ck('paired '+base,(sum(v>0 for v in d),sum(v==0 for v in d),sum(v<0 for v in d)),e)
for n,e in [('ind5',2866),('ind10',2841),('ind15',2808),('cum5',2890),('hindsight',2870),('tailored',2892)]:ck('S42 '+n,sumv(n+'_price'),e)
ck('tailored payload bytes',sumv('tailored_bytes'),9192);ck('price undefined',sumv('cum5_price_undefined'),468)
# Explicit unresolved identities (query family distinguished; threshold values separately computed by original engine in follow-up).
ck('cumulative unresolved day IDs',sorted([(r['DUID'],r['date']) for r in rr if r['cum5_price']!=7]),[('BRAEMAR1','2022-07-21'),('CHILDSF1','2022-07-31')])
# S14.6 paired omission and date strata; fixed/hindsight (not new statistical model).
for base in ('ind10_all','hindsight_all'):
 d=[r['cum5_all']-r[base] for r in rr];uu=sorted({r['DUID'] for r in rows});dd=sorted({r['date'] for r in rows});ck('all positive identifier gains '+base,all(sum(r['cum5_all']-r[base] for r in rr if r['DUID']==u)>0 for u in {r['DUID'] for r in rr}),True);ck('all date gains '+base,all(sum(r['cum5_all']-r[base] for r in rr if r['date']==d)>0 for d in dd),True)
# Save all fieldnames without dropping zero-day keys.
keys=list(dict.fromkeys(k for r in rows for k in r));
with (O/'S14_day_replay.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)
eng.savecsv(O/'S14_frozen_engine_replay.csv',detail)
Q={'status':'PASS' if all(r['pass'] for r in checks) else 'MISMATCH','scope':'Reconstructed July S14.1 ranks, S14.2 joint quarter bounds, S14.3–5 all principal fixed releases, paired aggregate S14.6 and July S14.7 defined counts using hash-recovered archive and frozen R47 code. Exact-moment LP quarter branch, all original verifier counts, bootstrap, and September source branch not covered by this run.','frozen_engine_sha256':hashlib.file_digest((a.frozen_dir/'frozen_engine.py').open('rb'),'sha256').hexdigest(),'checks':checks,'source_summary':dict(cross),'rank_counts':{str(k):v for k,v in ranks.items()},'rows':len(rows),'positive_window_containment_checks':363*747*4,'defined_price_checks_frozen':363*7*4}
(O/'S14_QA.json').write_text(json.dumps(Q,indent=2));print(Q['status'],len(checks),[r for r in checks if not r['pass']],flush=True)
