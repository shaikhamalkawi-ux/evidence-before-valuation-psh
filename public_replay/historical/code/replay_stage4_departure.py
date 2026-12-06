"""S12 minimum departure and calibrated review replay. All calculations in doubled micro-MW, exact.
Uses original signed point record and prespecified 10-day calibration, 20-day evaluation.
"""
import argparse,csv,json,collections
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--s11-ledger',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True)
A=np.load(a.cohort);M=A['metadata'];Y=A['y']*2;W=A['rrp'];X=2*10**6;N=288;ix=np.arange(N);th=[t*12*10**5*X for t in (1000,10000,100000,1000000)];rates={'SNOWYP':120*5*X,'SHPUMP':12*5*X};D={ (str(m[0]),str(m[1])):i for i,m in enumerate(M) if m[0] in rates and m[1]!='2022-07-05'};dates=sorted({d for u,d in D});assert len(dates)==30
masks=[(s,p,sorted({0,287,*range(p,N,s)})) for s in (6,12) for p in (0,s//2)]
def dep(y,r):
 # Full-record maximum pair excess can be computed in linear time from extrema of y +/- r*i.
 ex=0;mn1=mn2=None
 for j,v in enumerate(map(int,y)):
  a=v-r*j;b=-v-r*j
  if mn1 is not None:ex=max(ex,a-mn1,b-mn2)
  mn1=a if mn1 is None else min(mn1,a);mn2=b if mn2 is None else min(mn2,b)
 assert ex%2==0;return max(0,-int(y.min()),ex//2)
def answer(l,u):return [1 if l>=t else 0 if u<t else -1 for t in th]
def run(y,w,r,d,known,signed=False):
 known=np.array(known,dtype=int);hidden=np.ones(N,dtype=bool);hidden[known]=False
 # Latent envelope: lower max(0, max cones - delta); upper min cones + delta.
 # Signed record envelopes from latent +/- delta, exact revealed coordinates.
 lc=(y[known,None]-r*np.abs(known[:,None]-ix)).max(0);uc=(y[known,None]+r*np.abs(known[:,None]-ix)).min(0)
 def bounds():
  if signed:lo=lc.copy();hi=uc.copy();bad=np.any(lo>hi)
  else:
   low=np.maximum(0,lc-d);up=uc+d;bad=np.any(low>up);lo=low-d;hi=up+d
  if bad:return None,None
  # At revealed coordinates the recorded y is known exactly; feasibility checked on latent envelopes.
  lo[~hidden]=y[~hidden];hi[~hidden]=y[~hidden];return lo,hi
 wp=np.maximum(w,0).astype(object);wn=np.minimum(w,0).astype(object);truth=int(w.astype(object)@y);reads=0
 while True:
  lo,hi=bounds()
  if lo is None:return reads,True,[],hidden
  L0=int(wp@lo+wn@hi);U0=int(wp@hi+wn@lo);ans=answer(L0,U0)
  if -1 not in ans:return reads,False,ans,hidden
  h=np.flatnonzero(hidden);assert len(h);scores=[int(abs(w[j]))*int(hi[j]-lo[j]) for j in h];j=int(h[max(range(len(h)),key=lambda k:scores[k])]);hidden[j]=False;reads+=1;lc=np.maximum(lc,y[j]-r*np.abs(ix-j));uc=np.minimum(uc,y[j]+r*np.abs(ix-j));assert reads<=N
full_dep={(u,d):dep(Y[i],rates[u]) for (u,d),i in D.items()};cal={u:max(full_dep[u,d] for d in dates[:10]) for u in rates};signed_cal={u:max(rates[u],max(int(np.abs(np.diff(Y[D[u,d]])).max()) for d in dates[:10])) for u in rates}
checks=[];rows=[]
def ck(k,v,e):checks.append(dict(check=k,actual=v,expected=e,match=v==e))
ck('calibration delta MW',{u:cal[u]/X for u in rates},{'SNOWYP':1.6,'SHPUMP':30.847655})
covered={'departure':0,'signed':0,'registered':0,'common':0};risk=0;reads_common=[0,0];full_common=0
for u in rates:
 for d in dates[10:]:
  i=D[u,d];y=Y[i];w=W[i];r=rates[u];dc=full_dep[u,d]<=cal[u];sc=int(np.abs(np.diff(y)).max())<=signed_cal[u];rc=full_dep[u,d]==0;covered['departure']+=dc;covered['signed']+=sc;covered['registered']+=rc;covered['common']+=dc and sc
  truth=int(w.astype(object)@y);ref=[truth>=t for t in th]
  for s,p,known in masks:
   for name,rate,delta,sgn,ok in [('departure',r,cal[u],False,dc),('signed',signed_cal[u],0,True,sc)]:
    n,conf,ans,hidden=run(y,w,rate,delta,known,sgn);wrong=sum(bool(x)!=z for x,z in zip(ans,ref));assert not ok or (not conf and wrong==0)
    if name=='departure' and not dc and not conf:risk+=1
    if dc and sc:reads_common[name=='signed']+=n
    rows.append(dict(DUID=u,date=d,step=s,phase=p,mode=name,compatible=int(ok),common=int(dc and sc),reads=n,conflict=int(conf),wrong=wrong))
   if dc and sc:full_common+=N-len(known)
ck('evaluation coverage',covered,{'departure':36,'signed':36,'registered':20,'common':36});ck('common workload additional reads',reads_common,[26191,29558]);ck('full common withheld',full_common,36072);ck('hidden departure conflicts',risk,11)
# Recreate final review mask of 48 historical hidden-conflict PriceWidth paths by running registered d=0.
# Original S11 stop is conditional despite unseen full conflict. Replay same known set, then expand to exact full departure.
retained=lost=0;nr=0
s11=list(csv.DictReader(a.s11_ledger.open()))
for v in s11:
 if v['DUID'] not in rates or v['policy']!='PriceWidth' or int(v['compatible']) or int(v['conflict']):continue
 u,d=v['DUID'],v['date'];i=D[u,d];y=Y[i];w=W[i];r=rates[u];s=int(v['step']);p=int(v['phase']);known=next(m for ss,pp,m in masks if (s,p)==(ss,pp));reads,conf,ans,h=run(y,w,r,0,known);assert not conf and reads==int(v['reads']);j=np.flatnonzero(~h);nr+=1;delta=full_dep[u,d];lc=(y[j,None]-r*np.abs(j[:,None]-ix)).max(0);uc=(y[j,None]+r*np.abs(j[:,None]-ix)).min(0);lo=np.maximum(0,lc-delta)-delta;hi=uc+2*delta;lo[j]=hi[j]=y[j];wp=np.maximum(w,0).astype(object);wn=np.minimum(w,0).astype(object);new=answer(int(wp@lo+wn@hi),int(wp@hi+wn@lo));retained+=sum(x==z for x,z in zip(new,ans));lost+=sum(x!=z for x,z in zip(new,ans))
ck('hidden-conflict workloads',nr,48);ck('departure-expanded retain/loss',[retained,lost],[77,115]);
with (O/'S12_departure_paths.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
Q=dict(status='PASS' if all(x['match'] for x in checks) else 'MISMATCH',scope='Reconstructed S12.1 minimum departure, first-ten-date calibration and held-out chronological evaluation; signed-rate calibration uses maximum of registered and observed absolute adjacent step on calibration dates. Original LP/784 boundary ledgers not asserted.',checks=checks,paths=len(rows),signed_rate_MW_per_5min={u:signed_cal[u]/X for u in rates});(O/'S12_departure_QA.json').write_text(json.dumps(Q,indent=2));print(Q,flush=True)
