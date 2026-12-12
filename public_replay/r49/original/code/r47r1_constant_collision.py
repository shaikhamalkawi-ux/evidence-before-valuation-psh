"""Verify actual same-payload opposite-decision witnesses on the observed constant days.
A one-micro-MW decrement is a synthetic witness, not an alternate measured value.
Uses the raw-backed day/window audit; that audit must run first.
"""
import csv, json, struct, hashlib
from pathlib import Path
import numpy as np
import frozen_engine as f
root=Path(__file__).resolve().parents[1]
out=root/'results/r47r1'
rows=list(csv.DictReader((out/'day_window_margin.csv').open()))
const=[r for r in rows if r['window_points']=='12' and r['distinct_positive_part_values']=='1']
assert len(const)==20 and all(r['DUID']=='BRAEMAR5' for r in const)
assert len({r['date'] for r in const})==20
# Exact reproduction of the unchanged frozen cumulative encoder's serialization.
def encode(x):
    h=max(1,(int(x.max())+30)//31)
    p=np.r_[0,np.cumsum(x)]
    q=(2*p+h)//(2*h)
    d=np.diff(q)
    assert np.all(d>=0) and np.all(d<32)
    payload=b'\1'+struct.pack('<Q',h)+f.cum['packcodes'](d,5)
    assert len(payload)==189
    return h,payload,q,p
result=[];patterns={}
for r in const:
    c=int(r['min_micro_MW']);assert c==int(r['max_micro_MW']) and c>1 and int(r['sum_micro_MW'])==288*c
    if c not in patterns:
        x=np.full(288,c,dtype=np.int64)
        h,raw,q,p=encode(x)
        assert h==int(r['quant_step'])
        lo,hi,size,_=f.cum['release'](x,1,5)
        assert size==len(raw)
        slack=int(np.min(p[1:]-lo[1:]))
        assert slack>=1
        checked=0
        for j,k in zip(f.J,f.K):
            j,k=int(j),int(k);xx=x.copy();xx[j]-=1
            hh,alt,_,pp=encode(xx)
            assert hh==h and alt==raw
            assert 288*(int(p[j+k])-int(p[j]))-k*int(p[-1])==0
            assert 288*(int(pp[j+k])-int(pp[j]))-k*int(pp[-1])==-(288-k)<0
            checked+=1
        assert checked==747
        patterns[c]=dict(value_micro_MW=c,step=h,min_lower_prefix_slack_micro_MW=slack,payload_sha256=hashlib.sha256(raw).hexdigest(),queries=checked)
    result.append(dict(DUID=r['DUID'],date=r['date'],**patterns[c]))
f.savecsv(out/'constant_day_collision.csv',result);f.savecsv(out/'constant_pattern_collision.csv',list(patterns.values()))
w=list(csv.DictReader((out/'unresolved_witness_audit.csv').open()))
const_keys={(r['DUID'],r['date']) for r in result}
base={(r['DUID'],r['date'],r['start'],r['window_points']) for r in w if int(r['opposite_same_payload'])}
additional={(r['DUID'],r['date'],r['start'],r['window_points']) for r in w if (r['DUID'],r['date']) in const_keys}
assert len(additional)==20*747 and len(base)==848 and not base&additional
s=dict(status='PASS',constant_days=len(result),distinct_constant_patterns=len(patterns),queries_verified_per_pattern=747,distinct_pattern_query_checks=len(patterns)*747,constant_day_queries_proven_ambiguous=len(additional),additional_nonconstant_queries_with_same_payload_opposite_truth=len(base),total_proven_ambiguous=len(base|additional),unresolved_total=len(w),remaining_not_proven_ambiguous=len(w)-len(base|additional),scope='Finite integer-micro-MW positive-part traces, frozen cumulative codec, fixed query set. Synthetic witness traces are not measurements. No conclusion for unproven cases.')
(out/'collision_summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s,indent=2))
