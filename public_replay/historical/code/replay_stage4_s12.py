"""Targeted S12 reconstruction: 1 MW masked workload, fixed-report precision grid."""
from pathlib import Path
import csv,json,bisect
ns={'__name__':'inherited_S12'};exec(Path(__file__).with_name('replay_s12.py').read_text().split('# Main no-initial daily table')[0],ns)
out=ns['O'];run=ns['run'];Y=ns['Y'];W=ns['P0'];meta=ns['meta'];ev=ns['ev'];TH=ns['TH'];X=10**6;N=288
masks=[(s,p,sorted({0,287,*range(p,N,s)})) for s in (6,12) for p in (0,s//2)]
rows=[];checks=[]
def ck(k,v,e):checks.append(dict(check=k,actual=v,expected=e,match=v==e))
def save(name,rr):
 with (out/name).open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rr[0]));w.writeheader();w.writerows(rr)
for mode,pol,expect,ini in [('range','price',18079,555),('marginal','price',21755,558),('joint','price',21240,606),('joint','center',21550,606)]:
 rr=[]
 for i in ev:
  for s,p,m in masks:
   ar,n,total=run(Y[i],W[i],12,X,mode,pol,m);rr.append(dict(DUID=meta[i,0],date=meta[i,1],step=s,phase=p,mode=mode,policy=pol,initial_resolved=ar,reveals=n,total=total))
 rows+=rr;ck(mode+'/'+pol+' disclosure',sum(r['total'] for r in rr),expect);ck(mode+'/'+pol+' initial resolved',sum(r['initial_resolved'] for r in rr),ini);print(mode,pol,checks[-2:],flush=True)
save('S12_masked_1MW.csv',rows)
def prepare(y,w,n,ini):
 ini=set(ini);blocks=[];truth=sum(int(v)*int(q) for v,q in zip(y,w))
 for a in range(0,N,n):
  ids=list(range(a,a+n));hidden=[i for i in ids if i not in ini];known=[i for i in ids if i in ini];v=[int(y[i]) for i in ids];ww=sorted(int(w[i]) for i in hidden);ps=[0]
  for k in ww:ps.append(ps[-1]+k)
  rw=[-z for z in ww[::-1]];rs=[0]
  for k in rw:rs.append(rs[-1]+k)
  blocks.append((min(v),max(v),sum(v),sum(int(y[i]) for i in known),sum(int(y[i])*int(w[i]) for i in known),ww,ps,rw,rs,n))
 return blocks,truth
def ext(w,ps,m,l,u,a,b):
 c=u-l;rem=min(b,max(a,m*l+bisect.bisect_left(w,0)*c))-m*l
 if not c:assert rem==0;return l*ps[-1]
 q,r=divmod(rem,c);return l*ps[-1]+c*ps[q]+(r*w[q] if r else 0)
def bounds(B,ep):
 L=U=0
 for mn,mx,s,k,kw,w,ps,rw,rs,n in B:
  m=len(w);l=mn-ep;u=mx+ep;a=max(m*l,s-n*ep-k);b=min(m*u,s+n*ep-k);assert a<=b
  L+=kw+ext(w,ps,m,l,u,a,b);U+=kw-ext(rw,rs,m,l,u,a,b)
 return L,U
def ans(l,u,t):return 1 if l>=t else 0 if u<t else -1
precision=[]; summary=[]
for lab,n,mm,e in [('hourly_masked',12,masks,(636,606,572,506,591)),('hourly_none',12,[(0,0,[])],(159,151,141,124,147)),('twohour_none',24,[(0,0,[])],(159,150,138,123,145)),('daily_none',288,[(0,0,[])],(136,128,114,103,120))]:
 cnt=[0]*5;censored=0
 for i in ev:
  for s,p,ini in mm:
   B,truth=prepare(Y[i],W[i],n,ini);cache={}
   def at(k):
    if k not in cache:
     l,u=bounds(B,k*10000);assert l<=truth<=u;cache[k]=(l,u)
    return cache[k]
   for j,k in enumerate((0,100,500,1000,200)):
    l,u=at(k);cnt[j]+=sum(ans(l,u,t)!=-1 for t in TH)
   l,u=at(0)
   for t in TH:
    a=ans(l,u,t)
    if a==-1:continue
    assert bool(a)==(truth>=t)
    if ans(*at(10000),t)!=-1:lo=10000;hi=None;censored+=1
    else:
     lo=0;hi=10000
     while hi-lo>1:
      k=(hi+lo)//2
      if ans(*at(k),t)!=-1:lo=k
      else:hi=k
     assert ans(*at(lo),t)==a and ans(*at(hi),t)==-1
    precision.append(dict(workload=lab,DUID=meta[i,0],date=meta[i,1],step=s,phase=p,threshold_AUD=t//(12*10**11),answer=a,last_safe_grid_0_01MW=lo,first_unresolved_grid_0_01MW='' if hi is None else hi,right_censored=int(hi is None)))
 ck('S35 '+lab,cnt,list(e));summary.append(dict(workload=lab,counts=cnt,right_censored=censored));print(lab,cnt,e,'censored',censored,flush=True)
ck('precision initially resolved',len(precision),1090);ck('precision right censored',sum(x['right_censored'] for x in precision),220)
save('S12_precision_grid_brackets.csv',precision)
Q=dict(status='PASS' if all(c['match'] for c in checks) else 'MISMATCH',scope='S12.3 four primary hourly masked policies at 1 MW and S35 fixed exact report tolerance grid. Not the full original 7000-path suite or departure/rounded-as-exact checks.',masked_paths=len(rows),masked_terminal_answers=len(rows)*4,precision_brackets=len(precision),checks=checks,summary=summary);(out/'S12_stage4_QA.json').write_text(json.dumps(Q,indent=2));print(Q['status'],flush=True)
