"""R46 S12 source-summary replay from byte-locked July source extraction.
Reconstructed implementation, not recovered historical executable. Exact integer MW and price arithmetic.
"""
from pathlib import Path
import argparse,csv,json,collections,bisect
import numpy as np
P=argparse.ArgumentParser();P.add_argument('--cohort',type=Path,required=True);P.add_argument('--out',type=Path,required=True);args=P.parse_args();O=args.out;O.mkdir(parents=True,exist_ok=True)
A=np.load(args.cohort);meta=A['metadata'];Y=A['y'];P0=A['rrp'];N=288;X=10**6;TH=[t*12*10**11 for t in (1000,10000,100000,1000000)]
D=[i for i,r in enumerate(meta) if r[0] in ('SNOWYP','SHPUMP') and r[1]!='2022-07-05'];dates=sorted({meta[i,1] for i in D});ev=[i for i in D if meta[i,1] in dates[10:]];assert len(ev)==40
class Block:
 def __init__(self,y,p,ix,eps,mode,initial):
  self.y=y;self.p=p;self.n=len(ix);self.mode=mode;self.indices=list(ix);self.h=sorted([i for i in ix if i not in initial],key=lambda i:(p[i],i));v=[y[i] for i in ix];s=sum(v);n=len(v)
  if eps:
   grid=2*eps;self.l=((min(v)+eps)//grid)*grid-eps;self.u=((max(v)+eps)//grid)*grid+eps;mu=((s+n*eps)//(n*grid))*grid;self.a=n*(mu-eps);self.b=n*(mu+eps)
  else:self.l=min(v);self.u=max(v);self.a=self.b=s
  self.known=sum(y[i] for i in ix if i in initial);self.kw=sum(y[i]*p[i] for i in ix if i in initial);self.update()
 def update(self):
  h=self.h;m=len(h);l=self.l;u=self.u;c=u-l;ps=[self.p[i] for i in h];self.ps=ps
  if self.mode=='range':a=m*l;b=m*u
  else:a=max(m*l,self.a-self.known);b=min(m*u,self.b-self.known)
  assert a<=b
  if not m:self.L=self.U=self.kw;self.width=0;return
  lm=max(l,a-(m-1)*u);um=min(u,b-(m-1)*l);self.width=um-lm
  if self.mode=='marginal':self.L=self.kw+sum(min(w*lm,w*um) for w in ps);self.U=self.kw+sum(max(w*lm,w*um) for w in ps);return
  if self.mode=='range':self.L=self.kw+sum(min(w*l,w*u) for w in ps);self.U=self.kw+sum(max(w*l,w*u) for w in ps);return
  def ext(w):
   # sorted coefficients in increasing order
   nneg=bisect.bisect_left(w,0);rem=min(b,max(a,m*l+nneg*c))-m*l;val=l*sum(w)
   if c:
    q,r=divmod(rem,c);val+=c*sum(w[:q]);val+=r*w[q] if r else 0
   else:assert rem==0
   return val
  self.L=self.kw+ext(ps);self.U=self.kw-ext([-w for w in reversed(ps)]);assert self.L<=self.U
 def best(self,policy):
  if not self.h:return None
  h=self.h;w=self.width
  if w==0:return None
  if policy=='time':return (0,-min(h),min(h))
  if policy=='price':
   z=max(abs(self.ps[0]),abs(self.ps[-1]));i=min(i for i in h if abs(self.p[i])==z);return (z*w,-i,i)
  m=len(h);m2=self.ps[(m-1)//2]+self.ps[m//2];z=max(abs(2*self.ps[0]-m2),abs(2*self.ps[-1]-m2));i=min(i for i in h if abs(2*self.p[i]-m2)==z);return(z*w,-i,i)
 def reveal(self,i):
  self.h.remove(i);v=self.y[i];assert self.l<=v<=self.u;self.known+=v;self.kw+=v*self.p[i];self.update()

def run(y,p,n,eps,mode,policy,initial=()):
 y=list(map(int,y));p=list(map(int,p));ini=set(initial);truth=sum(x*w for x,w in zip(y,p));ref=[truth>=t for t in TH]
 blocks=[Block(y,p,range(a,a+n),eps,mode,ini) for a in range(0,N,n)]
 L=sum(b.L for b in blocks);U=sum(b.U for b in blocks);assert L<=truth<=U
 def answers(L,U):return [1 if L>=t else 0 if U<t else -1 for t in TH]
 a=answers(L,U);initial_res=sum(z>=0 for z in a);reads=0
 for z,t in zip(a,ref):assert z<0 or bool(z)==t
 # Ranking using only current public bounds and prices, no hidden y.
 while -1 in a:
  v=max((b.best(policy) for b in blocks if b.best(policy) is not None),default=None)
  if v is None:raise RuntimeError(('unresolved with no candidates',L,U,truth))
  i=v[2];b=blocks[i//n];oldL,oldU=b.L,b.U;b.reveal(i);reads+=1;L+=b.L-oldL;U+=b.U-oldU;assert L<=truth<=U
  a=answers(L,U)
 assert list(map(bool,a))==ref
 return initial_res,reads,len(ini)+reads+len(blocks)*(2 if mode=='range' else 3)
# Main no-initial daily table S34; Figure 2 fixed 1 MW sensitivity; all four S34 policy rows.
configs=[]
for eps in (0,100000,1000000,5000000,10000000):
 for mode,pol in (('range','price'),('joint','time'),('joint','price'),('joint','center')):configs.append((288,eps,mode,pol))
for n in (12,24):
 for mode,pol in (('range','price'),('joint','price'),('joint','center')):configs.append((n,1000000,mode,pol))
rows=[];summary={}
for n,eps,mode,pol in configs:
 rec=[]
 for i in ev:
  ar,reads,total=run(Y[i],P0[i],n,eps,mode,pol)
  r=dict(DUID=meta[i,0],date=meta[i,1],block_points=n,epsilon_MW=eps/X,mode=mode,policy=pol,initial_resolved=ar,raw_reveals=reads,disclosed=total);rows.append(r);rec.append(r)
 key=f'{n}/{eps}/{mode}/{pol}';summary[key]={k:sum(r[k] for r in rec) for k in ('initial_resolved','raw_reveals','disclosed')};print(key,summary[key],flush=True)
with (O/'S12_no_initial_replay.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
expected={0:(136,7483,3170,2783,1403),100000:(133,7638,3624,3143,1646),1000000:(128,8515,4629,4303,2798),5000000:(115,8662,6008,5907,4817),10000000:(102,8759,6366,6492,5461)}
checks=[]
for eps,e in expected.items():
 a=tuple([summary[f'288/{eps}/joint/time']['initial_resolved']]+[summary[f'288/{eps}/{m}/{p}']['disclosed'] for m,p in (('range','price'),('joint','time'),('joint','price'),('joint','center'))]);checks.append({'check':f'Table S34 {eps/X}MW','expected':e,'actual':a,'pass':a==e})
for n,m,p,e in [(12,'range','price',3261),(12,'joint','price',3990),(24,'range','price',2877),(24,'joint','price',2595)]:
 a=summary[f'{n}/1000000/{m}/{p}']['disclosed'];checks.append({'check':f'Figure 2b {n} {m}/{p}','expected':e,'actual':a,'pass':a==e})
Q={'status':'PASS' if all(r['pass'] for r in checks) else 'MISMATCH','scope':'Reconstructed no-initial source-summary replay on original July archive for the 40 prespecified NSW evaluation pump-days; not original historical code. No new empirical population.','checks':checks,'paths':len(rows),'terminal_answers':4*len(rows),'summary':summary,'newly_recovered_figure2b_centered_counts':{f'{n}points':summary[f'{n}/1000000/joint/center']['disclosed'] for n in (12,24)}};(O/'S12_no_initial_QA.json').write_text(json.dumps(Q,indent=2));print(json.dumps({'status':Q['status'],'checks':checks,'figure2b':Q['newly_recovered_figure2b_centered_counts']},indent=2),flush=True)
