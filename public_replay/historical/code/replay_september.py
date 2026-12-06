"""R46 S14.7: replay the exact retained R16 September 2024 SCADA extract, not full upstream archive."""
from pathlib import Path
from collections import defaultdict,Counter
from datetime import datetime,timedelta
from decimal import Decimal
import numpy as np,csv,argparse,json,hashlib,sys
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);p.add_argument('--frozen-dir',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);sys.path.insert(0,str(a.frozen_dir));import frozen_engine as e
assert hashlib.file_digest(a.source.open('rb'),'sha256').hexdigest()=='877184cc1cfa56bbb015e25b6552f1a7608765e43120256b14e962b09a01d9e5'
G=defaultdict(dict);n=0
with a.source.open() as f:
 for r in csv.DictReader(f):
  d=datetime.strptime(r['SETTLEMENTDATE'],'%Y/%m/%d %H:%M:%S')-timedelta(minutes=5);u=r['DUID'];assert d.second==0 and d.minute%5==0 and u in ('SNOWYP','TUMUT3');j=d.hour*12+d.minute//5;g=G[u,d.date().isoformat()];assert j not in g;x=Decimal(r['SCADAVALUE'])*10**6;assert x.is_finite() and x==x.to_integral_value();g[j]=int(x);n+=1
assert n==17262 and len(G)==60
rows=[];coverage=[];neg=0
for (u,d),g in sorted(G.items()):
 ok=sorted(g)==list(range(288));coverage.append(dict(DUID=u,date=d,rows=len(g),admitted=int(ok)))
 if not ok:assert d=='2024-09-05' and len(g)==279;continue
 x=np.array([g[j] for j in range(288)],dtype=np.int64);neg+=int((x<0).sum());r=e.evaluate_day(np.maximum(x,0));rows.extend(dict(DUID=u,date=d,**v) for v in r)
assert sum(r['admitted'] for r in coverage)==58 and neg==39
S={};expected={'ind5':(21223,18409,39632,706),'ind10':(21457,18511,39968,370),'ind15':(21285,18343,39628,710),'cum5':(21628,18663,40291,47)}
for k in expected:
 rr=[r for r in rows if r['contract']==k];v=(sum(r['resolved'] for r in rr if r['DUID']=='TUMUT3'),sum(r['resolved'] for r in rr if r['DUID']=='SNOWYP'),sum(r['resolved'] for r in rr),sum(r['unresolved'] for r in rr));assert v==expected[k] and sum(r['positive'] for r in rr)==54 and sum(r['payload_bytes'] for r in rr)==10210;S[k]=v
by=defaultdict(dict)
for r in rows:by[r['DUID'],r['date']][r['contract']]=r
wins=sum(v['cum5']['resolved']>max(v[k]['resolved'] for k in ('ind5','ind10','ind15')) for v in by.values() if v['cum5']['positive']);assert wins==54
for name,rr in [('September_coverage.csv',coverage),('September_day_replay.csv',rows)]:e.savecsv(a.out/name,rr)
Q={'status':'PASS','source':'byte-matched retained filtered SCADA CSV in original R16 package, not full monthly ZIP reacquisition','rows':n,'complete_days':58,'positive_days':54,'zero_days':4,'negative_points_transformed':39,'containment_checks':54*747*4,'hindsight_wins':wins,'Table_S41':S};(a.out/'September_QA.json').write_text(json.dumps(Q,indent=2));print(Q)
