"""Reconstructed R46 S10.3/S11.1 retrospective replay from locked July source inputs.
Use exact integer scaled observations, prices, envelope and certificate arithmetic.
Full-reference compatibility is used only to classify retrospective workloads, not in policy decisions.
"""
import argparse,csv,json
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as F
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True)
A=np.load(a.cohort);meta=A['metadata'];Y=A['y'];P=A['rrp'];N=288;ix=np.arange(N);X=10**6;TH=[t*12*10**11 for t in (1000,10000,100000,1000000)]
masks=[(step,phase,sorted({0,287,*range(phase,N,step)})) for step in (6,12) for phase in (0,step//2)];assert sum(len(j) for s,p,j in masks)==150
rates={'PUMP1':120,'PUMP2':120,'SNOWYP':120,'SHPUMP':12};pols=('Time','Abs','Width','PriceWidth')
rows=[];stats={};compat={}
def ans(L,U):return [1 if L>=t else 0 if U<t else -1 for t in TH]
def interp(y,known,w):
 s=F(0)
 for i,j in zip(known[:-1],known[1:]):
  for k in range(i,j):s+=F((j-k)*int(y[i])+(k-i)*int(y[j]),j-i)*int(w[k])
 s+=int(y[-1])*int(w[-1]);return [s>=t for t in TH]
def replay(y,w,r,known,pol,truth,full_compatible):
 y=np.array(y,dtype=np.int64);w=np.array(w,dtype=np.int64);known=np.array(known,dtype=int);hidden=np.ones(N,dtype=bool);hidden[known]=False
 L=np.maximum(0,(y[known,None]-r*np.abs(known[:,None]-ix)).max(axis=0));U=(y[known,None]+r*np.abs(known[:,None]-ix)).min(axis=0)
 if np.any(L>U) or np.any(y[known]<0) or np.any(y[known]<L[known]) or np.any(y[known]>U[known]):return 0,0,True,0,True
 # Python arbitrary precision object integers, exact signed dot products.
 wo=w.astype(object);wp=np.maximum(w,0).astype(object);wn=np.minimum(w,0).astype(object)
 def bounds():return int(wp@L+wn@U),int(wp@U+wn@L)
 lo,hi=bounds();initial=sum(v<0 for v in ans(lo,hi));reads=0
 if full_compatible:assert lo<=truth<=hi
 # scores are kept exact: maximum product on this data fits int64 per coordinate; guard.
 assert int(np.max(np.abs(w)))*int(np.max(U-L)) < 2**63
 while -1 in ans(lo,hi):
  h=np.flatnonzero(hidden);assert len(h)>0
  if pol=='Time':i=h[0]
  elif pol=='Abs':i=h[np.argmax(np.abs(w[h]))]
  elif pol=='Width':i=h[np.argmax((U-L)[h])]
  else:i=h[np.argmax(np.abs(w[h])*(U-L)[h])]
  reads+=1;v=int(y[i]);hidden[i]=False
  if v<0 or not int(L[i])<=v<=int(U[i]):return initial,reads,True,0,False
  L=np.maximum(L,v-r*np.abs(ix-i));U=np.minimum(U,v+r*np.abs(ix-i));assert np.all(L<=U)
  lo,hi=bounds()
  if full_compatible:assert lo<=truth<=hi
 final=ans(lo,hi);assert -1 not in final;wrong=sum(bool(q)!=(truth>=t) for q,t in zip(final,TH))
 if full_compatible:assert wrong==0
 return initial,reads,False,wrong,False
for z,m in enumerate(meta):
 u,day,region,cl=map(str,m)
 if u not in rates or day=='2022-07-05':continue
 y=Y[z];w=P[z];r=rates[u]*5*X;ok=bool(np.min(y)>=0 and np.max(np.abs(np.diff(y)))<=r);compat[u,day]=ok;truth=sum(int(i)*int(j) for i,j in zip(y,w));ref=[truth>=t for t in TH]
 for step,phase,known in masks:
  itp=interp(y,known,w);err=sum(i!=j for i,j in zip(itp,ref))
  for pol in pols:
   initial,n,conf,wrong,early=replay(y,w,r,known,pol,truth,ok)
   rows.append(dict(DUID=u,date=day,step=step,phase=phase,policy=pol,compatible=int(ok),initial_points=len(known),initial_unresolved=initial,reads=n,conflict=int(conf),initial_conflict=int(early),wrong_at_stop=wrong,interpolation_errors=err))
 print(u,day,ok,flush=True) if day.endswith('-31') else None
with (O/'S10_S11_policy_paths.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
checks=[]
def ck(label,actual,expected):checks.append({'check':label,'actual':actual,'expected':expected,'pass':actual==expected})
for u in rates:ck(u+' compatible days',sum(v for (u2,d),v in compat.items() if u2==u),{'PUMP1':30,'PUMP2':30,'SNOWYP':27,'SHPUMP':10}[u])
for label,us,expected in [('S10 QLD',('PUMP1','PUMP2'),(57224,50129,54806,48075)),('S11 NSW',('SNOWYP','SHPUMP'),(34699,33608,33451,32074))]:
 rr=[r for r in rows if r['DUID'] in us and r['compatible']];v=tuple(sum(r['reads'] for r in rr if r['policy']==p) for p in pols);ck(label+' reads',v,expected)
 ck(label+' initial unresolved',sum(r['initial_unresolved'] for r in rr if r['policy']=='Time'),624 if label.startswith('S10') else 387)
 ck(label+' interpolation errors',sum(r['interpolation_errors'] for r in rr if r['policy']=='Time'),12 if label.startswith('S10') else 0)
 ck(label+' correct',sum(r['wrong_at_stop']+r['conflict'] for r in rr),0)
 by=defaultdict(dict)
 for r in rr:by[r['DUID'],r['date'],r['step'],r['phase']][r['policy']]=r['reads']
 diff=[d['PriceWidth']-min(d[p] for p in pols[:3]) for d in by.values()];ck(label+' win/tie/loss',(sum(v<0 for v in diff),sum(v==0 for v in diff),sum(v>0 for v in diff)),(173,43,24) if label.startswith('S10') else (74,56,18))
for u,e in [('SNOWYP',(24786,23888,23623,22433)),('SHPUMP',(9913,9720,9828,9641))]:ck(u+' reads',tuple(sum(r['reads'] for r in rows if r['DUID']==u and r['compatible'] and r['policy']==p) for p in pols),e)
rr=[r for r in rows if not r['compatible']];ck('S32 conflict counts',tuple(sum(r['conflict'] for r in rr if r['policy']==p) for p in pols),(80,69,42,44));ck('initial conflicts',sum(r['initial_conflict'] for r in rr if r['policy']=='Time'),6);ck('wrong at non-conflict stops',sum(r['wrong_at_stop'] for r in rr),0)
Q={'status':'PASS' if all(x['pass'] for x in checks) else 'MISMATCH','scope':'S10.3 and S11.1 fixed masked point-record replay; not all S10/S11 focal integrals or original verifier test counts. Exact integer arithmetic; recovered original July data.','checks':checks,'paths':len(rows),'compatible_paths':sum(r['compatible'] for r in rows),'incompatible_paths':sum(not r['compatible'] for r in rows),'reveal_count':sum(r['reads'] for r in rows)};(O/'S10_S11_QA.json').write_text(json.dumps(Q,indent=2));print(json.dumps(Q,indent=2))
