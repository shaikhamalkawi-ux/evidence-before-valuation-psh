"""Recover prespecified R46 S14.6 date-cluster sensitivities from the replayed day ledger.
RNG API unspecified in recovered R46 text; use NumPy default_rng with recorded seeds.
No optimization or selection; compare rounded historical values and retain any differences.
"""
import argparse,csv,json,collections,datetime as dt
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--ledger',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True)
r=list(csv.DictReader(a.ledger.open()));assert len(r)==480
ids=sorted({x['DUID'] for x in r});dates=sorted({x['date'] for x in r});assert len(ids)==16 and len(dates)==30
assert sum(int(x['positive']) for x in r)==363
bases=['ind10_all','hindsight_all'];allrows=[];checks=[];bootrows=[]
def counts(rr,b):return sum(int(x['cum5_all'])-int(x[b]) for x in rr),747*sum(int(x['positive']) for x in rr)
def gain(rr,b):z,n=counts(rr,b);return 100*z/n
def ck(n,v,e):checks.append(dict(check=n,actual=v,expected=e,match=v==e))
expected={'ind10_all':dict(gain=5.27,by_set=[4.28,7.27],loo=[4.19,5.73],lo7=[4.30,6.00],boot=[[4.12,6.08],[4.24,6.21],[4.26,6.15]]),'hindsight_all':dict(gain=4.63,loo=[3.79,5.04],lo7=[3.70,5.24],boot=[[3.55,5.35],[3.69,5.42],[3.71,5.32]])}
for b in bases:
 e=expected[b];ck(b+' aggregate gain',round(gain(r,b),2),e['gain'])
 if 'by_set'in e:ck(b+' date set gains',[round(gain([x for x in r if int(x['set'])==s],b),2) for s in (1,2)],e['by_set'])
 uu=[];dd=[]
 for u in ids:
  v=gain([x for x in r if x['DUID']!=u],b);uu.append(v);allrows.append(dict(base=b,omission='identifier',key=u,gain_pp=v))
 for i in range(25):
  start=dt.date(2022,7,1)+dt.timedelta(days=i);end=start+dt.timedelta(days=6);v=gain([x for x in r if not start<=dt.date.fromisoformat(x['date'])<=end],b);dd.append(v);allrows.append(dict(base=b,omission='seven_calendar_days',key=f'{start}/{end}',gain_pp=v))
 ck(b+' identifier omission range',[round(min(uu),2),round(max(uu),2)],e['loo']);ck(b+' seven-day omission range',[round(min(dd),2),round(max(dd),2)],e['lo7'])
 daily=np.array([counts([x for x in r if x['date']==d],b) for d in dates],dtype=np.int64);assert np.all(daily[:,1]>0)
 for j,(length,seed) in enumerate(zip((3,5,7),(440301,440501,440701))):
  rng=np.random.default_rng(seed);values=[]
  for rep in range(5000):
   sel=[]
   for offset,n in ((0,4),(4,26)):
    k=min(n,length);q=[]
    while len(q)<n:
     s=int(rng.integers(0,n-k+1));q.extend(range(offset+s,offset+s+k))
    sel+=q[:n]
   z,n=daily[sel].sum(axis=0);values.append(100*int(z)/int(n))
  v=[round(float(x),2) for x in np.quantile(values,[.025,.975])];ck(b+' bootstrap '+str(length),v,e['boot'][j]);ck(b+' all bootstrap gains positive '+str(length),bool(min(values)>0),True)
  bootrows+= [dict(base=b,length=length,seed=seed,replicate=i+1,gain_pp=x) for i,x in enumerate(values)]
  print(b,length,v,e['boot'][j],flush=True)
for name,data in [('S14_omissions.csv',allrows),('S14_paired_bootstrap.csv',bootrows)]:
 with (O/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
Q=dict(scope='Prespecified S14.6 omissions and paired within-segment overlapping date-block bootstrap; RNG implementation not recovered. No new field observations.',omission_checks=len(allrows),bootstrap_ratios=len(bootrows),checks=checks,status='PASS' if all(x['match'] for x in checks) else 'PARTIAL_MATCH');(O/'S14_stability_QA.json').write_text(json.dumps(Q,indent=2));print(Q['status'],[x for x in checks if not x['match']])
