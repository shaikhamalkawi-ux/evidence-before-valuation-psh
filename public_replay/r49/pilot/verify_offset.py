"""Independent encoding/decoding and witness checks. No import of producer scripts.
Usage: python verify_offset.py <R47 extracted root> <pilot outputs>
"""
import csv,hashlib,struct,zipfile,json,sys,datetime as dt,io
from pathlib import Path
from collections import defaultdict,Counter
from decimal import Decimal
from itertools import groupby,accumulate
import numpy as np
R,O=map(Path,sys.argv[1:]); cohort={r['DUID'] for r in csv.DictReader((R/'results/cohort.csv').open())};assert len(cohort)==30
p=next((R/'inputs').glob('*DISPATCH_UNIT_SCADA*.zip'));assert hashlib.sha256(p.read_bytes()).hexdigest()=='0ef066eb67aedeba5886270398eafcf4f14e4cf18a9a127e1accd9a20415aed0'
# Independent path: direct table column indices and literal source time parse.
rows=defaultdict(list)
with zipfile.ZipFile(p) as z,z.open(z.namelist()[0]) as f:
 for r in csv.reader(io.TextIOWrapper(f,encoding='utf-8-sig',newline='')):
  if len(r)<4 or r[2]!='UNIT_SCADA':continue
  if r[0]=='I':i=r.index('DUID');j=r.index('SETTLEMENTDATE');k=r.index('SCADAVALUE');continue
  if r[0]!='D' or r[i] not in cohort:continue
  t=dt.datetime.fromisoformat(r[j].replace('/','-'))-dt.timedelta(minutes=5)
  if not dt.datetime(2026,1,1)<=t<dt.datetime(2026,2,1):continue
  v=Decimal(r[k])*1000000;assert v.is_finite() and int(v)==v and t.minute%5==0 and t.second==0;rows[r[i],t.date().isoformat()].append((t.hour*12+t.minute//5,max(0,int(v))))
xmap={}
for key,rr in rows.items():
 rr=sorted(rr);assert [i for i,v in rr]==list(range(288));xmap[key]=np.array([v for i,v in rr],dtype=np.int64)
assert len(xmap)==930
N=288;J=np.array([a for k in (12,36,72) for a in range(N-k+1)]);K=np.array([k for k in (12,36,72) for a in range(N-k+1)])
def bitstream(v,b):
 # Pack with independent byte-wise bit accumulator, not producer big-integer summation.
 out=bytearray();acc=0;bits=0
 for t in v:
  acc|=int(t)<<bits;bits+=b
  while bits>=8:out.append(acc&255);acc>>=8;bits-=8
 if bits:out.append(acc&255)
 return bytes(out)
def enc(x):
 x=np.asarray(x,dtype=np.int64);assert x.shape==(N,) and x.min()>=0
 if not x.any():return b'\0','zero',x
 change=np.flatnonzero(x[1:]!=x[:-1])+1;ends=np.r_[change,N];values=x[np.r_[0,change]];pal,ix=np.unique(x,return_inverse=True);b=(len(pal)-1).bit_length()
 rle=2+10*len(ends);pd=2+8*len(pal)+(N*b+7)//8
 if min(rle,pd)<=189:
  if rle<=pd:dat=struct.pack('<BB',2,len(ends))+b''.join(struct.pack('<HQ',int(e),int(v)) for e,v in zip(ends,values));name='RLE'
  else:dat=struct.pack('<BB',3,len(pal))+struct.pack('<'+'Q'*len(pal),*map(int,pal))+bitstream(ix,b);name='palette'
  return dat.ljust(189,b'\0'),name,x
 m=int(x.min());y=x-m;h=max(1,(int(y.max())+30)//31);p=np.r_[0,np.cumsum(y)];q=(2*p+h)//(2*h);dif=np.diff(q);assert dif.min()>=0 and dif.max()<=31
 tag=4 if m>0 else 1;return struct.pack('<BQ',tag,h)+bitstream(dif,5),'offset' if m else 'cum',y

def prefix_bounds(data):
 h=struct.unpack_from('<Q',data,1)[0];bits=np.unpackbits(np.frombuffer(data[9:],dtype=np.uint8),bitorder='little').reshape(N,5);q=np.r_[0,np.cumsum(bits@np.array([1,2,4,8,16],dtype=np.int64))];l=np.maximum(0,((2*q-1)*h+1)//2);u=((2*q+1)*h)//2;l[0]=u[0]=0;l[-1]=max(1,l[-1]);return l,u

def window_bounds(l,u):
 e=J+K;L=N*np.maximum(0,l[e]-u[J])-K*u[-1];U=N*(u[e]-l[J])-K*np.maximum(l[-1],u[e]);m=e==N;s=np.minimum(u[-1],np.maximum(l[-1],u[J[m]]));L[m]=(N-K[m])*s-N*np.minimum(u[J[m]],s);U[m]=(N-K[m])*u[-1]-N*l[J[m]];return L,U
expected={(r['DUID'],r['date']):r for r in csv.DictReader((O/'offset_day_diagnostics_PRIVATE.csv').open())};w=list(csv.DictReader((O/'offset_fiber_witnesses_PRIVATE.csv').open()));wm={(r['DUID'],r['date'],int(r['start']),int(r['window_points'])):r for r in w};assert len(w)==len(wm)==1170
seen=set();qa=Counter();by=Counter()
for key,x in sorted(xmap.items()):
 dat,kind,y=enc(x);r=expected[key];assert len(dat)==int(r['bytes']) and kind==r['mode'];qa['payload_size_and_mode']+=1
 if not x.any():assert dat==b'\0';continue
 p=np.r_[0,np.cumsum(x)];t=N*(p[J+K]-p[J])-K*p[-1]
 if kind in ('RLE','palette'):
  # Independent decoder of exact branch.
  count=dat[1]
  if dat[0]==2:
   vals=list(struct.iter_unpack('<HQ',dat[2:2+10*count]));prev=0;rec=[]
   for end,v in vals:rec.extend([v]*(end-prev));prev=end
   assert prev==N and not any(dat[2+10*count:])
  else:
   pal=struct.unpack_from('<'+'Q'*count,dat,2);b=(count-1).bit_length();pos=2+8*count;n=(N*b+7)//8
   if b:idx=np.unpackbits(np.frombuffer(dat[pos:pos+n],dtype=np.uint8),bitorder='little')[:N*b].reshape(N,b)@np.array([2**i for i in range(b)],dtype=np.int64)
   else:idx=np.zeros(N,dtype=np.int64)
   rec=[pal[i] for i in idx];assert not any(dat[pos+n:])
  assert np.array_equal(rec,x);res=np.ones(len(J),bool);qa['exact_roundtrips']+=1
 else:
  l,u=prefix_bounds(dat);P=np.r_[0,np.cumsum(y)];assert np.all(l<=P) and np.all(P<=u);assert np.array_equal(t,N*(P[J+K]-P[J])-K*P[-1]);L,U=window_bounds(l,u);assert np.all(L<=t) and np.all(t<=U);res=(L>=0)|(U<0);assert np.all((L[res]>=0)==(t[res]>=0))
 assert int(res.sum())==int(r['offset_exact_first']);qa['defined_query_checks']+=len(J);qa['resolved']+=int(res.sum());qa['unresolved']+=int((~res).sum());qa['day_counts']+=1
 for i in np.flatnonzero(~res):
  a=int(J[i]);k=int(K[i]);wk=(*key,a,k);assert wk in wm and wk not in seen;seen.add(wk);v=wm[wk];assert v['status']=='AMBIGUOUS' and int(v['original_contrast'])==int(t[i]) and hashlib.sha256(dat).hexdigest()==v['payload_sha256'];xx=x.copy();dd=json.loads(v['alternate_delta_json']);assert len(dd)==len({j for j,z in dd})
  for j,z in dd:assert 0<=j<N;xx[j]+=z
  alt,mode,yy=enc(xx);assert alt==dat and mode==kind and xx.min()>=0 and xx.sum()>0;tt=N*sum(map(int,xx[a:a+k]))-k*sum(map(int,xx));assert tt==int(v['alternate_contrast']) and (tt>=0)!=(int(t[i])>=0);qa['exact_byte_opposite_witnesses']+=1;by[key[0]]+=1
assert len(seen)==len(wm)==1170 and qa['defined_query_checks']==482562 and qa['resolved']==481392 and qa['unresolved']==1170 and qa['payload_size_and_mode']==930 and qa['exact_roundtrips']==44
result=dict(status='PASS',**qa,by_identifier=dict(sorted(by.items())),scope='Separate source reader, bit packing, decoder, bound evaluation, exact alternate serialization. Computational independence only, same finite source cohort.')
(O/'independent_offset_QA.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
