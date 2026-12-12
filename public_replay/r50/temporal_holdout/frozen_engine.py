import numpy as np, struct, csv, io, zipfile, hashlib, json, datetime as dt
from decimal import Decimal
from pathlib import Path
from collections import defaultdict
X=10**6; P=10**5; N=288
J=np.array([j for k in (12,36,72) for j in range(N-k+1)], dtype=np.int64)
K=np.array([k for k in (12,36,72) for j in range(N-k+1)], dtype=np.int64)
assert len(J)==747

IND_CODE="def packcodes(v,b):\n    n=len(v);assert all(0<=int(i)<2**b for i in v)\n    accum=sum(int(x)<<(b*j) for j,x in enumerate(v));return accum.to_bytes((n*b+7)//8,'little')\ndef unpackcodes(w,n,b):\n    a=int.from_bytes(w,'little');return np.array([(a>>(b*j))&((1<<b)-1) for j in range(n)],dtype=np.int64)\n\ndef release(x,w,kind,b):\n    cell=x.reshape(-1,w);s=cell.sum(axis=1);n=len(s);S=int(s.sum())\n    if kind=='exact':\n        payload=b'\\1'+struct.pack('<'+str(n)+'Q',*s);lo=hi=np.array(struct.unpack('<'+str(n)+'Q',payload[1:]),dtype=np.int64);pmin=np.zeros(n,dtype=np.int64);pmax=hi.copy();fixed=S\n    elif kind=='range':\n        # 2 MW grid code, +/-1 MW, identical to R42.\n        minc=(cell.min(axis=1)+X)//(2*X);maxc=(cell.max(axis=1)+X)//(2*X)\n        payload=b'\\1'+b''.join(struct.pack('<Qii',int(t),int(l),int(u)) for t,l,u in zip(s,minc,maxc));v=list(struct.iter_unpack('<Qii',payload[1:]));v=np.array(v,dtype=np.int64);lo=hi=v[:,0];pmin=np.maximum(0,2*X*v[:,1]-X);pmax=2*X*v[:,2]+X;fixed=S\n    elif kind=='fixed':\n        step=X;q=(2*s+step)//(2*step);assert q.max()<=65535;payload=b'\\1'+struct.pack('<'+str(n)+'H',*q);q=np.array(struct.unpack('<'+str(n)+'H',payload[1:]),dtype=np.int64);lo=np.maximum(0,q*step-step//2);hi=q*step+step//2;pmin=np.zeros(n,dtype=np.int64);pmax=hi.copy();fixed=None\n    else:\n        step=max(1,(int(s.max())+(2**b-2))//(2**b-1));q=(2*s+step)//(2*step);assert q.max()<2**b\n        payload=b'\\1'+struct.pack('<Q',step)+packcodes(q,b);assert len(payload)==189\n        h=struct.unpack('<Q',payload[1:9])[0];q=unpackcodes(payload[9:],n,b);assert h==step\n        lo=np.maximum(0,((2*q-1)*h+1)//2);hi=((2*q+1)*h)//2;pmin=np.zeros(n,dtype=np.int64);pmax=hi.copy();fixed=None\n    assert np.all(lo<=s) and np.all(s<=hi) and np.all(cell>=pmin[:,None]) and np.all(cell<=pmax[:,None]);assert len(payload)>1\n    return lo,hi,pmin,pmax,fixed,len(payload)\n\ndef bounds(w,lo,hi,pmin,pmax,fixed,k=K,j=J,N=N):\n    a0=np.arange(len(lo))*w;a1=a0+w\n    v=np.maximum(0,np.minimum(j[:,None]+k[:,None],a1)-np.maximum(j[:,None],a0));a=v*pmin;b=v*pmax;c=(w-v)*pmin;d=(w-v)*pmax\n    # local convex polygon of (inside,outside) in [a,b]x[c,d], sum in [lo,hi].\n    xmin=np.maximum(a,lo-d);xmax=np.minimum(b,hi-c);ymin=np.maximum(c,lo-b);ymax=np.minimum(d,hi-a)\n    assert np.all(xmin<=xmax) and np.all(ymin<=ymax)\n    if fixed is not None:\n        L=N*np.maximum(xmin.sum(axis=1),fixed-ymax.sum(axis=1))-k*fixed;U=N*np.minimum(xmax.sum(axis=1),fixed-ymin.sum(axis=1))-k*fixed\n    else:\n        # weights have opposite signs. Choose xmin and largest feasible y; similarly xmax and smallest y. They are jointly attainable by sum strip.\n        yl=np.minimum(d,hi-xmin);yu=np.maximum(c,lo-xmax)\n        assert np.all(yl>=c) and np.all(xmin+yl>=lo) and np.all(yu<=d) and np.all(xmax+yu<=hi)\n        L=((N-k[:,None])*xmin-k[:,None]*yl).sum(axis=1);U=((N-k[:,None])*xmax-k[:,None]*yu).sum(axis=1)\n    assert np.all(L<=U)\n    return L,U,v\n\n"
CUM_CODE="def packcodes(v,b):\n    n=len(v);assert all(0<=int(i)<2**b for i in v)\n    accum=sum(int(x)<<(b*j) for j,x in enumerate(v));return accum.to_bytes((n*b+7)//8,'little')\ndef unpackcodes(w,n,b):\n    a=int.from_bytes(w,'little');return np.array([(a>>(b*j))&((1<<b)-1) for j in range(n)],dtype=np.int64)\ndef release(x,w,b):\n    n=len(x)//w;s=x.reshape(n,w).sum(axis=1);h=max(1,(int(s.max())+(2**b-2))//(2**b-1));P=np.r_[0,np.cumsum(s)];q=(2*P+h)//(2*h);d=np.diff(q);assert min(d)>=0 and max(d)<2**b\n    payload=b'\\1'+struct.pack('<Q',h)+packcodes(d,b);assert len(payload)==189\n    step=struct.unpack('<Q',payload[1:9])[0];decoded=np.r_[0,np.cumsum(unpackcodes(payload[9:],n,b))];assert step==h and np.array_equal(q,decoded)\n    L=np.maximum(0,((2*decoded-1)*step+1)//2);U=((2*decoded+1)*step)//2;L[0]=U[0]=0;L[-1]=max(1,L[-1]);assert np.all(L<=P) and np.all(P<=U)\n    # full native-grid envelopes; an internal prefix may lie anywhere between neighbouring grid prefixes.\n    I=np.arange(len(x)+1);lo=L[I//w];hi=U[(I+w-1)//w];assert np.all(lo<=np.r_[0,np.cumsum(x)]) and np.all(np.r_[0,np.cumsum(x)]<=hi)\n    return lo,hi,len(payload),h\n\ndef bounds(lo,hi,k=K,j=J,N=N):\n    a=j;b=j+k;la,ua=lo[a],hi[a];lb,ub=lo[b],hi[b];ls,us=lo[-1],hi[-1]\n    L=N*np.maximum(0,lb-ua)-k*us;U=N*(ub-la)-k*np.maximum(ls,ub)\n    end=(b==N);s=np.clip(ua[end],ls,us);L[end]=(N-k[end])*s-N*np.minimum(ua[end],s);U[end]=(N-k[end])*us-N*la[end]\n    assert np.all(L<=U)\n    return L,U\n\n"
ind=dict(np=np,struct=struct,X=X,N=N,J=J,K=K);exec(IND_CODE,ind)
cum=dict(np=np,struct=struct,X=X,N=N,J=J,K=K);exec(CUM_CODE,cum)
def prefix_extrema(l,u,w):
 assert np.all(l[1:]>=l[:-1]) and np.all(u[1:]>=u[:-1]) and np.all(l<=u) and l[0]==u[0]==0
 scores=np.r_[0,w,0];cuts=np.unique(np.r_[0,l,u]);lo=hi=0;pa=pb=0
 il=np.searchsorted(u,cuts[1:],'left');iu=np.searchsorted(l,cuts[1:],'left')
 for a,h,i,j in zip(cuts[:-1],cuts[1:],il,iu):
  if h<=0:continue
  i=int(i);j=int(j);assert 1<=i<=j<=len(l)
  v=scores[i:j+1];ia=i+int(v.argmin());ib=i+int(v.argmax());assert ia>=pa and ib>=pb;pa,pb=ia,ib
  width=int(h-a);lo+=width*int(scores[ia]);hi+=width*int(scores[ib])
 return lo,hi

def independent_extrema(l,u,w,block):
 v=w.reshape(-1,block);a=v.min(axis=1);b=v.max(axis=1);ml=np.where(a<0,u,l);mu=np.where(b>0,u,l)
 L=sum(int(p)*int(q) for p,q in zip(a,ml));U=sum(int(p)*int(q) for p,q in zip(b,mu))
 if int(ml.sum())==0:L=int(a[u>0].min())
 if int(mu.sum())==0:U=int(b[u>0].max())
 return L,U

FIXED=['BANGOWF1', 'BANGOWF2', 'BARCALDN', 'BARRON-1', 'BERYLSF1', 'BLUEGSF1', 'BOCORWF1', 'BRAEMAR1', 'BRAEMAR5', 'BW01', 'CG1', 'CHILDSF1', 'CLARESF1', 'CLERMSF1', 'DG_NSW1', 'ER01', 'SNOWYP', 'TUMUT3']
OLD_STATIONS=['B2PS', 'BANGOWF', 'BANGOWF2', 'BARCALDN', 'BARRON', 'BAYSW', 'BERYLSF', 'BLUEGSF', 'BOCOROCK', 'BRAEMARA', 'CHILDSF', 'CLARESF', 'CLERMSF', 'COLONGRA', 'DG_NSW1', 'ERARING']
SPECS=[("ind5",1,5),("ind10",2,10),("ind15",3,15),("cum5",1,5)]
START=dt.datetime(2026,1,1); END=dt.datetime(2026,2,1)
def parse_time(s):return dt.datetime.strptime(s,"%Y/%m/%d %H:%M:%S")
def scaled(s,k):
    v=Decimal(s)*k
    if not v.is_finite() or v!=v.to_integral_value(): raise ValueError("nonfinite or incompatible precision")
    return int(v)
def source_rows(path,table,required):
    with zipfile.ZipFile(path) as z:
        files=[f for f in z.namelist() if f.lower().endswith(".csv")]
        if len(files)!=1:raise ValueError(("unexpected CSV member count",files))
        with z.open(files[0]) as f:
            h=None
            for r in csv.reader(io.TextIOWrapper(f,encoding="utf-8-sig",newline="")):
                if len(r)<4:continue
                if r[0]=="I" and r[2]==table:
                    h=r[4:]
                    if not set(required)<=set(h):raise ValueError(("missing columns",required,h))
                elif r[0]=="D" and r[2]==table:
                    if h is None or len(r[4:])!=len(h):raise ValueError(("data/header mismatch",r[:4]))
                    yield dict(zip(h,r[4:]))
            if h is None:raise ValueError(("missing table",table))
def registry(path):
    groups=defaultdict(list)
    for r in source_rows(path,"DUDETAILSUMMARY",["DUID","START_DATE","END_DATE","REGIONID","STATIONID","DISPATCHTYPE","SCHEDULE_TYPE"]):
        a=parse_time(r["START_DATE"]);b=parse_time(r["END_DATE"]) if r["END_DATE"] else dt.datetime.max
        if a<END and b>START:groups[r["DUID"]].append((a,b,r))
    valid={u:rs[0][2] for u,rs in groups.items() if len(rs)==1 and rs[0][0]<=START and rs[0][1]>=END}
    selected=[];coverage=[]
    def add(u,group):
        r=valid.get(u)
        coverage.append(dict(DUID=u,group=group,status="ADMIT" if r else "HOLD_IDENTITY",overlap_rows=len(groups.get(u,[]))))
        if r:
            selected.append(dict(DUID=u,group=group,region=r["REGIONID"],station=r["STATIONID"],role=r["DISPATCHTYPE"],schedule=r["SCHEDULE_TYPE"],start=r["START_DATE"],end=r["END_DATE"]))
    for u in FIXED:add(u,"fixed")
    for region in ("VIC1","SA1","TAS1"):
        for kind in ("SCHEDULED","SEMI-SCHEDULED"):
            rows=sorted((r["STATIONID"],u) for u,r in valid.items() if u not in FIXED and r["STATIONID"] and r["STATIONID"] not in OLD_STATIONS and r["REGIONID"]==region and r["SCHEDULE_TYPE"]==kind and r["DISPATCHTYPE"]=="GENERATOR")
            used=set()
            for station,u in rows:
                if station in used:continue
                add(u,"new_cohort");used.add(station)
                if len(used)==2:break
            if len(used)<2:coverage.append(dict(DUID="",group=f"{region}/{kind}",status=f"SHORTFALL_{2-len(used)}",overlap_rows=0))
    assert len({r["DUID"] for r in selected})==len(selected)
    return selected,coverage
def savecsv(p,rows):
    if not rows: p.write_text("");return
    with p.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def get_rel(x,name,w,b):
    if name=="cum5":
        rel=cum["release"](x,w,b);L,U=cum["bounds"](rel[0],rel[1]);size=rel[2]
    else:
        rel=ind["release"](x,w,"adapt",b);L,U,_=ind["bounds"](w,*rel[:5]);size=rel[-1]
    assert size==189
    return rel,L,U,size
def evaluate_day(x,prices=None):
    x=np.asarray(x,dtype=np.int64);assert x.shape==(288,) and np.all(x>=0)
    assert int(x.max())<=10**12,"overflow guard (1e6 MW)"
    S=int(x.sum());p=np.r_[0,x.cumsum()];truth=N*(p[J+K]-p[J])-K*S
    rows=[]
    for name,w,b in SPECS:
        resolved=0;undef=747;size=1;checks=0;pr_res=pr_undef=pr_checks=0
        if S>0:
            rel,L,U,size=get_rel(x,name,w,b)
            assert np.all((L<=truth)&(truth<=U))
            assert np.all((L<0)|(truth>=0)) and np.all((U>=0)|(truth<0))
            resolved=int(((L>=0)|(U<0)).sum());undef=0;checks=747
        if prices is not None:
            if S==0:pr_res=3;pr_undef=4
            else:
                weights=[prices]+[prices-t*P for t in (0,100,200,500)]
                ths=[(0,12*X*P*t) for t in (10000,100000,1000000)]+[(i,0) for i in range(1,5)]
                endpoints=[]
                truths=[]
                for a in weights:
                    v=sum(int(t)*int(y) for t,y in zip(a,x))
                    l,u=prefix_extrema(rel[0],rel[1],a) if name=="cum5" else independent_extrema(rel[0],rel[1],a,w)
                    assert l<=v<=u
                    endpoints.append((l,u));truths.append(v)
                for i,t in ths:
                    l,u=endpoints[i];v=truths[i];cert=1 if l>=t else (0 if u<t else -1)
                    assert cert<0 or cert==int(v>=t)
                    pr_res+=cert>=0;pr_checks+=1
        rows.append(dict(contract=name,positive=int(S>0),resolved=resolved,undefined=undef,unresolved=747-resolved-undef,payload_bytes=size,containment_checks=checks,price_matched=int(prices is not None),price_resolved=pr_res,price_undefined=pr_undef,price_unresolved=7*int(prices is not None)-pr_res-pr_undef,price_checks=pr_checks))
    return rows
def run(scada,reg,price,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    selected,idstatus=registry(reg);savecsv(out/"cohort.csv",selected);savecsv(out/"identity_coverage.csv",idstatus)
    ids={r["DUID"]:r for r in selected};groups=defaultdict(list)
    print("Frozen selection:",len(ids),"DUIDs",flush=True)
    for r in source_rows(scada,"UNIT_SCADA",["SETTLEMENTDATE","DUID","SCADAVALUE"]):
        if r["DUID"] not in ids:continue
        d=parse_time(r["SETTLEMENTDATE"])-dt.timedelta(minutes=5)
        if not START<=d<END:continue
        if d.minute%5 or d.second:raise ValueError("off-grid timestamp")
        try:v=scaled(r["SCADAVALUE"],X)
        except (ValueError,ArithmeticError):v=None
        groups[r["DUID"],d.date()].append((d.hour*12+d.minute//5,v))
    pg=defaultdict(list);price_issue=None
    if price:
        try:
            for r in source_rows(price,"PRICE",["SETTLEMENTDATE","REGIONID","RRP","RUNNO","INTERVENTION"]):
                if r["RUNNO"]!="1" or r["INTERVENTION"]!="0":continue
                d=parse_time(r["SETTLEMENTDATE"])-dt.timedelta(minutes=5)
                if not START<=d<END:continue
                if d.minute%5 or d.second:raise ValueError("off-grid price")
                pg[r["REGIONID"],d.date()].append((d.hour*12+d.minute//5,scaled(r["RRP"],P)))
        except Exception as e:pg.clear();price_issue=repr(e)
    coverage=[];results=[]
    for u,r in sorted(ids.items()):
        for n in range(31):
            day=(START+dt.timedelta(days=n)).date();g=sorted(groups.get((u,day),[]),key=lambda x:x[0])
            labels=[i for i,v in g]
            ok=labels==list(range(N)) and all(v is not None for i,v in g)
            neg=sum(v is not None and v<0 for i,v in g)
            p=sorted(pg.get((r["region"],day),[]))
            pm=[i for i,v in p]==list(range(N))
            coverage.append(dict(DUID=u,date=str(day),group=r["group"],rows=len(g),unique_labels=len(set(labels)),invalid=sum(v is None for i,v in g),negative=neg,admit=int(ok),price_matched=int(ok and pm)))
            if not ok:continue
            for result in evaluate_day([max(0,v) for i,v in g],np.array([v for i,v in p],dtype=np.int64) if pm else None):
                results.append(dict(DUID=u,date=str(day),group=r["group"],region=r["region"],schedule=r["schedule"],**result))
        print("Evaluated",u,flush=True)
    savecsv(out/"coverage.csv",coverage);savecsv(out/"days.csv",results)
    def summarize(rows):
        by={}
        for name,_,_ in SPECS:
            a=[r for r in rows if r["contract"]==name]
            by[name]={k:sum(r[k] for r in a) for k in ("positive","resolved","undefined","unresolved","payload_bytes","containment_checks","price_matched","price_resolved","price_undefined","price_unresolved","price_checks")}
            by[name]["days"]=len(a)
        d=defaultdict(dict)
        for r in rows:d[r["DUID"],r["date"]][r["contract"]]=r
        for field in ("resolved","price_resolved"):
            eligible=[v for v in d.values() if v["cum5"]["positive"] and (field=="resolved" or v["cum5"]["price_matched"])]
            deltas=[v["cum5"][field]-max(v[k][field] for k in ("ind5","ind10","ind15")) for v in eligible]
            by["hindsight_"+field]={"days":len(deltas),"gain":sum(deltas),"wins":sum(x>0 for x in deltas),"ties":sum(x==0 for x in deltas),"losses":sum(x<0 for x in deltas)}
        return by
    summary={"cohort_size":len(ids),"coverage_rows":len(coverage),"admitted_days":sum(r["admit"] for r in coverage),"price_issue":price_issue,"all":summarize(results),"by_group":{g:summarize([r for r in results if r["group"]==g]) for g in ("fixed","new_cohort")},"by_DUID":{u:summarize([r for r in results if r["DUID"]==u]) for u in ids},"boundary":"Frozen same-market transfer, positive-part SCADA point diagnostics only; not metered energy, settlement, or avoided cost."}
    (out/"summary.json").write_text(json.dumps(summary,indent=2))
    return summary
