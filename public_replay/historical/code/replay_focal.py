"""Exact reconstructed S10.1–S10.2 and S11.2 interval-envelope/price diagnostics, frozen July scope."""
import argparse,csv,json,itertools,math
from pathlib import Path
from fractions import Fraction as F
import numpy as np
p=argparse.ArgumentParser();p.add_argument('--cohort',type=Path,required=True);p.add_argument('--price-ledger',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();O=a.out;O.mkdir(parents=True,exist_ok=True)
z=np.load(a.cohort);m=z['metadata'];y=z['y']; checks=[]
def ck(k,v,e):checks.append({'check':k,'actual':v,'expected':e,'pass':v==e})
def roundstr(x,n=3):return f'{float(x):.{n}f}'
for u,e in [('PUMP1',(8928,1689,640,'248.65999')),('PUMP2',(8928,2283,38,'246.20000'))]:
 v=y[m[:,0]==u].ravel();ck(u+' registration compatibility',(len(v),int((v>240e6).sum()),int((v>245e6).sum()),roundstr(F(int(v.max()),10**6),5)),e)
i=np.where((m[:,0]=='PUMP1')&(m[:,1]=='2022-07-05'))[0][0];raw=list(map(lambda x:F(int(x),10**6),y[i]));v=raw[100:187];assert len(v)==87
with a.price_ledger.open() as f: pr=list(csv.DictReader(f));assert len(pr)==86
w=[('energy',[F(1)]*86),('rrp0',[F(r['RRP0_AUD_per_MWh']) for r in pr]),('rrp1',[F(r['RRP1_AUD_per_MWh']) for r in pr]),('spread0',[F(r['ROP0_AUD_per_MWh'])-F(r['RRP0_AUD_per_MWh']) for r in pr]),('spread1',[F(r['ROP1_AUD_per_MWh'])-F(r['RRP1_AUD_per_MWh']) for r in pr])]
assert all(x>=0 for _,ww in w for x in ww)
# Exact integral of upper/lower envelope of affine functions (t measured in minutes).
def integrate(lines,fn):
 q={F(0),F(5)}
 for (b,s),(c,t) in itertools.combinations(lines,2):
  if s!=t:
   x=(c-b)/(s-t)
   if 0<x<5:q.add(x)
 q=sorted(q);return sum((fn(b+s*l for b,s in lines)+fn(b+s*r for b,s in lines))*(r-l)/120 for l,r in zip(q,q[1:]))
def E(x,end,cap=None):
 L=[(F(0),F(0)),(x,F(-120))];U=[(x,F(120))]
 if end is not None:L.append((end-600,F(120)));U.append((end+600,F(-120)))
 if cap is not None:U.append((F(cap),F(0)))
 return integrate(L,max),integrate(U,min)
results={};rows=[]
for label,cap,extra in [('rate_only',None,False),('cap250',250,False),('right_endpoint',None,True)]:
 es=[E(v[k],v[k+1] if k<85 or extra else None,cap) for k in range(86)];a0=[a for a,b in es];b0=[b for a,b in es]
 results[label]={k:(sum(a*t for a,t in zip(a0,ww)),sum(b*t for b,t in zip(b0,ww))) for k,ww in w}
 for j,(l,u) in enumerate(es):rows.append({'scope':label,'label':pr[j]['label'],'lower_MWh':str(l),'upper_MWh':str(u),'spread1_weight':str(w[-1][1][j]),'width_AUD':str(w[-1][1][j]*(u-l))})
 if extra:final=(a0,b0)
expected={'rate_only':{'energy':('611.400','2599.648'),'rrp0':('0.804146','4.387908'),'rrp1':('1.955156','9.061959'),'spread1':('2.231361','54.369975')},'cap250':{'energy':('611.400','1691.450'),'rrp0':('0.804146','3.185142'),'rrp1':('1.955156','6.195851'),'spread1':('2.231361','50.949510')},'right_endpoint':{'energy':('615.498','2587.105'),'spread1':('2.231361','54.369975')}}
for scope,vs in expected.items():
 for k,e in vs.items():ck(scope+' '+k,tuple(roundstr(x if k=='energy' else x/10**6,3 if k=='energy' else 6) for x in results[scope][k]),e)
a0,b0=final;ww=w[-1][1];l,u=results['right_endpoint']['spread1'];d=[p*(b-a) for a,b,p in zip(a0,b0,ww)];order=sorted(range(86),key=lambda j:(-d[j],j));ck('dominant interval labels',tuple(pr[j]['label'][-8:-3] for j in order[:3]),('08:25','08:30','09:20'));rem=[sum(d)-sum(d[j] for j in order[:k]) for k in (1,2,3)];ck('residual widths',tuple(roundstr(x,3) for x in rem),('23269864.742','8918640.662','768.388'))
# 1504 MWh total hypothetical tightening via exact bounded allocation.
def allocate(desc):
 e=a0.copy();r=F(1504)-sum(e)
 for j in sorted(range(86),key=lambda k:((-1 if desc else 1)*ww[k],k)):
  x=min(r,b0[j]-e[j]);e[j]+=x;r-=x
 assert r==0;return sum(x*p for x,p in zip(e,ww))
ck('1504 MWh aggregate constraint unchanged', (allocate(False)==l,allocate(True)==u),(True,True))
fail=sum(l+sum(d)-sum(d[j] for j in s)>=5_000_000 for k in range(3) for s in itertools.combinations(range(86),k));ck('0-2 exact review sets cannot certify negative',fail,3742);ck('top3 possible negative',l+rem[-1]<5_000_000,True)
with (O/'focal_interval_bounds.csv').open('w',newline='') as f:w0=csv.DictWriter(f,fieldnames=list(rows[0]));w0.writeheader();w0.writerows(rows)
q={'status':'PASS' if all(r['pass'] for r in checks) else 'MISMATCH','scope':'S10 focal conditional envelope and S11.2 interval review, exact rational reconstructed calculations; no physical or settlement certificate.','checks':checks,'bounds':{k:{n:[str(x) for x in v] for n,v in r.items()} for k,r in results.items()}};(O/'focal_QA.json').write_text(json.dumps(q,indent=2));print(q['status'],len(checks),[r for r in checks if not r['pass']])
