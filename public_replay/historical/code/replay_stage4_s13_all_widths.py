"""Run exact integer C++ S13 other two fixed block widths."""
import argparse,csv,json,subprocess,tempfile,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True)
A=np.load(a.cohort);M=A['metadata'];idx=[i for i,r in enumerate(M) if r[3]!='load' and r[1]!='2022-07-05'];assert len(idx)==480
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);inp=t/'input.txt';exe=t/'s13';src=Path(__file__).with_suffix('.cpp');subprocess.run(['g++','-O3','-std=c++17',str(src),'-o',str(exe)],check=True)
 with inp.open('w') as f:
  f.write('480\n')
  for i in idx:
   u,day,region,cl=map(str,M[i]);f.write(f'{u} {day} {region} {cl} {1 if day>="2022-07-12" else 2}\n');
   for v in (np.maximum(A['y'][i],0),A['rrp'][i],A['rop'][i]):f.write(' '.join(map(str,v))+'\n')
 subprocess.run([str(exe),str(inp),str(O/'S13_other_widths_paths.csv')],check=True)
r=list(csv.DictReader((O/'S13_other_widths_paths.csv').open()));assert len(r)==11520 and all(int(x['wrong'])==0 for x in r)
full=r+list(csv.DictReader((O/'S13_twohour_paths.csv').open()));g=collections.defaultdict(int)
for x in full:g[tuple(int(x[k]) for k in ('block','mode','policy','set','domain'))]+=int(x['disclosed'])
best={}
for dom in (0,1):
 v=min((n,k) for k,n in g.items() if k[3]==2 and k[4]==dom);best[str(dom)]={'disclosed':v[0],'config':v[1],'match_range_abs_2h':v[1][:3]==(24,0,1)}
Q=dict(status='PASS' if all(v['match_range_abs_2h'] for v in best.values()) else 'MISMATCH',paths=len(full),terminal_answers=12*len(full),other_width_paths=len(r),scope='All three prespecified block widths; terminal answers against exact reference. Historical individual verifier counts not asserted.',best_second_set=best,all_aggregate_counts=[dict(config=k,disclosed=v) for k,v in sorted(g.items())]);(O/'S13_all_widths_QA.json').write_text(json.dumps(Q,indent=2));print(Q['status'],best,flush=True)
