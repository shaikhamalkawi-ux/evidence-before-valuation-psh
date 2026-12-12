"""Post-hoc fixed-workload direct-answer baseline, not a numerical data release.
Uses unchanged source reader/identity contract and two integer truth calculations.
Raw archives and private day ledgers are not redistributed.
Usage: python known_query_baseline.py RAW_DIRECTORY HOLDOUT_RETURN_ZIP OUT_JSON
"""
import csv,io,hashlib,json,struct,sys,zipfile
from pathlib import Path
from itertools import accumulate
from collections import Counter
from independent import get_data
N=288
QUERIES=tuple((a,k) for k in (12,36,72) for a in range(N-k+1))
assert len(QUERIES)==747
sha=lambda b:hashlib.sha256(b).hexdigest()
def direct(x):
    if not sum(x):return b'\0'
    total=sum(x)
    bits=[N*sum(x[a:a+k])>=k*total for a,k in QUERIES]
    return b'\x01'+sum(int(v)<<i for i,v in enumerate(bits)).to_bytes(94,'little')
def decode(payload):
    if payload==b'\0':return None
    assert len(payload)==95 and payload[0]==1 and payload[-1]<8
    return tuple(bool(payload[1+i//8]&(1<<(i%8))) for i in range(747))
def run(raw,holdout,out):
    lock=json.loads(Path(__file__).with_name('SOURCE_LOCK.json').read_text()); result={}
    with zipfile.ZipFile(holdout) as z:
        assert z.testzip() is None
        for month in ('2026-02','2026-08'):
            paths={}
            for role,items in lock[month]['sources'].items():
                paths[role]=[]
                for item in items:
                    p=raw/item['name'];p=p if p.exists() else raw/item['local_name']
                    assert p.stat().st_size==item['bytes'] and sha(p.read_bytes())==item['sha256']
                    with zipfile.ZipFile(p) as rz:assert rz.testzip() is None
                    paths[role].append(p)
            data,cov,ids=get_data(month,paths)
            rows=list(csv.DictReader(io.TextIOWrapper(z.open(month+'/days_PRIVATE.csv'),encoding='utf-8')))
            old={(r['DUID'],r['date']):r for r in rows};assert len(old)==len(rows) and set(data)==set(old)
            assert all(s=='ADMIT' for s in ids.values())
            old_cov={(r['DUID'],r['date']):r for r in csv.DictReader(io.TextIOWrapper(z.open(month+'/coverage.csv'),encoding='utf-8'))};assert set(cov)==set(old_cov)
            for key,record in cov.items():
                r=old_cov[key];assert record==(r['status'],*[int(r[k]) for k in ('rows','unique_labels','invalid','offgrid','negative')])
            c=Counter();digest=hashlib.sha256()
            for key,x in sorted(data.items()):
                r=old[key];assert len(x)==N and min(x)>=0
                assert sha(struct.pack('<288q',*x))==r['source_vector_sha256']
                p=direct(x);d=decode(p);digest.update(p);c['days']+=1;c['direct_bytes']+=len(p);c['old_bytes']+=int(r['bytes']);c['old_resolved']+=int(r['offset_exact_first_resolved'])
                s=sum(x);assert (s>0)==bool(int(r['positive']))
                if s:
                    P=(0,*accumulate(x));truth=tuple(N*(P[a+k]-P[a])>=k*P[-1] for a,k in QUERIES)
                    assert d==truth and len(p)==95
                    c['positive_days']+=1;c['defined']+=len(d);c['affirmative']+=sum(d)
                else:
                    assert d is None and len(p)==1
                    c['zero_days']+=1;c['undefined']+=len(QUERIES)
            assert c['defined']==747*c['positive_days'] and c['undefined']==747*c['zero_days']
            assert c['direct_bytes']==95*c['positive_days']+c['zero_days'] and c['old_bytes']==189*c['positive_days']+c['zero_days']
            result[month]={**dict(c),'ordered_payload_sha256':digest.hexdigest()};print(month,result[month],flush=True)
    result['pooled']={k:result['2026-02'][k]+result['2026-08'][k] for k in result['2026-02'] if k!='ordered_payload_sha256'}
    assert result['pooled']['defined']==917316 and result['pooled']['old_resolved']==914878 and result['pooled']['old_bytes']==232634
    assert direct([1]*N)==direct([2]*N) and sum([1]*N)<N+1<=sum([2]*N)
    result['scope']='Trusted source computes all 747 known predicates; one tag plus 94 bytes on a positive day. No independent verification from returned bits alone, no guarantee for other queries, no proof of minimum bit length or measured cost. Post-hoc comparator, not a modification of frozen tests.'
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(result,indent=2)+'\n');print('PASS',result['pooled'],flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),Path(sys.argv[3]))
