"""Independent read-only audit of stored S14 exact certificates and selected S13 path statements."""
import argparse,csv,json,math,collections
from pathlib import Path
from fractions import Fraction as F
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();R=a.root;O=R/'results/Stage4_independent';O.mkdir(parents=True,exist_ok=True)
A=np.load(R/'inputs/july/july2022_cohort.npz');M=A['metadata'];ids={(str(m[0]),str(m[1])):i for i,m in enumerate(M)};checks=[]
def ck(k,v,e):checks.append(dict(check=k,actual=v,expected=e,match=v==e));assert v==e,(k,v,e)
W=list(csv.DictReader((R/'results/Stage4_S14_moments_final/S14_exact_moment_endpoint_witnesses.csv').open()));seen={};n=0
for w in W:
 u,d,q,sign=w['DUID'],w['date'],int(w['quarter']),int(w['sign']);i=ids[u,d];x=np.maximum(0,A['y'][i]);S=int(x.sum());pr=A['rrp'][i];op=A['rop'][i];h=(pr>=200*10**5).astype(np.int64);j=np.repeat(pr.reshape(-1,12).sum(1),12);B=np.array([np.ones(288,dtype=np.int64),pr,h,j,op]);assert S>0
 support={int(z.split(':')[0]):F(z.split(':')[1]) for z in w['primal_support'].split(';')};assert all(v>=0 for v in support.values())
 # Recompute all FIVE moments, including the linearly dependent rows, without relying on rank selection.
 b=[F(sum(int(t)*int(z) for t,z in zip(row,x)),S) for row in B]
 for k,row in enumerate(B):assert sum(F(int(row[j]))*v for j,v in support.items())==b[k]
 val=sum(v for i,v in support.items() if (q-1)*72<=i<q*72);assert val==F(w['exact_share'])
 ix=list(map(int,w['basis_rows'].split(';')));dual=list(map(F,w['dual'].split(';')));assert len(ix)==len(dual)
 den=math.lcm(*(v.denominator for v in dual));du=[int(v*den) for v in dual]
 for t in range(288):assert sum(int(B[j,t])*k for j,k in zip(ix,du))<=den*sign*int((q-1)*72<=t<q*72)
 assert sum(dual[k]*b[j] for k,j in enumerate(ix))==sign*val
 key=(u,d,q,sign);assert key not in seen;seen[key]=val;n+=1
ck('exact independent endpoint certificates',n,2904)
resolved=0;unresolved=0;paired=0
for u,d,q,s in seen:
 if s!=1:continue
 L,U=seen[u,d,q,1],seen[u,d,q,-1];i=ids[u,d];x=np.maximum(0,A['y'][i]);v=F(int(x[(q-1)*72:q*72].sum()),int(x.sum()));assert L<=v<=U
 if L>=F(1,4) or U<F(1,4):resolved+=1
 else:assert L<F(1,4)<=U;unresolved+=1;paired+=1
ck('positive resolved',resolved,37);ck('two opposite-decision feasible endpoint witnesses',paired,1415);ck('undefined domain questions',sum(4 for i,m in enumerate(M) if m[3]!='load' and m[1]!='2022-07-05' and not np.maximum(A['y'][i],0).any()),468)
r=list(csv.DictReader((R/'results/Stage4_S13/S13_twohour_paths.csv').open()));g={(w['DUID'],w['date'],int(w['mode']),int(w['policy']),int(w['domain'])):int(w['disclosed']) for w in r};keys={(w['DUID'],w['date'],int(w['set'])) for w in r};assert len(keys)==480
for s,e in [(1,(224,96,0)),(2,(106,54,0))]:
 v=[g[u,d,1,0,0]-g[u,d,2,0,0] for u,d,t in keys if t==s];ck(f'direct vs separate chronological set{s}',[sum(z<0 for z in v),sum(z==0 for z in v),sum(z>0 for z in v)],list(e))
 v1=[g[u,d,1,0,1]-g[u,d,2,0,1] for u,d,t in keys if t==s];ck(f'domain-field absolute difference set{s}',sum(v1),sum(v))
v=[g[u,d,1,1,1]-g[u,d,0,1,1] for u,d,s in keys if s==2];ck('joint ABS vs range ABS, second set/domain',[sum(z<0 for z in v),sum(z==0 for z in v),sum(z>0 for z in v)],[35,43,82]);ck('second set/domain cost difference',sum(v),177)
Q={'status':'PASS','checks':checks,'five_moment_equalities':n*5,'dual_inequalities':n*288,'scope':'Read-only exact verification of saved primal/dual endpoint witnesses, including dependent original moment rows, and S13 fixed path comparisons; not a new experiment.'};(O/'independent_QA.json').write_text(json.dumps(Q,indent=2));print(Q)
