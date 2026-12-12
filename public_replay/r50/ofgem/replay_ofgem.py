#!/usr/bin/env python3
"""Two-vintage public Ofgem audit. Run: python replay_ofgem.py RAW_IMMUTABLE OUTPUT_DIR.
Requires PyMuPDF and Poppler pdftotext; no network access or model fitting.
All tabulated numbers are displayed scores/capacity/duration, not cash flows.
"""
import argparse, csv, hashlib, itertools, json, re, subprocess
from collections import Counter
from decimal import Decimal as D
from pathlib import Path
import fitz

SOURCES={
 'june':('June_minded_to_7e0977bfc0f2f1151551b798d37cd987d90bc43661bd49b4e4b58537087b1d49.pdf','7e0977bfc0f2f1151551b798d37cd987d90bc43661bd49b4e4b58537087b1d49',113,13,range(34,37),range(47,50)),
 'december':('December_final_8704c6a570b5f18514d6a1668b2913c0632ff94d6cc96db486f90015131c67eb.pdf','8704c6a570b5f18514d6a1668b2913c0632ff94d6cc96db486f90015131c67eb',107,11,range(76,80),range(80,84)),
 'impacts':('December_impacts_de3c4b6ce2bd0d6fe94284ee9c88e648d2aefec18416958472d1da74f44c98fe.pdf','de3c4b6ce2bd0d6fe94284ee9c88e648d2aefec18416958472d1da74f44c98fe',16,None,[],[])}
ALIASES={'Thorpe Marsh 1':'Thorpe Marsh 1 (Innova)','Thorpe Marsh 2':'Thorpe Marsh 2 (Innova)','Dalby Energy Storage':'Dalby Energy Park','Deeside':'Deeside Power'}
TECH=r'(PSH|CAES|Li-ion BESS|LAES/BESS|VFB/Zn|VFB)'
DEC=r'\d+(?:\.\d+)?'; SCORE=r'-?\d+\.\d+'
EA=re.compile(rf'^\s*(\d+)\s+(.+?)\s{{2,}}{TECH}\s{{2,}}(\w+)\s+({DEC})\s+({DEC})\s+(\d{{4}})\s+({SCORE})\s+({SCORE})\s+({SCORE})\s*$')
FA=re.compile(rf'^\s*(\d+)(\s*\(adj\))?\s+(.+?)\s{{2,}}{TECH}\s{{2,}}(\w+)\s+({DEC})\s+({DEC})\s+(\d{{4}})\s+(Above|Below|No Data\*?)\s+(Above|Below|No Data\*?)\s*$')
SELECT=re.compile(rf'^\s*(.+?)\s{{2,}}{TECH}\s{{2,}}(\w+)\s+({DEC})\s+({DEC})\s*$')

def key(s): return ALIASES.get(s,s)
def region(s): return s.replace('\n',' ').strip().replace(' _','').replace(' ','_')
def poppler(file,page): return subprocess.check_output(['pdftotext','-f',str(page),'-l',str(page),'-layout',str(file),'-'],text=True)
def parse_lines(text,pattern): return [m.groups() for line in text.splitlines() if (m:=pattern.match(line))]
def same_table(page,n):
 ts=[t for t in page.find_tables().tables if t.col_count==n]; assert len(ts)==1; return ts[0].extract()[1:]
def write_csv(p,rows):
 with p.open('w',encoding='utf-8',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sign(x): return (x>0)-(x<0)

def run(raw,out):
 out.mkdir(parents=True,exist_ok=True); data={}; selections={}; counts=Counter(); source_records=[]
 for vintage,(name,sha,np,sel,ep,fp) in SOURCES.items():
  f=raw/name; assert hashlib.sha256(f.read_bytes()).hexdigest()==sha; d=fitz.open(f); assert len(d)==np
  assert 'Open Government Licence' in d[1].get_text(); source_records.append(dict(vintage=vintage,file=name,sha256=sha,bytes=f.stat().st_size,pages=np))
  if vintage=='impacts':
   t=' '.join(d[8].get_text().split())+' '+' '.join(d[9].get_text().split()); assert '2.1%' in t and '0.7%' in t and 'single interim scenario' in t; continue
  rows=[]; financial={}
  for page in ep:
   a=parse_lines(d[page-1].get_text(sort=True),EA); b=parse_lines(poppler(f,page),EA)
   assert a==b,(vintage,page,'Poppler disagreement')
   c=same_table(d[page-1],10); assert len(a)==len(c)
   for tup,row in zip(a,c):
    row=[x.replace('\n',' ').strip() for x in row];row[3]=region(row[3]);assert list(tup)==row,(vintage,page,tup,row)
    rank,n,tech,reg,cap,duration,year,score,mon,non=tup
    rows.append(dict(project=key(n),source_name=n,technology=tech,region=reg,capacity_mw=D(cap),duration_h=D(duration),first_operation=int(year),rank=int(rank),score=D(score),monetised_score=D(mon),nonmonetised_score=D(non),EA_page=page))
    counts['EA_row_checks']+=1;counts['EA_cell_agreement']+=10
  assert len(rows)==73 and sorted(r['rank'] for r in rows)==list(range(1,74)); assert len({r['project'] for r in rows})==73
  assert all(a['score']>=b['score'] for a,b in zip(rows,rows[1:])); assert max(abs(r['score']-r['monetised_score']-r['nonmonetised_score']) for r in rows)<=D('.01')
  by_rank={r['rank']:r for r in rows}
  for page in fp:
   a=parse_lines(d[page-1].get_text(sort=True),FA); b=parse_lines(poppler(f,page),FA)
   # Layout engines may differ in whitespace before (adj); normalize this one printed marker.
   norm=lambda rr:[(r[0],bool(r[1]),*r[2:]) for r in rr]
   assert norm(a)==norm(b),(vintage,page,'FA Poppler disagreement',len(a),len(b))
   c=same_table(d[page-1],9); assert len(a)==len(c),(vintage,page,len(a),len(c))
   for tup,row in zip(a,c):
    rank,adj,n,tech,reg,cap,dur,year,sub,ass=tup; rk=int(rank); rr=by_rank[rk]
    assert re.sub(r'\s+','',row[0])==rank+('(adj)' if adj else '')
    assert [n,tech,reg,cap,dur,year,sub,ass]==[row[1],row[2],region(row[3]),*row[4:]]
    assert key(n)==rr['project'] and (tech,reg,D(cap),D(dur),int(year))==tuple(rr[k] for k in ['technology','region','capacity_mw','duration_h','first_operation'])
    assert rk not in financial;financial[rk]=dict(FA_page=page,FA_source_name=n,submitted_FA_raw=sub,assessed_FA_raw=ass,assessed_FA=ass.rstrip('*'),submitted_FA=sub.rstrip('*'));counts['FA_rows_agree']+=1;counts['FA_cell_agreement']+=9
  assert len(financial)==73
  a=parse_lines(d[sel-1].get_text(sort=True),SELECT); b=parse_lines(poppler(f,sel),SELECT); c=same_table(d[sel-1],5)
  assert len(a)==len(b)==len(c)==16,(vintage,len(a),len(b),len(c));assert a==b
  sels={}
  for tup,row in zip(a,c):
   n,tech,reg,cap,dur=tup;assert [n,tech,reg,cap,dur]==[row[0],row[1],region(row[2]),row[3],row[4]]
   name=key(n);r=next(x for x in rows if x['project']==name); assert (tech,reg,D(cap),D(dur))==tuple(r[k] for k in ['technology','region','capacity_mw','duration_h']); sels[name]=D(cap);counts['award_cells_agree']+=5
  for r in rows:r.update(financial[r['rank']]);r['selected']=int(r['project'] in sels);r['selection_page']=sel
  data[vintage]={r['project']:r for r in rows};selections[vintage]=sels;write_csv(out/f'{vintage}_source_rows.csv',rows)
 J,F=data['june'],data['december']; A,B=selections.values(); assert J.keys()==F.keys() and A==B; assert len(A)==16 and sum(A.values())==7645
 joined=[]
 for k,a in J.items():
  b=F[k]; common=['technology','region','capacity_mw','duration_h','first_operation'];assert all(a[c]==b[c] for c in common)
  r=dict(project=k,**{c:a[c] for c in common},name_june=a['source_name'],name_december=b['source_name'],alias_match=int(a['source_name']!=b['source_name']))
  for c in ['rank','score','monetised_score','nonmonetised_score','submitted_FA','assessed_FA','selected','EA_page','FA_page','selection_page']:
   r[c+'_june']=a[c];r[c+'_december']=b[c]
  for c in ['rank','score','monetised_score','nonmonetised_score']:r['delta_'+c]=b[c]-a[c]
  joined.append(r)
 assert sum(r['alias_match'] for r in joined)==3;write_csv(out/'matched_73_projects.csv',joined)
 reverse=[]
 for a,b in itertools.combinations(joined,2):
  x=a['score_june']-b['score_june'];y=a['score_december']-b['score_december'];ord_rev=(a['rank_june']-b['rank_june'])*(a['rank_december']-b['rank_december'])<0
  if x*y<0:reverse.append(dict(project_a=a['project'],project_b=b['project'],gap_june=x,gap_december=y,published_rank_reversal=int(ord_rev),safe_half_last_digit=int(abs(x)>D('.01') and abs(y)>D('.01'))))
 assert len(reverse)==28 and all(r['published_rank_reversal'] for r in reverse) and sum(r['safe_half_last_digit'] for r in reverse)==27
 write_csv(out/'strict_pair_reversals.csv',reverse)
 stats={}
 for field in ['score','monetised_score','nonmonetised_score','rank']:
  vals=[r['delta_'+field] for r in joined];n=Counter(sign(x) for x in vals);stats[field]=dict(increased=n[1],decreased=n[-1],unchanged=n[0],min=str(min(vals)),max=str(max(vals)))
 assert stats['score']==dict(increased=63,decreased=8,unchanged=2,min='-2.85',max='7.58');assert stats['rank']['unchanged']==54
 assert sum(r['selected_june']!=r['selected_december'] for r in joined)==0
 assert sum(r['selected_june'] and r['delta_score']!=0 for r in joined)==15
 assert sum(r['selected_june'] and r['delta_rank']!=0 for r in joined)==4
 assert all(r['assessed_FA_june']==r['assessed_FA_december'] for r in joined)
 assert Counter(r['assessed_FA_june'] for r in joined)=={'Above':57,'Below':15,'No Data':1}
 assert sum(r['selected_june'] and r['assessed_FA_june']=='Below' for r in joined)==1
 for vintage,d in data.items():
  top={k for k,v in d.items() if v['rank']<=16}; hard=set(sorted((k for k,v in d.items() if v['assessed_FA']=='Above'),key=lambda k:d[k]['rank'])[:16]);
  def compare(s):return dict(overlap=len(s&A.keys()),capacity_mw=str(sum(d[k]['capacity_mw'] for k in s)),extra=sorted(s-A.keys()),missed=sorted(A.keys()-s))
  stats[vintage]={'rank_only':compare(top),'rank_plus_hard_FA':compare(hard)}
 assert stats['june']['rank_only']['capacity_mw']=='7825' and stats['december']['rank_only']['capacity_mw']=='7505'
 assert stats['june']['rank_plus_hard_FA']==stats['december']['rank_plus_hard_FA'];assert stats['december']['rank_plus_hard_FA']['capacity_mw']=='7725'
 summary=dict(status='PASS',scope='Displayed public assessment scores and selected membership; no monetary/certified benefit or causal attribution',sources=source_records,checks=dict(counts),projects=73,pairs=2628,strict_pair_reversals=28,rounding_safe_strict_reversals=27,selection_unchanged=16,capacity_mw=7645,selected_score_changes=15,selected_rank_changes=4,assessed_FA_categories={'Above':57,'Below':15,'No Data':1},FA_category_changes=0,results=stats)
 (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2));return summary
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('raw',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.raw,a.out)
