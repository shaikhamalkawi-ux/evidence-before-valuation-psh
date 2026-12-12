"""Independent prior byte implementation and vectorized prefix bounds.
Frozen excerpts from verify_offset.py, without Jan-only top-level runner.
"""
import numpy as np
import struct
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
