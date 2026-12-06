"""Reconstruct R46 July 2022 source selection from recovered byte-locked AEMO archives."""
import csv,io,zipfile,hashlib,json,argparse
from decimal import Decimal
from pathlib import Path
from datetime import datetime,timedelta,date
from collections import defaultdict,Counter
import numpy as np
P=argparse.ArgumentParser();P.add_argument('--raw',type=Path,required=True);P.add_argument('--out',type=Path,required=True);a=P.parse_args();a.out.mkdir(parents=True,exist_ok=True)
LOCK={
'DISPATCH_UNIT_SCADA':('64679231bcdd40ffe533274b96aff2acfd7b2941eecdbd1a089948192d89b8d6',3794307),
'DISPATCHPRICE':('db7c612b734e6bcc27c6dbfaa37d6704a96b1f57997b76b37df5baacdd3b56ea',45130),
'DUDETAIL':('55fdeb24332f591f5fcd306a42cbc2b6fcfb28ec5a88dc95029e15e29e431add',3453),
'DUDETAILSUMMARY':('fb684ead89eb455588f741209305bf0486223558fdf4162f5face4e77cde62c1',11437)}
meta={}
def data(table):
 path=a.raw/f'PUBLIC_DVD_{table}_202207010000.zip';h=hashlib.file_digest(path.open('rb'),'sha256').hexdigest();assert h==LOCK[table][0]
 with zipfile.ZipFile(path) as z:
  assert len(z.namelist())==1;name=z.namelist()[0];count=0;footer=None
  with z.open(name) as f:
   for r in csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')):
    if r[0]=='I':head=r[4:];n=len(head)
    elif r[0]=='D':assert len(r)==n+4;count+=1;yield dict(zip(head,r[4:]))
    elif r[:2]==['C','END OF REPORT']:footer=int(r[2])
  assert count==LOCK[table][1] and footer==count+3,(table,count,footer)
  meta[table]={'filename':path.name,'sha256':h,'bytes':path.stat().st_size,'rows':count,'footer':footer,'crc':'PASS (entire member read)'}
start='2022/07/01 00:00:00';end='2022/08/01 00:00:00';S=defaultdict(list);D=defaultdict(list)
for r in data('DUDETAILSUMMARY'):S[r['DUID']].append(r)
for r in data('DUDETAIL'):D[r['DUID']].append(r)
reg=[];effective={}
for u,rs in S.items():
 valid=[r for r in rs if r['START_DATE']<=start and (not r['END_DATE'] or r['END_DATE']>=end)]
 if len(valid)!=1 or any(start<r['START_DATE']<end for r in rs):continue
 if u not in D:continue
 dr=[r for r in D[u] if r['EFFECTIVEDATE']<=start]
 if not dr:continue
 ed=max(r['EFFECTIVEDATE'] for r in dr);ver=max(int(r['VERSIONNO']) for r in dr if r['EFFECTIVEDATE']==ed);dr=[r for r in dr if r['EFFECTIVEDATE']==ed and int(r['VERSIONNO'])==ver]
 if len(dr)!=1 or any(start<r['EFFECTIVEDATE']<end for r in D[u]):continue
 r=valid[0];d=dr[0];effective[u]=(r,d)
 if r['REGIONID'] in ('NSW1','QLD1') and r['DISPATCHTYPE']=='GENERATOR' and d['DISPATCHTYPE']=='GENERATOR' and r['STATIONID']:
  cl='scheduled' if r['SCHEDULE_TYPE']=='SCHEDULED' and (d['INTERMITTENTFLAG'],d['SEMISCHEDULE_FLAG'])==('N','N') else 'semi' if r['SCHEDULE_TYPE']=='SEMI-SCHEDULED' and (d['INTERMITTENTFLAG'],d['SEMISCHEDULE_FLAG'])==('Y','Y') else None
  if cl:reg.append((r['REGIONID'],cl,r['STATIONID'],u))
cohort=[]
for region in ('NSW1','QLD1'):
 for cl in ('scheduled','semi'):
  seen=set()
  for r,c,station,u in sorted(reg):
   if r!=region or c!=cl or station in seen:continue
   cohort.append(dict(DUID=u,region=r,dispatch_class=c,station=station));seen.add(station)
   if len(seen)==4:break
  assert len(seen)==4
expected={'BANGOWF1','BANGOWF2','BARCALDN','BARRON-1','BERYLSF1','BLUEGSF1','BOCORWF1','BRAEMAR1','BRAEMAR5','BW01','CG1','CHILDSF1','CLARESF1','CLERMSF1','DG_NSW1','ER01'}
print('SELECTED',cohort,flush=True);assert {r['DUID'] for r in cohort}==expected
for u in ('PUMP1','PUMP2','SNOWYP','SHPUMP'):
 r,d=effective[u];print('PUMP',u,r['REGIONID'],r['MAX_RAMP_RATE_UP'],d['MAXRATEOFCHANGEUP'],d['EFFECTIVEDATE'])
 cohort.append(dict(DUID=u,region=r['REGIONID'],dispatch_class='load',station=r['STATIONID']))
with (a.out/'cohort.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(cohort[0]));w.writeheader();w.writerows(cohort)
units={r['DUID']:r for r in cohort};groups=defaultdict(dict);prices=defaultdict(dict);intervene=defaultdict(dict)
def scale(s,k):
 v=Decimal(s)*k;assert v.is_finite() and v==v.to_integral_value(),s;return int(v)
def dt(s):return datetime.strptime(s,'%Y/%m/%d %H:%M:%S')
def point(s):
 d=dt(s)-timedelta(minutes=5);assert d.second==0 and d.minute%5==0;return d.date().isoformat(),d.hour*12+d.minute//5
for r in data('DISPATCH_UNIT_SCADA'):
 if r['DUID'] not in units:continue
 day,i=point(r['SETTLEMENTDATE']);g=groups[r['DUID'],day];assert i not in g;g[i]=scale(r['SCADAVALUE'],10**6)
for r in data('DISPATCHPRICE'):
 if r['REGIONID'] not in ('NSW1','QLD1') or r['RUNNO']!='1':continue
 day,i=point(r['SETTLEMENTDATE']);g=(prices if r['INTERVENTION']=='0' else intervene)[r['REGIONID'],day];assert i not in g;g[i]=(scale(r['RRP'],10**5),scale(r['ROP'],10**5),r['PRICE_STATUS'])
records=[];arrays=[];p0=[];p1=[]
for u in sorted(units):
 for j in range(31):
  day=(date(2022,7,1)+timedelta(days=j)).isoformat();g=groups[u,day];p=prices[units[u]['region'],day];assert sorted(g)==sorted(p)==list(range(288));assert all(v[2]=='FIRM' for v in p.values());v=[g[k] for k in range(288)];records.append((u,day,units[u]['region'],units[u]['dispatch_class']));arrays.append(v);p0.append([p[k][0] for k in range(288)]);p1.append([p[k][1] for k in range(288)])
np.savez_compressed(a.out/'july2022_cohort.npz',metadata=np.array(records),y=np.array(arrays,dtype=np.int64),rrp=np.array(p0,dtype=np.int64),rop=np.array(p1,dtype=np.int64))
q={'source_files':meta,'units':len(units),'complete_days':len(records),'point_rows':len(records)*288,'selected_generator_ids':sorted(expected),'gen_eval_days':sum(r[3]!='load' and r[1]!='2022-07-05' for r in records),'scope':'Exact recovered historical source archives; new extractor with fixed July registration and time conventions; no new experimental population.'};(a.out/'extraction_QA.json').write_text(json.dumps(q,indent=2));print(json.dumps(q,indent=2))
