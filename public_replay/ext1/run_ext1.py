"""Public entry point for the frozen January 2026 replay. Raw archives are user-acquired from AEMO.
No network calls by default; --download explicitly acquires official public inputs. Results remain
conditional numerical diagnostics; the recovered engine and R47R1 witnesses are unchanged.
"""
import argparse,hashlib,json,sys,subprocess,urllib.request,urllib.parse,zipfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=argparse.ArgumentParser();p.add_argument('--download',action='store_true');p.add_argument('--verify-bytes',action='store_true');a=p.parse_args()
inputs=ROOT/'inputs';inputs.mkdir(exist_ok=True)
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
files={}
for s in json.loads((ROOT/'source_evidence/FINAL_REPORT.json').read_text())['sources']:
 name=urllib.parse.unquote(urllib.parse.urlsplit(s['url']).path.rsplit('/',1)[-1]);f=inputs/name
 if not f.exists() and a.download:
  tmp=f.with_suffix('.part'); print('Acquire',name,flush=True)
  with urllib.request.urlopen(s['url'],timeout=180) as src,tmp.open('wb') as dst:shutil.copyfileobj(src,dst)
  if tmp.stat().st_size!=s['bytes'] or digest(tmp)!=s['sha256']:raise ValueError(f'Source hash/size mismatch: {name}; retain .part for review.')
  tmp.rename(f)
 if not f.exists():raise FileNotFoundError(f'Place the exact AEMO archive {name} in {inputs}, or use --download.')
 assert f.stat().st_size==s['bytes'] and digest(f)==s['sha256'],name
 with zipfile.ZipFile(f) as z:assert z.testzip() is None,name
 files[s['key']]=f
sys.path.insert(0,str(ROOT/'code'));import frozen_engine
summary=frozen_engine.run(files['SCADA'],files['REGISTRY'],files['PRICE'],ROOT/'results')
assert summary['cohort_size']==30 and summary['admitted_days']==930
assert summary['all']['cum5']['unresolved']==17922 and summary['all']['ind10']['unresolved']==40289
for name in ('r47r1_margin_audit.py','r47r1_constant_collision.py'):
 subprocess.run([sys.executable,str(ROOT/'code'/name)],check=True)
c=json.loads((ROOT/'results/r47r1/collision_summary.json').read_text());assert c['total_proven_ambiguous']==15788 and c['remaining_not_proven_ambiguous']==2134
if a.verify_bytes:
 for line in (ROOT/'expected_outputs.sha256').read_text().splitlines():
  h,name=line.split('  ',1);assert digest(ROOT/name)==h,name
print('PASS: source locks, selected aggregate anchors and exact collision witnesses. Byte check:',a.verify_bytes)
