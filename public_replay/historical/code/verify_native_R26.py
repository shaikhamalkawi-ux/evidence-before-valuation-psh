"""Independent Expat streaming check of frozen selected members; no lxml. Usage: python verify_independent.py NEMDE_ZIP R25_EXTRACT AUDIT_DIR"""
import sys,csv,zipfile,json,hashlib
from pathlib import Path
from xml.parsers import expat
from decimal import Decimal as D
from datetime import datetime,timedelta
from collections import Counter
archive,base,audit=map(Path,sys.argv[1:4])
def read(p):
 with p.open(newline='') as f:return list(csv.DictReader(f))
labels={(datetime(2022,7,5,8,25)+timedelta(minutes=5*i)).strftime('%Y/%m/%d %H:%M:%S') for i in range(86)}
def label(s):return datetime.fromisoformat(s).strftime('%Y/%m/%d %H:%M:%S')
inv=read(audit/'member_inventory.csv'); mi={r['member']:r for r in inv}; selected={r['member'] for r in inv if r['label'] in labels};assert len(selected)==87
proj={(r['label'],r['duid']):r for r in read(base/'support/r25/pair_projection.csv')};price={(r['label'],r['region']):r for r in read(base/'support/r24/regional_price_pairs.csv')}
expected_t={(r['member'],r['duid'],j):D(r['target'+j]) for r in read(audit/'target_matches.csv') for j in ['0','1']}
expected_p={(r['member'],r['region'],r['branch']):D(r['xml_price']) for r in read(audit/'price_matches.csv')}
expected_s={(r['member'],r['Intervention']):r for r in read(audit/'period_solutions.csv')}
actual_t={};actual_p={};actual_s={}; cnt=Counter(); outputs=False
with zipfile.ZipFile(archive) as z:
 assert set(mi)==set(z.namelist()) and len(mi)==289
 for name in sorted(selected):
  b=z.read(name);assert hashlib.sha256(b).hexdigest()==mi[name]['member_sha256'];cnt['member_hash']+=1
  def start(tag,attrs):
   global outputs
   if tag=='NemSpdOutputs':outputs=True
   if not outputs:return
   if tag=='PeriodSolution':
    key=(name,attrs['Intervention']);assert key not in actual_s;actual_s[key]=attrs;assert label(attrs['PeriodID'])==mi[name]['label']
   elif tag=='TraderSolution':
    key=(name,attrs['TraderID'],attrs['Intervention']);assert key not in actual_t;v=D(attrs['EnergyTarget']);actual_t[key]=v;assert label(attrs['PeriodID'])==mi[name]['label'];r=proj[mi[name]['label'],attrs['TraderID']];assert v in set(map(D,r['values'+attrs['Intervention']].split(';')));cnt['target_membership']+=1
   elif tag=='RegionSolution':
    key=(name,attrs['RegionID'],attrs['Intervention']);assert key not in actual_p;v=D(attrs['EnergyPrice']);actual_p[key]=v;assert label(attrs['PeriodID'])==mi[name]['label'];r=price[mi[name]['label'],attrs['RegionID']]
    if mi[name]['revision']=='0':assert v==D(r['rop'+attrs['Intervention']]);cnt['original_price_rop']+=1
  def end(tag):
   global outputs
   if tag=='NemSpdOutputs':outputs=False
  p=expat.ParserCreate();p.StartElementHandler=start;p.EndElementHandler=end;p.Parse(b,True)
assert actual_t==expected_t and actual_p==expected_p and set(actual_s)==set(expected_s)
for k,a in actual_s.items():
 for key,v in a.items():assert expected_s[k][key]==v;cnt['period_field_matches']+=1
cnt.update({'target_value_matches':len(actual_t),'region_price_matches':len(actual_p),'period_keys':len(actual_s)})
assert cnt['target_value_matches']==72558 and cnt['region_price_matches']==870 and cnt['period_keys']==174
print(json.dumps({'status':'PASS','checks':dict(cnt),'scope':'87 selected XML members, independent Expat event parser vs lxml outputs and monthly field sets; not independent dispatch-solver execution'},indent=2))
