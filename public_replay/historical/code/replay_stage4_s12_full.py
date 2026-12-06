"""Complete the specified S12 source-summary suite (7 mask/block designs x 5 precisions x 5 named modes).
Retain previous executed rows and run only missing configurations. This reconstruction of the full
configuration cross product is checked against the recovered R46 suite counts; original code is unavailable.
"""
from pathlib import Path
import csv,json,bisect,collections
ns={'__name__':'inherited_S12'};exec(Path(__file__).with_name('replay_s12.py').read_text().split('# Main no-initial daily table')[0],ns)
O=ns['O'];run=ns['run'];Y=ns['Y'];W=ns['P0'];meta=ns['meta'];ev=ns['ev'];TH=ns['TH'];X=10**6;N=288
root=Path(__file__).resolve().parent.parent/'results';masks=[(s,p,sorted({0,287,*range(p,N,s)})) for s in (6,12) for p in (0,s//2)]
old={}
for x in csv.DictReader((root/'S12_outputs/S12_no_initial_replay.csv').open()):old[(x['DUID'],x['date'],int(x['block_points']),int(round(float(x['epsilon_MW'])*X)),x['mode'],x['policy'],0,0)]=(int(x['initial_resolved']),int(x['raw_reveals']),int(x['disclosed']))
for x in csv.DictReader((root/'Stage4_S12/S12_masked_1MW.csv').open()):old[(x['DUID'],x['date'],12,X,x['mode'],x['policy'],int(x['step']),int(x['phase']))]=(int(x['initial_resolved']),int(x['reveals']),int(x['total']))
rr=[];bad=[];checked=0;new=0
# S12.3 separately rounded summaries incorrectly treated as exact. Independent integer calculation.
def wrong_exact_report(y,p,n,ini,ep):
 y=list(map(int,y));p=list(map(int,p));ini=set(ini);L=U=0
 for a in range(0,N,n):
  ids=list(range(a,a+n));vals=[y[i] for i in ids];g=2*ep;l=((min(vals)+ep)//g)*g;u=((max(vals)+ep)//g)*g;s=n*((sum(vals)+n*ep)//(n*g))*g
  known=[i for i in ids if i in ini];hidden=[i for i in ids if i not in ini];m=len(hidden);rem=s-sum(y[i] for i in known)-m*l;c=u-l
  if any(not l<=y[i]<=u for i in known) or not 0<=rem<=m*c:return None
  ww=sorted(p[i] for i in hidden);kw=sum(p[i]*y[i] for i in known);base=kw+l*sum(ww)
  if c:
   q,r=divmod(rem,c);L+=base+c*sum(ww[:q])+(r*ww[q] if r else 0);rev=ww[::-1];U+=base+c*sum(rev[:q])+(r*rev[q] if r else 0)
  else:L+=base;U+=base
 return L,U
for n,s,p,ini in [(12,s,p,m) for s,p,m in masks]+[(w,0,0,[]) for w in (12,24,288)]:
 for ep in (0,100000,1000000,5000000,10000000):
  for i in ev:
   uid,day=map(str,meta[i,:2]);truth=sum(int(v)*int(w) for v,w in zip(Y[i],W[i]));
   if ep:
    z=wrong_exact_report(Y[i],W[i],n,ini,ep);contra=z is None;exc=not contra and not z[0]<=truth<=z[1];wrong=0 if contra else sum((z[0]>=t and truth<t) or (z[1]<t and truth>=t) for t in TH)
    bad.append(dict(DUID=uid,date=day,block=n,step=s,phase=p,epsilon_MW=ep/X,rejected=int(contra),reference_excluded=int(exc),wrong=wrong))
   for mode,policy in [('range','price'),('marginal','price'),('joint','time'),('joint','price'),('joint','center')]:
    key=(uid,day,n,ep,mode,policy,s,p)
    if key in old:vals=old[key];origin='inherited_executed';checked+=1
    else:vals=run(Y[i],W[i],n,ep,mode,policy,ini);origin='stage4_replay';new+=1
    rr.append(dict(DUID=uid,date=day,block=n,step=s,phase=p,epsilon_MW=ep/X,mode=mode,policy=policy,initial_resolved=vals[0],reads=vals[1],disclosed=vals[2],origin=origin))
  print(n,s,p,ep,'paths',len(rr),flush=True)
for name,data in [('S12_full_suite_paths.csv',rr),('S12_rounded_as_exact.csv',bad)]:
 with (O/name).open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
v=[sum(x[k] for x in bad) for k in ('rejected','reference_excluded','wrong')];Q=dict(scope='Specified full cross-product reconstruction. Existing executed rows retained; all new paths use exact S12 engine. Original historical independent dual verifier, intermediate-count and predecessor ledger not claimed.',paths=len(rr),new_paths=new,inherited_paths=checked,answers=4*len(rr),zero_precision_paths=sum(x['epsilon_MW']==0 for x in rr),reveal_count=sum(x['reads'] for x in rr),mis_spec_workloads=len(bad),mis_spec_counts=v,expected_mis_spec_counts=[512,33,7],wrong_by_precision={str(e):sum(x['wrong'] for x in bad if x['epsilon_MW']==e) for e in (.1,1,5,10)},status='PASS' if len(rr)==7000 and v==[512,33,7] else 'PARTIAL_MATCH');(O/'S12_full_QA.json').write_text(json.dumps(Q,indent=2));print(Q,flush=True)
