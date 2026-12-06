"""Recover explicitly named S9.4 shared-cache portfolios.
The full original 39-portfolio registry is unavailable: no inferred portfolio is labeled historical.
Cost for July is compressed member bytes, for 2025 the authenticated block row count.
"""
from pathlib import Path
import csv,json,itertools
ns={'__name__':'inherited_S9'};exec(Path(__file__).with_name('replay_s9.py').read_text().split('rows=[];s=defaultdict(Counter)')[0],ns)
O=ns['O'];Q=ns['queries'];F=ns['F'];verdict=ns['verdict'];print('queries',len(Q),flush=True)
ports=[('July_all',[q for q in Q if q['group'].startswith('2022')]),('July_thresholds',[q for q in Q if q['group'].startswith('2022') and q['threshold'] is not None]),('price_all',[q for q in Q if q['group']=='2022_price']),('price_thresholds',[q for q in Q if q['group']=='2022_price' and q['threshold'] is not None]),('price_0.01',[q for q in Q if q['group']=='2022_price' and q['threshold']==F('.01')])]
for w in (5,10,15,30,60):
 qs=[q for q in Q if q['group']=='2025_count' and q['scope'].startswith(f'{w:02d}min')];ports+= [(f'2025_{w}_presence',[q for q in qs if q['threshold']==1]),(f'2025_{w}_counts',[q for q in qs if q['threshold'] is None])]
rows=[];checks=[];allsub=[]
def ck(k,v,e):checks.append(dict(check=k,actual=v,expected=e,match=v==e))
for name,qs in ports:
 states=[];cost={}
 for q in qs:
  B=q['blocks'];lo=sum(v[0] for v in B.values());hi=sum(v[1] for v in B.values());truth=sum(v[2] for v in B.values());t=q['threshold'];assert lo<=truth<=hi
  if verdict(lo,hi,t) is None:
   amb={k:v for k,v in B.items() if v[0]<v[1]}
   for k,v in amb.items():
    if k in cost:assert cost[k]==v[3]
    cost[k]=v[3]
   states.append((q,lo,hi,truth,amb))
 union=sorted(cost);assert len(union)<15
 def resolve(s,seen):
  q,l,u,truth,B=s
  for k in seen:
   if k in B:a,b,v,c=B[k];l+=v-a;u+=v-b
  assert l<=truth<=u;ans=verdict(l,u,q['threshold']);assert ans is None or ans==verdict(truth,truth,q['threshold']);return ans,l,u
 feasible=[]
 for j in range(len(union)+1):
  for sub in itertools.combinations(union,j):
   cnt=sum(resolve(s,sub)[0] is not None for s in states);allsub.append(dict(portfolio=name,read_count=j,read_cost=sum(cost[k] for k in sub),resolved_affected=cnt,affected=len(states),members=';'.join(sub)))
   if cnt==len(states):feasible.append((j,sum(cost[k] for k in sub),sub))
 m=min(feasible);mc=min(feasible,key=lambda t:(t[1],t[0],t[2]))
 for pol in ('Ambiguity','Time','Coverage','Width','Guarantee'):
  seen=[]
  if pol=='Ambiguity':seen=union[:]
  else:
   while True:
    unresolved=[(s,*resolve(s,seen)[1:]) for s in states if resolve(s,seen)[0] is None]
    if not unresolved:break
    cand=sorted({k for s,l,u in unresolved for k in s[4] if k not in seen});assert cand
    if pol=='Time':best=cand[0]
    else:
     scores=[]
     for k in cand:
      cover=guarantee=0;width=F(0)
      for s,l,u in unresolved:
       q,l0,u0,truth,B=s
       if k not in B:continue
       a,b,_,c=B[k];cover+=1;width+=F(b-a,u0-l0) if isinstance(b-a,int) and isinstance(u0-l0,int) else (b-a)/(u0-l0)
       t=q['threshold'];rem=u-l-(b-a)
       # Exact-total guarantees; exact two-valued price contribution; other sources use conservative all-interval guarantee.
       if rem==0:guarantee+=1
       elif t is not None and q['group']=='2022_price' and all(verdict(l+v-a,u+v-b,t) is not None for v in (a,b)):guarantee+=1
      c=cost[k];score={'Coverage':(F(cover,c),width/c),'Width':(width/c,F(cover,c)),'Guarantee':(F(guarantee,c),width/c)}[pol];scores.append((score,k))
     best=max(scores,key=lambda z:z[0])[1]
    seen.append(best)
  assert all(resolve(s,seen)[0] is not None for s in states)
  rows.append(dict(portfolio=name,queries=len(qs),affected=len(states),ambiguity_union=len(union),policy=pol,reads=len(seen),cost=sum(cost[k] for k in seen),exact_hindsight_min_reads=m[0],exact_hindsight_min_cost=mc[1],members=';'.join(seen)))
 print(name,len(qs),len(union),[r['reads'] for r in rows[-5:]],'min',m[0],flush=True)
by={(r['portfolio'],r['policy']):r for r in rows}
for n,e in [('July_all',(6574,9)),('July_thresholds',(4556,8)),('price_thresholds',(20,7))]:r=by[n,'Ambiguity'];ck(n+' queries/union',[r['queries'],r['ambiguity_union']],list(e))
for n,pol,e in [('July_all','Time',9),('July_thresholds','Time',3),('July_thresholds','Width',3),('July_thresholds','Guarantee',3),('price_thresholds','Time',2),('price_thresholds','Width',2),('price_thresholds','Guarantee',2),('price_thresholds','Coverage',4),('price_0.01','Time',2),('price_0.01','Coverage',1),('price_0.01','Guarantee',1)]:ck(n+'/'+pol,by[n,pol]['reads'],e)
for w,e in zip((5,10,15,30,60),(0,1,3,3,3)):
 for pol in ('Ambiguity','Time','Coverage','Width','Guarantee'):ck(f'2025_{w}_counts/{pol}',by[f'2025_{w}_counts',pol]['reads'],e);ck(f'2025_{w}_presence/{pol}',by[f'2025_{w}_presence',pol]['reads'],0)
for name,data in [('S9_named_portfolio_replay.csv',rows),('S9_named_hindsight_subsets.csv',allsub)]:
 with (O/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
Q=dict(status='PASS' if all(x['match'] for x in checks) else 'PARTIAL_MATCH',scope='15 explicitly named reconstructed portfolios, not the historical 39. Conservative guarantee on target/count intervals and exact two-value price contributions. Normalized width uses initial query width; original heuristic implementation absent.',portfolios=len(ports),policy_runs=len(rows),subsets=len(allsub),checks=checks);(O/'S9_named_QA.json').write_text(json.dumps(Q,indent=2));print(Q['status'],[x for x in checks if not x['match']],flush=True)
