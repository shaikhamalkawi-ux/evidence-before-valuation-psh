"""Exact rational replay of a published institutional decision. No third-party raw data needed."""
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import json, csv, random
root=Path(__file__).resolve().parent
src=json.loads((root/'source_inputs.json').read_text())
h=Q(src['printed_half_width']); F=Q(src['funding_amount']); tau=Q(src['tolerance_ratio'])
full={k:Q(v) for k,v in src['weighted_full_funding'].items()}
a=Q(src['weighted_no_funding_storage']); b=full['1A(4)']; c=full['2']
A,B,C=[(x-h,x+h) for x in (a,b,c)]
checks=[]
def check(name,cond):
 assert cond,name
 checks.append(name)
def root_at(a,b,c,r):return F*(r*c-a)/(b-a)
def margin(f,r,a,b,c):return (1-f/F)*a+(f/F)*b-r*c
def bounds(f,r):
 v=[margin(f,r,x,y,z) for x,y,z in product(A,B,C)]
 return min(v),max(v)
def exact_range(r):
 v=[root_at(x,y,z,r) for x,y,z in product(A,B,C)]
 return min(v),max(v)
check('positive affine slope throughout input box',B[0]>A[1])
rows=[]
for key,r in [('strict_preference',Q(1)),('within_five_percent',tau)]:
 check(key+' interior root for all endpoints',A[1]<r*C[0] and r*C[1]<B[0])
 lo,hi=exact_range(r)
 check(key+' sharp lower root attained',bounds(lo,r)[1]==0)
 check(key+' sharp upper root attained',bounds(hi,r)[0]==0)
 check(key+' lower endpoint excludes positive margin',bounds(lo-Q(1,10000),r)[1]<0)
 check(key+' upper endpoint guarantees positive margin',bounds(hi+Q(1,10000),r)[0]>0)
 rows.append(dict(rule=key,ratio=str(r),central=str(root_at(a,b,c,r)),lower=str(lo),upper=str(hi),central_decimal=float(root_at(a,b,c,r)),lower_decimal=float(lo),upper_decimal=float(hi)))
# Full funding and no-funding rankings, with explicit nearest-million outer enclosure.
no=dict(full);no['1A(4)']=a
ranking=[]
for name,vals in [('full',full),('none',no)]:
 winner=max(vals,key=vals.get); ordered=sorted(vals,key=vals.get,reverse=True); rival=ordered[1]
 gap=vals[winner]-vals[rival]-2*h
 check(name+' unique top option at all rounding-compatible points',gap>0)
 ranking.append(dict(funding=name,winner=winner,strongest_rival=rival,lower_gap=float(gap),upper_gap=float(gap+4*h)))
check('diesel comparator remains strongest fixed rival',all(full['2']-h>v+h for k,v in full.items() if k not in ('2','1A(4)')))
check('strict ordering flips',ranking[0]['winner']!=ranking[1]['winner'])
check('full funding lower gap',bounds(F,Q(1))==(Q(15),Q(17)))
check('no funding upper gap',bounds(Q(0),Q(1))==(Q(-27),Q(-25)))
check('central scenario sign positive',src['central_pair']['1A(4)']-src['central_pair']['2']>2*h)
check('low scenario sign negative',src['low_pair']['1A(4)']-src['low_pair']['2']< -2*h)
# Compute and write derivation before loading the separately stored reported thresholds.
result=dict(scope='exact rounding-box replay conditional on unchanged first-year funding profile and 2022 assessment model; no new field observation',thresholds=rows,rankings=ranking,unknown_funding_margin_A_minus_B=[float(bounds(Q(0),Q(1))[0]),float(bounds(F,Q(1))[1])],full_margin=list(map(float,bounds(F,Q(1)))),no_funding_margin=list(map(float,bounds(Q(0),Q(1)))),possible_top_options=['1A(4)','2'])
(root/'derived_before_target_comparison.json').write_text(json.dumps(result,indent=2)+'\n')
target=json.loads((root/'comparison_targets.json').read_text())
strict=Q(target['reported_equal_benefit_funding']); tol=Q(target['reported_sufficient_funding_5pct'])
for name,r,t in [('strict',Q(1),strict),('tolerance',tau,tol)]:
 lo,hi=exact_range(r);check(name+' published threshold contained',lo<=t<=hi)
check('full reported rank matched',ranking[0]['winner']==target['reported_full_funding_winner'])
check('none reported rank matched',ranking[1]['winner']==target['reported_no_funding_winner'])
# Joint feasibility witness: both printed target thresholds can coexist in one rounding box.
# This is a constructed compatibility witness, NOT estimated source parameters.
slope=(1-tau)*c/(strict-tol); aa=c-slope*strict; bb=aa+slope*F
check('joint witness endpoint a in box',A[0]<=aa<=A[1]);check('joint witness endpoint b in box',B[0]<=bb<=B[1]);check('joint witness comparator in box',C[0]<=c<=C[1]);check('joint witness strict root',root_at(aa,bb,c,Q(1))==strict);check('joint witness tolerance root',root_at(aa,bb,c,tau)==tol)
# Independent analytic endpoint expressions vs exhaustive corner enumeration.
for r in [Q(1),tau]:
 analytic=(F*(r*C[0]-A[1])/(B[1]-A[1]), F*(r*C[1]-A[0])/(B[0]-A[0]))
 check('analytic-corner agreement '+str(r),analytic==exact_range(r))
# Finite stress only; proof is monotonicity, not this test.
rng=random.Random(50)
for _ in range(1000):
 xs=[lo+(hi-lo)*Q(rng.randrange(1001),1000) for lo,hi in (A,B,C)]
 for r in (Q(1),tau):
  lo,hi=exact_range(r); assert lo<=root_at(*xs,r)<=hi
check('1000 rational box stress points, both rules',True)
result.update(reported_targets={'strict':str(strict),'tolerance':str(tol)},joint_compatibility_witness={k:str(v) for k,v in [('a',aa),('b',bb),('c',c),('slope',slope)]},target_status='PASS_COMPATIBLE_NOT_EXACT_RECONSTRUCTION',checks=checks,check_count=len(checks),stress_point_count=1000,stress_rule_checks=2000)
(root/'replay_results.json').write_text(json.dumps(result,indent=2)+'\n')
with (root/'decision_frontier.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['funding_AUD_m','strict_margin_lo','strict_margin_hi','strict_status','tolerance_margin_lo','tolerance_margin_hi','tolerance_status'])
 for j in range(451):
  q=Q(j,10);l,u=bounds(q,Q(1));l2,u2=bounds(q,tau)
  w.writerow([float(q),float(l),float(u),'STRICT' if l>0 else 'EXCLUDED' if u<=0 else 'UNRESOLVED',float(l2),float(u2),'PASS' if l2>=0 else 'EXCLUDED' if u2<0 else 'UNRESOLVED'])
print(json.dumps(result,indent=2))
