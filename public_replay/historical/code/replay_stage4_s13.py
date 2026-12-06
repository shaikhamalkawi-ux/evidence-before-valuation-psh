"""Run exact integer C++ S13 two-hour replay and compare all Table S36 cells."""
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
 subprocess.run([str(exe),str(inp),str(O/'S13_twohour_paths.csv')],check=True)
r=list(csv.DictReader((O/'S13_twohour_paths.csv').open()));assert len(r)==5760 and all(int(x['wrong'])==0 for x in r);checks=[];groups=collections.defaultdict(list)
for x in r:groups[int(x['mode']),int(x['policy']),int(x['set']),int(x['domain'])].append(x)
for m,p,expected in [(0,0,[85692,61676,44035,32027]),(0,1,[59783,35758,32330,20322]),(2,0,[97785,72833,49979,37503]),(1,0,[87788,62836,45369,32893]),(1,1,[60469,35517,32975,20499]),(1,2,[64423,39471,35756,23280])]:
 actual=[sum(int(x['disclosed']) for x in groups[m,p,s,d]) for s in (1,2) for d in (0,1)];checks.append(dict(mode=m,policy=p,actual=actual,expected=expected,match=actual==expected));print(checks[-1],flush=True)
Q=dict(status='PASS' if all(x['match'] for x in checks) else 'MISMATCH',scope='Reconstructed two-hour S36 modes, no parameter fitting; all terminal answers checked on exact integer full-point reference. Does not recover original historical verifier or other block widths.',paths=len(r),terminal_answers=12*len(r),checks=checks);(O/'S13_QA.json').write_text(json.dumps(Q,indent=2))
