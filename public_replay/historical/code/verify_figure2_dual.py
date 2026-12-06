"""Second, direct recomputation of the two missing Figure 2 centered-policy counts.
Uses dual endpoint formula, rebuilds all blocks at each state, no first-replay class or cached bounds.
"""
from pathlib import Path
import argparse,json,csv,statistics
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
A=np.load(a.cohort);M=A['metadata'];Y=A['y'];P=A['rrp'];X=10**6;TH=[12*10**11*t for t in (1000,10000,100000,1000000)];N=288
D=[i for i,r in enumerate(M) if r[0] in ('SNOWYP','SHPUMP') and r[1]!='2022-07-05'];dates=sorted({M[i,1] for i in D});D=[i for i in D if M[i,1] in dates[10:]];assert len(D)==40
rows=[];count=0
for n in (12,24):
 for i in D:
  y=list(map(int,Y[i]));w=list(map(int,P[i]));truth=sum(v*c for v,c in zip(y,w));H=set();report=[]
  for st in range(0,N,n):
   ys=y[st:st+n];S=sum(ys);round2=lambda v:2*X*((v+X)//(2*X));l=round2(min(ys))-X;u=round2(max(ys))+X;mu=2*X*((S+n*X)//(n*2*X));report.append((st,l,u,n*(mu-X),n*(mu+X)))
  while True:
   L=U=0;best=None
   for st,l,u,aa,bb in report:
    h=[j for j in range(st,st+n) if j not in H];k=[j for j in range(st,st+n) if j in H];m=len(h);ss=sum(y[j] for j in k);val=sum(y[j]*w[j] for j in k);A0=max(m*l,aa-ss);B0=min(m*u,bb-ss);assert A0<=B0;L+=val;U+=val
    if not h:continue
    ws=[w[j] for j in h]
    def mn(ws):
     return max(min(lam*A0,lam*B0)+sum(min((q-lam)*l,(q-lam)*u) for q in ws) for lam in set(ws)|{0})
    L+=mn(ws);U-=mn([-q for q in ws]);width=min(u,B0-(m-1)*l)-max(l,A0-(m-1)*u);assert width>=0
    mid=sorted(ws);med2=mid[(m-1)//2]+mid[m//2]
    if width:
     for j in h:
      sc=(abs(2*w[j]-med2)*width,-j,j)
      if best is None or sc>best:best=sc
   assert L<=truth<=U;count+=1
   if all(L>=t or U<t for t in TH):
    assert all((L>=t)==(truth>=t) for t in TH);break
   assert best is not None;H.add(best[2])
  rows.append(dict(DUID=M[i,0],date=M[i,1],block_points=n,raw_reveals=len(H),disclosed=3*(N//n)+len(H)))
with (a.out/'figure2_dual_paths.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
totals={str(n):sum(r['disclosed'] for r in rows if r['block_points']==n) for n in (12,24)};assert totals=={'12':4088,'24':2641};q={'status':'PASS','paths':len(rows),'state_containment_checks':count,'counts':totals,'scope':'Second exact integer implementation using dual weighted extrema, same frozen source and centered ranking; not retrieval of original historical plot bytes.'};(a.out/'figure2_dual_QA.json').write_text(json.dumps(q,indent=2));print(q)
