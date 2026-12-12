"""Exact rational replay of published annual-cost figures; no cost model calibration."""
from fractions import Fraction as F
from pathlib import Path
from itertools import product
from decimal import Decimal, ROUND_HALF_UP
import csv, json

HERE = Path(__file__).resolve().parent

def rat(x):
    return f'{x.numerator}/{x.denominator}'

def fdecimal(x):
    return f'{float(x):.12f}'

def read_rows():
    with (HERE/'inputs.csv').open() as f:
        return list(csv.DictReader(f))

def cost_margin(A,C,d,u):
    return A*(1-d)-C*(1+u)

def run(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    checks={}; grid_checks=0; rows=[]
    def check(name, condition):
        if not condition: raise AssertionError(name)
        checks[name]='PASS'
    data=read_rows()
    check('four source rows',len(data)==4)
    for row in data:
        key=row['record'];A=F(row['alternative_annual_USD']);C=F(row['project_annual_USD']);E=F(row['annual_generation_MWh']);M=F(row['published_margin_USD'])
        check(key+': source sign and subtraction',A>C>0 and A-C==M)
        check(key+': positive energy',E==3561000 and row['capacity_MW']=='1200')
        lam=C/A; h=1-lam; p=M/C; t=M/(A+C)
        check(key+': comparator only equality',cost_margin(A,C,h,0)==0)
        check(key+': project only equality',cost_margin(A,C,0,p)==0)
        check(key+': equal opposing changes equality',cost_margin(A,C,t,t)==0)
        check(key+': strict interior',cost_margin(A,C,t/2,t/2)>0)
        check(key+': strict failure outside',cost_margin(A,C,2*t,2*t)<0)
        check(key+': normalized frontier',h-lam*t-t==0)
        check(key+': per-energy parity',(A-C)/E==A/E-C/E)
        for d,u in product([F(i,100) for i in range(0,21)],repeat=2):
            corners=[cost_margin(A,C,dd,uu) for dd,uu in product([F(0),d],[F(0),u])]
            L=cost_margin(A,C,d,u);U=M
            assert min(corners)==L and max(corners)==U
            assert L/A==h-d-lam*u
            assert (L>0)==(d+lam*u<h)
            grid_checks+=1
        rows.append(dict(record=key,margin_USD=str(M),alternative_USD_per_MWh=fdecimal(A/E),break_even_alternative_USD_per_MWh=fdecimal(C/E),margin_USD_per_MWh=fdecimal(M/E),comparator_reduction_limit_exact=rat(h),comparator_reduction_limit_percent=fdecimal(100*h),project_increase_limit_exact=rat(p),project_increase_limit_percent=fdecimal(100*p),common_opposing_limit_exact=rat(t),common_opposing_limit_percent=fdecimal(100*t),cost_ratio_exact=rat(lam)))
    by={r['record']:r for r in data}
    for prefix,first,second,target in [('FEIS','FEIS_applicant','FEIS_staff',68266),('License','License_applicant','License_conditioned',70267)]:
        check(prefix+': conditioned cost increment',int(by[second]['project_annual_USD'])-int(by[first]['project_annual_USD'])==target)
    check('binding cost ratio',max(rows,key=lambda r:F(r['cost_ratio_exact']))['record']=='License_conditioned')
    check('binding common stress',min(rows,key=lambda r:F(r['common_opposing_limit_exact']))['record']=='License_conditioned')
    # Explicit comparator derivation gap is a source observation, not a corrected comparator.
    check('literal two stated reference scales',1000+100==1100!=1200)
    A=F(by['License_conditioned']['alternative_annual_USD']); E=F(by['License_conditioned']['annual_generation_MWh'])
    check('2026 printed comparator LCOS',A/E==F('187.08'))
    for key,target,mt in [('License_applicant','165.67','21.41'),('License_conditioned','165.69','21.39')]:
        C=F(by[key]['project_annual_USD']);M=A-C
        def round2(x): return str((Decimal(x.numerator)/Decimal(x.denominator)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP))
        check(key+': displayed cost per MWh',round2(C/E)==target)
        check(key+': displayed margin per MWh',round2(M/E)==mt)
    with (out/'decision_frontiers.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    summary={'scope':'retrospective published modeled comparisons, no empirically calibrated error set','checks':checks,'named_checks_passed':len(checks),'rectangle_corner_checks':grid_checks,'binding_record':'License_conditioned','strict_rule':'d + (C/A) u < 1-C/A','no_actual_field_validation':True,'comparator_assembly':'HOLD; 1000 and 100 MW source scales named for 1200 MW, multiplicity and aggregation not specified'}
    (out/'QA.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({k:v for k,v in summary.items() if k!='checks'},indent=2))
if __name__=='__main__':
    import sys
    run(sys.argv[1] if len(sys.argv)>1 else HERE/'results')
