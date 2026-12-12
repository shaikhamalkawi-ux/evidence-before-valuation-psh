"""Two explicit integer traces indistinguishable to fixed-workload answer vectors.
Not an empirical test; no claim for arbitrary queries or all hybrid payloads."""
import json,struct
from pathlib import Path
from known_query_baseline import direct,decode,N,QUERIES
from independent_codec import enc

def read_two_value_palette(b):
    assert len(b)==189 and b[:2]==b'\x03\x02'
    v=struct.unpack('<QQ',b[2:18]);return [v[(b[18+i//8]>>(i%8))&1] for i in range(N)]
x=[3,1]*144;y=[1,3]*144
p,q=direct(x),direct(y)
assert p==q and len(p)==95 and all(decode(p))
assert (0,3) not in QUERIES
contrast=lambda z: N*sum(z[:3])-3*sum(z)
assert contrast(x)==288 and contrast(y)==-288
hx,m,_=enc(x);hy,n,_=enc(y)
assert m==n=='palette' and hx!=hy
assert read_two_value_palette(hx)==x and read_two_value_palette(hy)==y
r={'scope':'synthetic exact integer witness for an extra proportional-share query of 3 samples; no new archive evaluation', 'known_queries':len(QUERIES),'direct_payloads_identical':True,'all_known_answers_affirmative':True,'direct_bytes_each':len(p),'extra_window_start':0,'extra_window_length':3,'contrast_x':contrast(x),'contrast_y':contrast(y),'hybrid_mode':m,'hybrid_payloads_distinct':True,'hybrid_bytes_each':len(hx),'lossless_decoding_exact':True}
Path('audit').mkdir(exist_ok=True)
Path('audit/fixed_workload_collision.json').write_text(json.dumps(r,indent=2)+'\n');print(r)
