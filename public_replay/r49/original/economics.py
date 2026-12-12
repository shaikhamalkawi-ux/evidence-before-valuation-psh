"""Additional conditional value-threshold sensitivity. All figures are scenarios, no new Hatta value estimate."""
import csv,json
from decimal import Decimal as D,getcontext
from pathlib import Path
from fractions import Fraction as F
getcontext().prec=50
out=Path(__file__).resolve().parent/'release'
cap=D('1421')/D('3.6725');costs=list(map(D,['7.9073','6.4680','7.1863','4.2468','3.4730','3.8612']));charge=D('0.031732566')*D(10)**6/D(1500)
rates=list(map(D,['0','.02','.0408','.06','.08']));E=list(map(D,['48222','90000','150000','300000']));values=list(map(D,['100','150','200','300','500','750']));rows=[];checks=0
for r in rates:
 A=sum((1+r)**(-i) for i in range(1,81));Af=sum((1+F(r))**(-i) for i in range(1,81));assert abs(A-D(Af.numerator)/D(Af.denominator))<D('1e-45')
 for e in E:
  for j,m in enumerate(costs):
   for label,c in [('zero',D(0)),('phase6',charge)]:
    annual=m+cap/A;v=annual*10**6/e+c
    v2=(F(m)+F(D('1421'))/F(D('3.6725'))/Af)*10**6/F(e)+F(c)
    assert abs(v-D(v2.numerator)/D(v2.denominator))<D('1e-42');checks+=1
    counts=sum(vv>v for vv in values)
    for vv in values:
     margin=(vv-c)*e/10**6-annual
     assert (margin>0)==(vv>v);checks+=1
    rows.append(dict(rate=str(r),eligible_MWh=str(e),anchor=j+1,charging=label,value_boundary_USD_per_MWh=str(v),positive_value_stresses=counts))
assert len(rows)==240
with (out/'Hatta_value_threshold_grid.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
summary=[]
for r in rates:
 for e in E:
  z=[D(x['value_boundary_USD_per_MWh']) for x in rows if x['rate']==str(r) and x['eligible_MWh']==str(e) and x['charging']=='zero'];p=[D(x['value_boundary_USD_per_MWh']) for x in rows if x['rate']==str(r) and x['eligible_MWh']==str(e) and x['charging']=='phase6'];assert len(z)==len(p)==6
  summary.append(dict(rate=str(r),eligible_MWh=str(e),zero_low=str(min(z)),zero_high=str(max(z)),phase6_low=str(min(p)),phase6_high=str(max(p))))
with (out/'Hatta_value_threshold_summary.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=summary[0]);w.writeheader();w.writerows(summary)
# Separate historical Purulia economic screen: values already verified in R46 S15.3.
pur=[]
for y,e,c,lo,hi,mid in [('2008-09','652.36','5.04','3.58','5.90','4.74'),('2009-10','852.36','4.69','3.68','5.90','4.79')]:
 e,c,lo,hi,mid=map(D,[e,c,lo,hi,mid]);assert mid==(lo+hi)/2
 l=(lo-c)*e;u=(hi-c)*e;v=(mid-c)*e;assert l<0<u
 pur.append(dict(year=y,net_generation_GWh=str(e),cost_INR_per_kWh=str(c),low_reference_tariff=str(lo),high_reference_tariff=str(hi),mid_reference_tariff=str(mid),lower_margin_million_INR=str(l),upper_margin_million_INR=str(u),midpoint_margin_million_INR=str(v),scope='historical_reference_tariff_screen_not_observed_procurement_savings'))
with (out/'Purulia_historical_decision.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=pur[0]);w.writeheader();w.writerows(pur)
(out/'economics_QA.json').write_text(json.dumps({'status':'PASS','threshold_grid':len(rows),'strict_sign_and_fraction_checks':checks,'purulia_rows':pur,'scenario_only':True},indent=2)+'\n')
for x in summary:
 if x['eligible_MWh'] in ('48222','150000'):print(x['rate'],x['eligible_MWh'],*[f'{D(x[k]):.2f}' for k in ('zero_low','zero_high','phase6_low','phase6_high')])
