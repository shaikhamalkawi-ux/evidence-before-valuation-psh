"""Synthetic MMS fixture and conformance test only; no real Feb/Aug data."""
import csv,io,zipfile,datetime as dt,tempfile,json,random
from pathlib import Path
import holdout as h,independent as v

def mms(p,table,header,data):
 s=io.StringIO(newline='');w=csv.writer(s);w.writerow(['C','SYNTHETIC_NOT_AEMO',table,'TEST']);w.writerow(['I','TEST',table,'1',*header]);n=2
 for r in data:w.writerow(['D','TEST',table,'1',*r]);n+=1
 w.writerow(['C','END OF REPORT',n+1]);
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED) as z:z.writestr(p.stem+'.CSV',s.getvalue())

def test():
 rng=random.Random(3817);patterns=[[0]*288,[55000000]*288,[10000000]*144+[21000000]*144,[i%3*1000000 for i in range(288)],[50_000_000+(i%19)*137 for i in range(288)],[rng.randrange(0,500_000_000) for i in range(288)]];checks=0
 for x in patterns:
  a,pa,mode=h.eval_day(x);pv,b,m=v.independently_evaluate(x);assert mode==m and pa==pv
  for meth in h.METHODS:assert (a[meth]==b[meth]).all();checks+=747 if any(x) else 0
 # Synthetic monthly source with six complete days, missing days, duplicate, invalid and identity change.
 with tempfile.TemporaryDirectory() as td:
  td=Path(td);uids=list(sorted(h.COHORT)); reg=[];scada=[];day=dt.datetime(2026,2,1)
  for u in uids[:9]:
   r=h.COHORT[u];reg.append([u,'2025/01/01 00:00:00','2999/12/31 00:00:00',r['region'],r['station'] if u!=uids[8] else 'SYNTHETIC_CHANGED',r['role'],r['schedule']])
  for i,u in enumerate(uids[:9]):
   xs=patterns[i] if i<len(patterns) else [1000000]*288
   for j,x in enumerate(xs):
    t=(day+dt.timedelta(minutes=5*(j+1))).strftime('%Y/%m/%d %H:%M:%S');val=f'{x/1000000:.6f}' if not(i==7 and j==50) else 'NaN';scada.append([u,t,val]);
    if i==6 and j==80:scada.append([u,t,val])
  rp=td/'REG.zip';sp=td/'SCADA.zip';mms(rp,'DUDETAILSUMMARY',['DUID','START_DATE','END_DATE','REGIONID','STATIONID','DISPATCHTYPE','SCHEDULE_TYPE'],reg);mms(sp,'UNIT_SCADA',['DUID','SETTLEMENTDATE','SCADAVALUE'],scada);paths={'REGISTRY':[rp],'SCADA':[sp]};out=td/'result';h.run_month('2026-02',paths,out);a=v.verify('2026-02',paths,out);assert a['admitted_days']==6 and a['coverage_rows']==840 and a['status']=='PASS_INDEPENDENT_EXECUTION'
  c={'status':'PASS_SYNTHETIC_ONLY','patterns':len(patterns),'comparator_query_checks':checks,'pipeline_fixture':a,'note':'Fabricated MMS fixtures, no real holdout source acquired or result asserted.'};print(json.dumps(c,indent=2));return c
if __name__=='__main__':test()
