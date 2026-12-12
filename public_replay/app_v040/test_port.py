"""Synthetic conformance test against the retained Python codec, not a new empirical replay."""
import json,random,subprocess,sys,hashlib,re,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[2]
base=root/'public_replay/r50'
sys.path.insert(0,str(base/'temporal_holdout'))
import codec as c
sys.path.insert(0,str(base/'fixed_workload'))
from known_query_baseline import direct
N=288
rng=random.Random(20261212)
patterns=[[0]*N,[1]*N,[3,1]*144,[1,3]*144,[55_000_000]*N,[1]*144+[3]*144,[i%3*1000000 for i in range(N)],[50_000_000+i%19*137 for i in range(N)],[i%41*1000000 for i in range(N)],[999999999999]*N]
for j in range(40):
 m=0 if j%3==0 else rng.randrange(1,1000000000)
 patterns.append([m+rng.randrange(0,10000000 if j%2 else 50) for _ in range(N)])
 if j%3==0:patterns[-1][0]=0
Q=[(a,k) for k in (12,36,72) for a in range(N-k+1)]
expected=[]
for x in patterns:
 hy=c.offset_encode(x);mode,b=c.decode_offset(hy)
 orig=c.cumulative(x) if any(x) else bytes([0]);mode2,b2=c.decode(orig)
 def qs(mode,b,a,k):
  if mode=='zero':return ['UNDEFINED',None,None]
  if mode in ('cum','offset'):L,U=c.bounds(*b,a,k)
  else:L=U=N*sum(b[a:a+k])-k*sum(b)
  return ['YES' if L>=0 else 'NO' if U<0 else 'UNRESOLVED',str(L),str(U)]
 expected.append(dict(hybrid=hy.hex(),direct=direct(x).hex(),base=orig.hex(),queries=[qs(mode,b,a,k) for a,k in Q],baseQueries=[qs(mode2,b2,a,k) for a,k in Q]))
js=r'''const fs=require('fs'),t=require('./temporal.js');let input=JSON.parse(fs.readFileSync(0,'utf8'));let queries=[];for(let k of t.LEN)for(let a=0;a<=288-k;a++)queries.push([a,k]);let out=input.map(xs=>{let x=xs.map(BigInt),r=t.evaluate(x);let q=d=>queries.map(([a,k])=>{let z=t.query(d,a,k);return [z.status,z.L===null?null:String(z.L),z.U===null?null:String(z.U)]});return {hybrid:Buffer.from(r.hybrid).toString('hex'),direct:Buffer.from(r.direct).toString('hex'),base:Buffer.from(r.base).toString('hex'),queries:q(r.dec),baseQueries:q(r.baseDec)}});process.stdout.write(JSON.stringify(out));'''
with tempfile.TemporaryDirectory() as tmp:
    html=(root/'docs/index.html').read_text(encoding='utf-8')
    js_source=re.search(r'<script id="temporal-core">([\s\S]*?)</script>',html).group(1)
    (Path(tmp)/'temporal.js').write_text(js_source,encoding='utf-8')
    r=subprocess.run(['node','-e',js],cwd=tmp,input=json.dumps(patterns),text=True,capture_output=True,check=True)
actual=json.loads(r.stdout)
assert len(actual)==len(expected)
for i,(a,b) in enumerate(zip(actual,expected)):
 for k in b:
  assert a[k]==b[k],(i,k)
result={'status':'PASS_SYNTHETIC_PORT_PARITY','traces':len(patterns),'serialized_payloads_compared':3*len(patterns),'window_bound_and_decision_comparisons':2*len(patterns)*len(Q),'query_count_per_trace':len(Q),'scope':'50 synthetic integer traces, including zero-domain, exact palette/RLE, cumulative and offset cases; no raw-source or witness-search replay. Each payload is byte-identical; each registered-query bound/status matches the retained Python scalar decoder.','python_codec_sha256':hashlib.sha256((base/'temporal_holdout/codec.py').read_bytes()).hexdigest(),'direct_baseline_sha256':hashlib.sha256((base/'fixed_workload/known_query_baseline.py').read_bytes()).hexdigest()}
print(json.dumps(result,indent=2))
