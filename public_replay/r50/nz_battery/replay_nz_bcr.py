#!/usr/bin/env python3
"""Replay the disclosed five-scenario BCR comparison. Requires the exact public-release copy, PyMuPDF and Poppler. No redacted monetary values are recovered."""
import argparse,csv,hashlib,itertools,json,re,subprocess
from decimal import Decimal as D
from pathlib import Path
import fitz
SHA='db9e7e997ea888cf54183a7029245bcaf78fc7b6623266d6695efe60894c40d0'
# Transcribed from printed p8 and pp108–109, inspected as rendered PDF pages 13,113,114.
CASES=[('base_5',5,'base_exit','0.42','0.40',113),('rate_2',2,'base_exit','0.75','0.54',114),('rate_8',8,'base_exit','0.25','0.30',114),('nzas_stays_5',5,'stays','0.66','0.54',13),('nzas_stays_2',2,'stays','1.12','0.73',13)]
def numbers(t):return re.findall(r'(?<![\d.])\d+\.\d{2}(?![\d.])',t)
def extract_pairs(read):
    t=' '.join(read(13).split())
    a=re.search(r'NZAS stays:.*?move from (\d+\.\d{2}) to (\d+\.\d{2}) and (\d+\.\d{2}) to (\d+\.\d{2})',t)
    b=re.search(r'NZAS stays and discount rate sensitivities:.*?move from (\d+\.\d{2}) to (\d+\.\d{2}) and (\d+\.\d{2}) to (\d+\.\d{2})',t)
    assert a and b,(a,b)
    rows=[]
    for line in read(114).splitlines():
        if line.strip().startswith('BCR'):
            vals=numbers(line)
            if len(vals)==3:rows.append(vals)
    # In PyMuPDF's reading order the BCR table values occupy individual lines.
    if not rows:
        for m in re.finditer(r'\bBCR\s+(\d+\.\d{2})\s+(\d+\.\d{2})\s+(\d+\.\d{2})',read(114)):
            rows.append(list(m.groups()))
    assert len(rows)==2,rows
    assert (a.group(1),a.group(3))==tuple(r[1] for r in rows)==(b.group(1),b.group(3))
    return [tuple(r[1] for r in rows),tuple(r[0] for r in rows),tuple(r[2] for r in rows),(a.group(2),a.group(4)),(b.group(2),b.group(4))]
def main():
    p=argparse.ArgumentParser();p.add_argument('pdf',type=Path);p.add_argument('out',type=Path);args=p.parse_args();assert hashlib.sha256(args.pdf.read_bytes()).hexdigest()==SHA,'unadmitted source hash';d=fitz.open(args.pdf);assert len(d)==429
    def pop(n):return subprocess.check_output(['pdftotext','-f',str(n),'-l',str(n),'-layout',str(args.pdf),'-'],text=True)
    def fit(n):return d[n-1].get_text()
    pairs=extract_pairs(fit); assert pairs==extract_pairs(pop)==[(r[3],r[4]) for r in CASES]
    eps=D('.005');one=D(1);rows=[];num=0
    def state(l,u,t):return 'YES' if l>t else 'NO' if u<=t else 'HOLD'
    for case,rate,load,a,b,page in CASES:
        a,b=D(a),D(b);g=a-b;L,U=g-2*eps,g+2*eps
        corners=[(a+sa*eps,b+sb*eps) for sa,sb in itertools.product([-1,1],repeat=2)];assert min(x-y for x,y in corners)==L and max(x-y for x,y in corners)==U
        for x,y in corners:
            assert (x>1)==(a>1) and (y>1)==(b>1) and (x>y)==(a>b);num+=1
        rows.append(dict(case=case,discount_pct=rate,load=load,onslow=str(a),portfolio=str(b),pdf_page=page,printed_page=page-5,onslow_lo=str(a-eps),onslow_hi=str(a+eps),portfolio_lo=str(b-eps),portfolio_hi=str(b+eps),gap=str(g),gap_lo=str(L),gap_hi=str(U),onslow_positive=state(a-eps,a+eps,one),portfolio_positive=state(b-eps,b+eps,one),onslow_higher=state(L,U,D(0))))
    assert sum(r['onslow_positive']=='YES' for r in rows)==1 and all(r['portfolio_positive']=='NO' for r in rows)
    assert sum(r['onslow_higher']=='YES' for r in rows)==4
    # Four paired scenarios form a 2x2. Do not extrapolate a full 3x2 grid.
    idx={r['case']:r for r in rows};fac=[idx[k] for k in ['base_5','rate_2','nzas_stays_5','nzas_stays_2']]
    interaction={}
    for field in ['onslow','portfolio']:
        a,b,c,d0=[D(r[field]) for r in fac];v=d0-b-c+a
        vals=[(d0+sd*eps)-(b+sb*eps)-(c+sc*eps)+(a+sa*eps) for sa,sb,sc,sd in itertools.product([-1,1],repeat=4)]
        assert min(vals)==v-4*eps and max(vals)==v+4*eps
        interaction[field]={'displayed':str(v),'lo':str(min(vals)),'hi':str(max(vals))}
    assert interaction['onslow']['displayed']=='0.13' and interaction['portfolio']['displayed']=='0.05'
    # Decision partitions for Onslow >1: a known 5% rate or known exit resolves NO;
    # a known 2% rate or known continued load alone leaves opposite answers possible.
    slices={}
    for field in ['discount_pct','load']:
        for v in sorted({str(r[field]) for r in fac}):
            answers={r['onslow_positive'] for r in fac if str(r[field])==v};slices[field+'='+v]=next(iter(answers)) if len(answers)==1 else 'HOLD'
    assert slices=={'discount_pct=2':'HOLD','discount_pct=5':'NO','load=base_exit':'NO','load=stays':'HOLD'}
    summary={'source_sha256':SHA,'source_pages':429,'extraction_paths':'PyMuPDF and Poppler; compared with visual transcription','ratio_values_agree':10,'paired_corner_checks':num,'scenarios':5,'below_one':9,'above_one':1,'onslow_higher':4,'portfolio_higher':1,'all_five_scenarios':{'onslow_BCR_envelope':[str(min(D(r['onslow_lo']) for r in rows)),str(max(D(r['onslow_hi']) for r in rows))],'portfolio_BCR_envelope':[str(min(D(r['portfolio_lo']) for r in rows)),str(max(D(r['portfolio_hi']) for r in rows))],'gap_envelope':[str(min(D(r['gap_lo']) for r in rows)),str(max(D(r['gap_hi']) for r in rows))]},'factorial_interaction_ratio_scale':interaction,'known_factor_decisions_on_four_rows':slices,'scope':'Finite source scenarios; hypothetical display stress, not error estimates or forecast. No NPV ranking, unpublished data or realized value inferred.'}
    args.out.mkdir(parents=True,exist_ok=True)
    with (args.out/'NZ_BCR_decisions.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    (args.out/'NZ_BCR_summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
