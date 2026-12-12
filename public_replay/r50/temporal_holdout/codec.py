"""Frozen R49/pilot code excerpts; no change to serialization or decoder.
See FROZEN_LINEAGE.json. All evaluation parameters fixed before new source acquisition.
"""
import csv,hashlib,struct,json
from itertools import accumulate
import numpy as np
from scipy.optimize import linprog
from scipy.sparse import diags,vstack
N=288
J=np.array([a for k in (12,36,72) for a in range(N-k+1)],dtype=np.int64)
K=np.array([k for k in (12,36,72) for a in range(N-k+1)],dtype=np.int64)
def pack(v,b):return sum(int(x)<<(b*i) for i,x in enumerate(v)).to_bytes((len(v)*b+7)//8,'little')

def unpack(v,n,b):
 a=int.from_bytes(v,'little');return [(a>>(b*i))&((1<<b)-1) for i in range(n)]

def cumulative(x):
 h=max(1,(max(x)+30)//31);P=[0]+list(accumulate(x));q=[(2*s+h)//(2*h) for s in P];ds=[q[i+1]-q[i] for i in range(N)];assert min(ds)>=0 and max(ds)<=31
 return b'\x01'+h.to_bytes(8,'little')+pack(ds,5)

def forms(x):
 runs=[];v=x[0]
 for i in range(1,N):
  if x[i]!=v:runs.append((i,v));v=x[i]
 runs.append((N,v));pal=sorted(set(x));m=len(pal);b=(m-1).bit_length();return runs,pal,b,2+10*len(runs),2+8*m+(N*b+7)//8

def encode(x):
 assert len(x)==N and min(x)>=0
 if not any(x):return b'\x00'
 runs,pal,b,rl,pl=forms(x)
 if min(rl,pl)>189:return cumulative(x)
 if rl<=pl:
  assert len(runs)<=18;raw=bytes([2,len(runs)])+b''.join(struct.pack('<HQ',e,v) for e,v in runs)
 else:
  assert len(pal)<=8;idx={v:i for i,v in enumerate(pal)};raw=bytes([3,len(pal)])+b''.join(v.to_bytes(8,'little') for v in pal)+pack([idx[v] for v in x],b)
 return raw+bytes(189-len(raw))

def decode(payload):
 if payload==b'\x00':return 'zero',[0]*N
 assert len(payload)==189
 if payload[0]==1:
  h=int.from_bytes(payload[1:9],'little');assert h>0;q=[0]+list(accumulate(unpack(payload[9:],N,5)));l=[max(0,((2*v-1)*h+1)//2) for v in q];u=[((2*v+1)*h)//2 for v in q];l[0]=u[0]=0;l[-1]=max(1,l[-1]);return 'cum',(l,u)
 m=payload[1];assert m>0
 if payload[0]==2:
  assert m<=18;x=[];end=0;last=None
  for i in range(m):
   e,v=struct.unpack_from('<HQ',payload,2+10*i);assert end<e<=N and (last is None or v!=last);x.extend([v]*(e-end));end=e;last=v
  assert end==N and not any(payload[2+10*m:]);name='RLE'
 elif payload[0]==3:
  assert m<=8;pal=[int.from_bytes(payload[2+8*i:10+8*i],'little') for i in range(m)];assert pal==sorted(set(pal));b=(m-1).bit_length();pos=2+8*m;num=(N*b+7)//8;ids=unpack(payload[pos:pos+num],N,b);assert max(ids)<m and set(ids)==set(range(m));x=[pal[i] for i in ids];assert not any(payload[pos+num:]);name='palette'
 else:raise ValueError('tag')
 assert any(x);return name,x

def bounds(l,u,a,k):
 e=a+k
 if e<N:return N*max(0,l[e]-u[a])-k*u[N],N*(u[e]-l[a])-k*max(l[N],u[e])
 s=min(u[N],max(l[N],u[a]));return (N-k)*s-N*min(u[a],s),(N-k)*u[N]-N*l[a]

def offset_encode(x):
 raw=encode(x)
 if raw[0]!=1 or min(x)==0:return raw
 y=[v-min(x) for v in x];assert any(y) and min(y)==0
 return b'\x04'+cumulative(y)[1:]

def decode_offset(payload):
 if payload[0]!=4:return decode(payload)
 _,b=decode(b'\x01'+payload[1:]);return 'offset',b
def pla(p):
 knots=[0,N]
 for _ in range(17):
  best=None
  for a,b in zip(knots[:-1],knots[1:]):
   den=b-a
   if den<=1:continue
   j=np.arange(a+1,b);v=np.abs(p[j]*den-(p[a]*(b-j)+p[b]*(j-a)));i=int(v.argmax());num=int(v[i])
   if best is None or num*best[1]>best[0]*den:best=(num,den,int(j[i]))
  knots.append(best[2]);knots.sort()
 err=0
 for a,b in zip(knots[:-1],knots[1:]):
  den=b-a;j=np.arange(a+1,b);v=np.abs(p[j]*den-(p[a]*(b-j)+p[b]*(j-a)))
  if len(v):err=max(err,(int(v.max())+den-1)//den)
 dat=b'\1'+struct.pack('<Q',err)+b''.join(struct.pack('<HQ',j,int(p[j])) for j in knots[1:]);assert len(dat)==189;return dat

def decode_pla(dat):
 assert len(dat)==189 and dat[0]==1;err=struct.unpack('<Q',dat[1:9])[0];knots=[(0,0)]+list(struct.iter_unpack('<HQ',dat[9:]));assert len(knots)==19 and knots[-1][0]==N
 lo=np.zeros(N+1,dtype=np.int64);hi=lo.copy()
 for (a,v),(b,w) in zip(knots[:-1],knots[1:]):
  assert a<b and v<=w;den=b-a;j=np.arange(a,b+1);num=v*(b-j)+w*(j-a);lo[j]=np.maximum(0,(num+den-1)//den-err);hi[j]=num//den+err;lo[a]=hi[a]=v;lo[b]=hi[b]=w
 lo=np.maximum.accumulate(lo);hi=np.minimum.accumulate(hi[::-1])[::-1];lo[-1]=max(1,lo[-1]);assert np.all(lo<=hi);return lo,hi,err

D=diags([np.ones(N,dtype=np.int64),-np.ones(N-1,dtype=np.int64)],[0,-1],shape=(N,N),format='csr',dtype=np.int64)
A=vstack([D,-D],format='csr')
def candidate_anchors(p,l,u,a,k,which):
 e=a+k
 if which=='min':
  if e<N:anchors={0:0,a:u[a],e:max(l[e],u[a]),N:u[N]}
  else:t=min(u[N],max(l[N],u[a]));anchors={0:0,a:min(u[a],t),N:t}
 else:
  if e<N:anchors={0:0,a:l[a],e:u[e],N:max(l[N],u[e])}
  else:anchors={0:0,a:l[a],N:u[N]}
 z=list(l)
 for i,v in anchors.items():z[i]=v
 z=list(accumulate(z,max));assert all(lv<=v<=uv for lv,v,uv in zip(l,z,u)) and all(z[i]==v for i,v in anchors.items())
 y=p.copy();an=sorted(anchors.items())
 for (i,v),(j,w) in zip(an[:-1],an[1:]):
  for t in range(i,j+1):y[t]=min(w,max(v,y[t]))
 for i,v in an:y[i]=v
 return [[z[i+1]-z[i] for i in range(N)],[y[i+1]-y[i] for i in range(N)]]

def verified_alt(z,x,m,dat,a,k,t):
 # same actual offset is allowed, but not required by new payload. Test canonical encoder.
 alt=[int(v)+m for v in z];
 if len(alt)!=N or min(alt)<0 or sum(alt)<=0:return None
 tt=N*sum(alt[a:a+k])-k*sum(alt)
 if (tt>=0)==(t>=0):return None
 if offset_encode(alt)!=dat:return None
 return alt,tt

def exact_dual(res,c,b,lb,ub,shift,sign):
 Y=np.rint(res.ineqlin.marginals).astype(np.int64);L=np.rint(res.lower.marginals).astype(np.int64);U=np.rint(res.upper.marginals).astype(np.int64)
 if not (np.all(Y<=0) and np.all(L>=0) and np.all(U<=0) and np.array_equal(A.T@Y+L+U,c)):return None
 dot=lambda a,b:sum(int(i)*int(j) for i,j in zip(a,b))
 return dot(Y,b)+dot(L,lb)+dot(U,ub)+dot(c,shift)

def frozen_indices(y,a,k,mode):
 # Original fixed values preserve min, max, >8 distinct and >18 runs without assumptions about actual operational modes.
 ids=list(range(N));edges=[i for i in range(1,N) if y[i]!=y[i-1]];assert len(edges)>=18 and len(set(y))>=9
 if mode=='reverse':ids=ids[::-1];edges=edges[::-1]
 elif mode=='outside':ids.sort(key=lambda i:(a<=i<a+k,i));edges.sort(key=lambda i:(a<=i<a+k or a<=i-1<a+k,i))
 fixed={y.index(0),y.index(max(y))};distinct=set()
 for i in ids:
  if y[i] not in distinct:distinct.add(y[i]);fixed.add(i)
  if len(distinct)==9:break
 for i in edges[:18]:fixed.update((i-1,i))
 return sorted(fixed)
