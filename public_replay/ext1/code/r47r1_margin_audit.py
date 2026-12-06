"""Post-hoc exact margin diagnostic; frozen engine unchanged. No new data or tuning."""
from pathlib import Path
from collections import defaultdict
import csv, datetime as dt, json, hashlib, zipfile
import numpy as np
import frozen_engine as f
root=Path(__file__).resolve().parents[1]
report=json.loads((root/'source_evidence/FINAL_REPORT.json').read_text())
files={}
for s in report['sources']:
    p=next((root/'inputs').glob('*'+{'SCADA':'DISPATCH_UNIT_SCADA','REGISTRY':'DUDETAILSUMMARY','PRICE':'DISPATCHPRICE'}[s['key']]+'*.zip'))
    assert p.stat().st_size==s['bytes'] and hashlib.sha256(p.read_bytes()).hexdigest()==s['sha256'] and zipfile.ZipFile(p).testzip() is None
    files[s['key']]=p
ids={r['DUID']:r for r in f.registry(files['REGISTRY'])[0]}
d=defaultdict(list)
for r in f.source_rows(files['SCADA'],'UNIT_SCADA',['SETTLEMENTDATE','DUID','SCADAVALUE']):
    if r['DUID'] not in ids:continue
    t=f.parse_time(r['SETTLEMENTDATE'])-dt.timedelta(minutes=5)
    if f.START<=t<f.END:
        assert t.minute%5==0 and t.second==0
        d[(r['DUID'],str(t.date()))].append((t.hour*12+t.minute//5,f.scaled(r['SCADAVALUE'],f.X)))
print('Raw scan done:',len(d),'unit-days',flush=True)
old={(r['DUID'],r['date'],r['contract']):r for r in csv.DictReader((root/'results/days.csv').open())}
assert len(d)==930
rows=[]; witnesses=[]
for (u,date),a in sorted(d.items()):
    a=sorted(a);assert [i for i,v in a]==list(range(f.N))
    x=np.array([max(0,v) for i,v in a],dtype=np.int64);S=int(x.sum())
    if not S:
        assert int(old[u,date,'cum5']['positive'])==0
        continue
    p=np.r_[0,x.cumsum()];truth=f.N*(p[f.J+f.K]-p[f.J])-f.K*S
    rel,L,U,size=f.get_rel(x,'cum5',1,5)
    assert np.all(L<=truth) and np.all(truth<=U)
    unresolved=(L<0)&(U>=0)
    assert int(unresolved.sum())==int(old[u,date,'cum5']['unresolved'])
    delta=np.abs(truth);den=f.N*S
    masks={'exact_tie':delta==0,'within_0_01pp':delta<=den//10000,'within_0_1pp':delta<=den//1000,'within_1pp':delta<=den//100}
    for k in (12,36,72):
        b=f.K==k;z=b&unresolved
        row=dict(DUID=u,date=date,group=ids[u]['group'],region=ids[u]['region'],window_points=k,queries=int(b.sum()),unresolved=int(z.sum()),truth_positive=int((z&(truth>0)).sum()),truth_negative=int((z&(truth<0)).sum()),truth_equal=int((z&(truth==0)).sum()),sum_micro_MW=S,distinct_positive_part_values=len(np.unique(x)),max_micro_MW=int(x.max()),min_micro_MW=int(x.min()),quant_step=int(rel[-1]))
        for name,m in masks.items():row[name+'_all']=int((b&m).sum());row[name+'_unresolved']=int((z&m).sum())
        rows.append(row)
    l,hi,_,h=rel
    q=(2*p+h)//(2*h)
    def witness(a,b,which):
        k=b-a;n=f.N
        if which=='min':
            if b<n: anchors={0:0,a:int(hi[a]),b:int(max(l[b],hi[a])),n:int(hi[n])}
            else:
                t=int(np.clip(hi[a],l[n],hi[n]));anchors={0:0,a:int(min(hi[a],t)),n:t}
        else:
            if b<n: anchors={0:0,a:int(l[a]),b:int(hi[b]),n:int(max(l[n],hi[b]))}
            else:anchors={0:0,a:int(l[a]),n:int(hi[n])}
        # Monotone interpolation of anchors with the original path clipped to each segment.
        y=l.copy()
        for i,v in anchors.items():y[i]=v
        y=np.maximum.accumulate(y)
        assert np.all(y<=hi) and all(y[i]==v for i,v in anchors.items())
        val=n*(int(y[b])-int(y[a]))-k*int(y[-1])
        def same(z):
            xx=np.diff(z);assert np.all(xx>=0) and z[-1]>0 and np.all(z>=l) and np.all(z<=hi)
            step=max(1,(int(xx.max())+30)//31);qq=(2*z+step)//(2*step)
            return bool(step==h and np.array_equal(qq,q))
        if same(y):return val,True
        z=p.copy();aa=sorted(anchors.items())
        for (i,v),(j,w) in zip(aa[:-1],aa[1:]):z[i:j+1]=np.clip(z[i:j+1],v,w)
        for i,v in aa:z[i]=v
        assert all(z[i]==v for i,v in aa)
        assert n*(int(z[b])-int(z[a]))-k*int(z[-1])==val
        return val,same(z)
    for idx in np.flatnonzero(unresolved):
        a=int(f.J[idx]);b=a+int(f.K[idx]);lv,ls=witness(a,b,'min');uv,us=witness(a,b,'max')
        assert lv==int(L[idx]) and uv==int(U[idx]) and lv<0<=uv
        opposite=ls if truth[idx]>=0 else us
        witnesses.append(dict(DUID=u,date=date,window_points=b-a,start=a,truth=int(truth[idx]),lower=lv,upper=uv,lower_same_payload=int(ls),upper_same_payload=int(us),opposite_same_payload=int(opposite)))
print('Computed',len(rows),'day/window groups and',len(witnesses),'unresolved-query witnesses',flush=True)
assert len(rows)==646*3 and len(witnesses)==17922
out=root/'results/r47r1';out.mkdir(exist_ok=True)
f.savecsv(out/'day_window_margin.csv',rows);f.savecsv(out/'unresolved_witness_audit.csv',witnesses)
keys=['queries','unresolved','truth_positive','truth_negative','truth_equal','exact_tie_all','exact_tie_unresolved','within_0_01pp_all','within_0_01pp_unresolved','within_0_1pp_all','within_0_1pp_unresolved','within_1pp_all','within_1pp_unresolved']
summary=[]
for scope,subset in [('all',rows),('BRAEMAR5',[r for r in rows if r['DUID']=='BRAEMAR5']),('others',[r for r in rows if r['DUID']!='BRAEMAR5']),*[(str(k)+' points',[r for r in rows if r['window_points']==k]) for k in (12,36,72)]]:
    v={k:sum(r[k] for r in subset) for k in keys};ww=[r for r in witnesses if (scope=='all' or (scope=='BRAEMAR5' and r['DUID']==scope) or (scope=='others' and r['DUID']!='BRAEMAR5') or (scope.endswith(' points') and r['window_points']==int(scope.split()[0])))]
    summary.append(dict(scope=scope,**v,opposite_same_payload=sum(r['opposite_same_payload'] for r in ww),both_extrema_same_payload=sum(r['lower_same_payload'] and r['upper_same_payload'] for r in ww)))
assert summary[0]['queries']==482562 and summary[0]['unresolved']==17922
f.savecsv(out/'summary.csv',summary)
print(json.dumps(summary,indent=2))
