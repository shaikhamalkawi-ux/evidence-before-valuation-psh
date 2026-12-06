"""Reconstructed R46 S9 replay, not original R31/R32 script. Fixed scope from recovered R46 pp.50–54.
Run with --inputs folder containing admitted historical ledgers, --out folder.
All values are exact Fraction or integer. Public projections and native reference are separately loaded.
"""
import csv,gzip,json,hashlib,math,itertools,argparse
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timedelta
from fractions import Fraction as F
from functools import lru_cache
import zipfile
P=argparse.ArgumentParser();P.add_argument('--inputs',type=Path,required=True);P.add_argument('--out',type=Path,required=True);P.add_argument('--native-zip',type=Path,required=True);args=P.parse_args();I=args.inputs;O=args.out;O.mkdir(parents=True,exist_ok=True)
def read(n):
 with (I/n).open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def save(n,rows):
 if rows:
  with (O/n).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
assert sha(args.native_zip)=='a3743949511a3f2fe94b9f84d413fbf923c4752addb6f9276bf9af8c7da96f1a'
# IDs map to exact native XML member and compressed bytes, not uncompressed bytes.
mi=read('member_inventory.csv');z=zipfile.ZipFile(args.native_zip);cz={r['label']:z.getinfo(r['member']).compress_size for r in mi if r['revision']=='0'}
proj=read('pair_projection.csv');native={(r['label'],r['duid']):F(r['delta']) for r in read('target_matches.csv') if r['revision']=='0'}
assert len(proj)==len(native)==35862
assert len({(r['label'],r['duid']) for r in proj})==35862
labels=sorted({r['label'] for r in proj});ids=sorted({r['duid'] for r in proj});assert len(labels)==86 and len(ids)==417
# Block tuple: lower, upper, observed contribution, logical raw row cost.
queries=[];groupstats=defaultdict(list)
def add(group,scope,kind,th,blocks):
 assert blocks and all(l<=v<=u for l,u,v,c in blocks.values())
 q={'group':group,'scope':scope,'kind':kind,'threshold':th,'blocks':blocks};queries.append(q)

def projkind(x,kind):return x if kind=='sum' else int(x>0) if kind=='positive' else int(x<0) if kind=='negative' else int(x!=0)
scopes=defaultdict(list)
for r in proj:
 lab,u=r['label'],r['duid'];vals=tuple(F(v) for v in r['delta_values'].split(';'));v=native[lab,u];assert v in vals
 for scope in ('market','DUID:'+u,'label:'+lab):scopes[scope].append((lab,vals,v))
for scope,rr in sorted(scopes.items()):
 n=len(rr)
 for kind in ['positive','negative','nonzero','sum']:
  bl=defaultdict(lambda:[F(0),F(0),F(0),0])
  for lab,vals,v in rr:
   vv=[projkind(x,kind) for x in vals];a=bl[lab];a[0]+=min(vv);a[1]+=max(vv);a[2]+=projkind(v,kind);a[3]=cz[lab]
  blocks={k:tuple(v) for k,v in bl.items()};add('2022_target',scope,kind,None,blocks)
  if kind!='sum':
   for t in sorted({1,(n+9)//10,(n+1)//2}):add('2022_target',scope,kind,t,blocks)
assert len(queries)==6552
# price candidates from exact archived S8 ledger, cross-check source and native projection.
pr={(r['label'],r['region'],r['branch']):r for r in read('price_matches.csv') if r['revision']=='0'}
priceblocks=[]
T=list(map(F,['0.01','1','10','100','1000','10000','100000','1000000','5000000','10000000']))
for b in (0,1):
 bl={}
 for r in read('interval_diagnostics.csv'):
  lab=r['label'];w=F(r['rectangular_target_weight_MWh']);assert w==native[lab,'PUMP1']/12
  p=pr[lab,'QLD1',str(b)];v=w*(F(p['xml_price'])-F(p['rrp']));v1=w*(F(p['rop'])-F(p['rrp']));assert v==v1
  assert v1==F(r[f'ROP{b}_AUD_diagnostic'])-F(r[f'RRP{b}_AUD_diagnostic'])
  bl[lab]=(min(0,v1),max(0,v1),v,cz[lab])
 priceblocks.append(bl);add('2022_price',f'branch{b}','sum',None,bl)
 for t in T:add('2022_price',f'branch{b}','sum',t,bl)
assert len(queries)==6574
# 2025 source: complete retained filtered record, not raw whole-market archive.
with gzip.open(I/'WIVENHOE_DISPATCHLOAD_2025JAN_JUN.csv.gz','rt',encoding='utf-8-sig',newline='') as f:full=list(csv.DictReader(f))
assert len(full)==70272 and len({(r['SETTLEMENTDATE_STD'],r['DUID']) for r in full})==len(full)
rr=[r for r in full if r['DUID'] in ('W/HOE#1','W/HOE#2')];assert len(rr)==35136
for r in rr:
 r['dt']=datetime.fromisoformat(r['SETTLEMENTDATE_STD']);
 for s in ('RAISE','LOWER'):
  r[s+'A']=F(r[s+'REGACTUALAVAILABILITY'])>0;r[s+'R']=F(r[s+'REG'])>0;assert not r[s+'R'] or r[s+'A']
W=[('2025-01-22 17:30','2025-01-22 20:15'),('2025-06-04 18:00','2025-06-04 19:45'),('2025-06-11 19:00','2025-06-11 19:45'),('2025-06-12 06:30','2025-06-12 07:25'),('2025-06-14 17:30','2025-06-14 18:08'),('2025-06-16 06:30','2025-06-16 07:15')]
# Bin assignment fixed: endpoint-clock blocks, midnight anchored. Check R46 aggregate reproduction before admission.
for width in (5,10,15,30,60):
 bins=defaultdict(list)
 for r in rr:
  d=r['dt'];mid=d.replace(hour=0,minute=0,second=0);binid=(mid+timedelta(minutes=((d.hour*60+d.minute)//width)*width)).isoformat();bins[binid].append(r)
 for ep,(a,b) in enumerate(W,1):
  a,b=map(datetime.fromisoformat,(a,b));
  for s in ('RAISE','LOWER'):
   bl={};n=0
   for key,rows in bins.items():
    E=[r for r in rows if a<r['dt']<=b];e=len(E)
    if not e:continue
    n+=e;D=sum(int(r[s+'A'])-int(r[s+'R']) for r in rows);v=sum(int(r[s+'A'])-int(r[s+'R']) for r in E);o=len(rows)-e
    bl[key]=(max(0,D-o),min(D,e),v,len(rows))
   assert n==2*[33,21,9,11,7,9][ep-1]
   scope=f'{width:02d}min_ep{ep}_{s}';add('2025_count',scope,'count',None,bl)
   for t in range(1,n+1):add('2025_count',scope,'count',t,bl)
assert len(queries)==8434

def verdict(L,U,t):
 if t is None:return str(L) if L==U else None
 return 'YES' if L>=t else 'NO' if U<t else None

def evaluation(q,policy):
 B=q['blocks'];t=q['threshold'];L=sum(v[0] for v in B.values());U=sum(v[1] for v in B.values());ref=sum(v[2] for v in B.values());ans=verdict(ref,ref,t);ini=verdict(L,U,t);amb=[k for k in B if B[k][0]!=B[k][1]];reads=[]
 if policy=='Full':order=sorted(B)
 elif policy=='Ambiguity':order=sorted(amb) if ini is None else []
 elif policy=='Time':order=sorted(amb)
 elif policy=='Width':order=sorted(amb,key=lambda k:(-(B[k][1]-B[k][0]),B[k][3],k))
 else:raise ValueError(policy)
 for k in order:
  if policy in ('Time','Width') and verdict(L,U,t) is not None:break
  l,u,v,c=B[k];L+=v-l;U+=v-u;reads.append(k);assert L<=ref<=U
 assert verdict(L,U,t)==ans
 return ini,ans,reads,sum(B[k][3] for k in reads)
rows=[];s=defaultdict(Counter)
for i,q in enumerate(queries):
 B=q['blocks'];lo=sum(v[0] for v in B.values());hi=sum(v[1] for v in B.values());truth=sum(v[2] for v in B.values());affected=verdict(lo,hi,q['threshold']) is None
 stat=s[q['group']];stat['queries']+=1;stat['affected']+=affected
 rec=dict(query_id=i,group=q['group'],scope=q['scope'],kind=q['kind'],threshold='EXACT' if q['threshold'] is None else str(q['threshold']),initial_lower=str(lo),initial_upper=str(hi),reference=str(truth),initially_unresolved=int(affected))
 for pol in ('Full','Ambiguity','Time','Width'):
  ini,ans,reads,cost=evaluation(q,pol);stat['policy_answers']+=1;stat[pol+'_reads']+=len(reads) if affected else 0;stat[pol+'_cost']+=cost if affected else 0;rec[pol+'_reads']=len(reads);rec[pol+'_answer']=ans;rec[pol+'_read_order']=';'.join(reads)
 rows.append(rec)
save('S9_query_replay.csv',rows);summary={k:dict(v) for k,v in s.items()};print(json.dumps(summary,indent=2))
# exact finite price portfolios on 7 nonconstant native-member vectors
labs=sorted({k for b in priceblocks for k,v in b.items() if v[0]!=v[1]});assert len(labs)==7
opts=[tuple(itertools.product(*[sorted({priceblocks[b][k][0],priceblocks[b][k][1]}) for b in (0,1)])) for k in labs]
A=list(itertools.product(*opts));assert len(A)==256
actual=tuple(tuple(priceblocks[b][k][2] for b in (0,1)) for k in labs);assert actual in A
costs=tuple(cz[k] for k in labs);tot=[tuple(sum(x[b] for x in a) for b in (0,1)) for a in A];ai=A.index(actual)
port=[(f'pair_{t}',(t,),False) for t in T]+[('all_thresholds',tuple(T),False),('both_exact_totals',(),True)]
portrows=[]
for name,ts,ex in port:
 ans=[v if ex else tuple(v[b]>=t for t in ts for b in (0,1)) for v in tot]
 @lru_cache(None)
 def maskgroups(H,j):
  g=defaultdict(list)
  for k in H:g[A[k][j]].append(k)
  return tuple(tuple(v) for v in g.values())
 for label,cs in [('members',(1,)*7),('compressed_bytes',costs)]:
  @lru_cache(None)
  def opt(H):
   if len({ans[i] for i in H})==1:return 0
   vals=[]
   for j in range(7):
    g=maskgroups(H,j)
    if len(g)>1:vals.append(cs[j]+max(opt(sub) for sub in g))
   assert vals;return min(vals)
  feasible=[]
  for k in range(8):
   for ids in itertools.combinations(range(7),k):
    H=[j for j,a in enumerate(A) if all(a[i]==actual[i] for i in ids)]
    if len({ans[j] for j in H})==1:feasible.append((sum(cs[i] for i in ids),ids))
  realized,ids=min(feasible);v=opt(tuple(range(len(A))))
  portrows.append(dict(portfolio=name,cost=label,realized_minimum=realized,worst_case_minimax=v,realized_members=';'.join(labs[i] for i in ids),candidate_completions=len(A)))
save('S9_price_portfolio_replay.csv',portrows)
# For 2025 exact-count portfolios, all positive widths in union forced under independent-bin relaxation.
checks=[]
expected={'2022_target':(6552,35,41,41,41),'2022_price':(22,12,72,18,18),'2025_count':(1860,46,71,61,58)}
for k,e in expected.items():
 v=summary[k];a=tuple(v[c] for c in ('queries','affected','Ambiguity_reads','Time_reads','Width_reads'));checks.append(dict(check='S26_'+k,expected=list(e),actual=list(a),pass_=a==e))
for width,e in zip((5,10,15,30,60),(0,1,3,3,3)):
 qs=[q for q in queries if q['group']=='2025_count' and q['scope'].startswith(f'{width:02d}min')];pq=[q for q in qs if q['threshold']==1];ex=[q for q in qs if q['threshold'] is None];assert len(pq)==len(ex)==12
 assert all(verdict(sum(v[0] for v in q['blocks'].values()),sum(v[1] for v in q['blocks'].values()),1)!=None for q in pq)
 n=len({k for q in ex for k,v in q['blocks'].items() if v[0]!=v[1]});checks.append(dict(check=f'2025 exact-count shared cache {width}min',expected=e,actual=n,pass_=n==e))
for k,e in [('Ambiguity_cost',1124),('Time_cost',968),('Width_cost',896)]:
 a=summary['2025_count'][k];checks.append(dict(check=k,expected=e,actual=a,pass_=a==e))
pe={F('.01'):(1,7),F(1):(1,3),F(10):(1,3),F(100):(1,3),F(1000):(1,1),F(10000):(1,1),F(100000):(1,1),F(1000000):(1,1),F(5000000):(1,1),F(10000000):(0,0)}
for t,e in pe.items():
 r=next(r for r in portrows if r['cost']=='members' and r['portfolio']==f'pair_{t}');a=(r['realized_minimum'],r['worst_case_minimax']);checks.append(dict(check=f'S27 pair {t}',expected=list(e),actual=list(a),pass_=a==e))
for name,c,e in [('all_thresholds','members',(2,7)),('both_exact_totals','members',(7,7)),('all_thresholds','compressed_bytes',(1007831,3519027)),('both_exact_totals','compressed_bytes',(3519027,3519027))]:
 r=next(r for r in portrows if r['portfolio']==name and r['cost']==c);a=(r['realized_minimum'],r['worst_case_minimax']);checks.append(dict(check=f'S27 {name} {c}',expected=list(e),actual=list(a),pass_=a==e))
Q={'status':'PASS' if all(c['pass_'] for c in checks) else 'MISMATCH','scope':'Reconstructed S9 query engine on preserved monthly projections, selected verified native XML ledger and filtered 2025 archive; not an independent analyst trial. Exact finite price minimax and realized subset minima. Not full 39-portfolio original replay.','summary':summary,'checks':checks,'price_nonconstant_members':labs,'price_candidate_completions':len(A),'native_archive_sha256':sha(args.native_zip),'source_extract_sha256':sha(I/'WIVENHOE_DISPATCHLOAD_2025JAN_JUN.csv.gz')}
(O/'S9_replay_QA.json').write_text(json.dumps(Q,indent=2));print('CHECKS',sum(c['pass_'] for c in checks),'/',len(checks));print([c for c in checks if not c['pass_']]);
