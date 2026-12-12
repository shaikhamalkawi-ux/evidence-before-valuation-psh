"""Rebuild new R49 analyses. No upstream files bundled. Use a fresh extracted directory.
Full source route: python run_all.py --inputs /path/to/three/source/zips
Or use --verified-r47-root /path/to/extracted/R47R1 package (precomputed ledgers).
"""
import argparse,hashlib,json,sys,subprocess,shutil,zipfile
from pathlib import Path
P=Path(__file__).resolve().parent
ap=argparse.ArgumentParser();g=ap.add_mutually_exclusive_group(required=True);g.add_argument('--inputs',type=Path);g.add_argument('--verified-r47-root',type=Path);a=ap.parse_args();r=P if a.inputs else a.verified_r47_root.resolve()
def run(*args):subprocess.run([sys.executable,*map(str,args)],check=True)
lock=json.loads((P/'source_evidence/FINAL_REPORT.json').read_text())['sources']
files={}
for q in lock:
 pat='*'+{'SCADA':'DISPATCH_UNIT_SCADA','REGISTRY':'DUDETAILSUMMARY','PRICE':'DISPATCHPRICE'}[q['key']]+'*.zip';src=next((a.inputs if a.inputs else r/'inputs').glob(pat));assert src.stat().st_size==q['bytes'] and hashlib.sha256(src.read_bytes()).hexdigest()==q['sha256'] and zipfile.ZipFile(src).testzip() is None
 if a.inputs:
  dest=P/'inputs'/src.name;dest.parent.mkdir(exist_ok=True);shutil.copy2(src,dest);files[q['key']]=dest
if a.inputs:
 sys.path.insert(0,str(P/'code'));import frozen_engine as f
 f.run(files['SCADA'],files['REGISTRY'],files['PRICE'],P/'results')
 run(P/'code/r47r1_margin_audit.py');run(P/'code/r47r1_constant_collision.py')
else:
 for name,h in json.loads((P/'frozen_ledger_hashes.json').read_text()).items():assert hashlib.sha256((r/name).read_bytes()).hexdigest()==h,name
out=P/'release';out.mkdir(exist_ok=True)
run(P/'extend.py',r,out);run(P/'verify.py',r,out);run(P/'economics.py')
actual=json.loads((out/'summary.json').read_text());qa=json.loads((out/'independent_QA.json').read_text());assert actual['updated_proven']==17921 and qa['remaining_query_status']=='CERTIFIED_AFFIRMATIVE_FULL_FIBER_RELAXATION' and actual['pla']['all']['pla_resolved']==461879
print('R49 new scoped reproduction PASS')
