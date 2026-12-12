#!/usr/bin/env python3
"""Second-pass visual review: regenerate six modified figures from retained R50R9 evidence.
No new observations, valuation, calibration, or scientific model. S1 recovers displayed
binary cells from the retained vector image and checks the manuscript totals.
"""
from pathlib import Path
from decimal import Decimal as D
import csv,io,json,zipfile,re,hashlib
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, LogLocator
import fitz
R=Path(__file__).resolve().parent; I=R/'inputs'; M=R/'out/main'; S=R/'out/supp'; M.mkdir(parents=True,exist_ok=True); S.mkdir(parents=True,exist_ok=True)
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'axes.titleweight':'bold','axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#475569','text.color':'#172b3d','axes.labelcolor':'#172b3d','xtick.color':'#172b3d','ytick.color':'#172b3d','figure.facecolor':'white'})
BLUE='#25577A'; TEAL='#087E83'; GOLD='#A66F22'; GREY='#697782'; LIGHT='#E3E8EC'; INK='#172b3d'; RED='#A04A36'; GRID='#E3E8EC'
meta={'Creator':'ECON-CERT deterministic visual replay','Producer':'Matplotlib','CreationDate':None,'ModDate':None}
def save(fig,p):fig.savefig(p,format='pdf',metadata=meta);plt.close(fig)
def readzip(name,member):
 with zipfile.ZipFile(I/name) as z:return list(csv.DictReader(io.StringIO(z.read(member).decode('utf-8-sig'))))
old=json.loads((I/'R50R9_figure_inputs.json').read_text()); record={'scope':'R50R10 visual-only second review; original scientific inputs/results unchanged.'}
# Fig. 1. Independent statuses converge on a scoped REPORT, not an unconditional release.
fig,ax=plt.subplots(figsize=(6.35,3.35));fig.subplots_adjust(0,0,1,1);ax.set_xlim(0,1);ax.set_ylim(0,1);ax.axis('off')
def box(x,y,w,h,text,fc='#F7FAFC',ec='#859AA9',size=8.7,bold=False):
 ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.008,rounding_size=0.015',fc=fc,ec=ec,lw=.8));ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=size,fontweight='bold' if bold else 'normal',linespacing=1.28)
def arrow(x,y,x2,y2):ax.annotate('',(x2,y2),(x,y),arrowprops={'arrowstyle':'-|>','color':'#687E8F','lw':1,'shrinkA':1,'shrinkB':1})
box(.08,.875,.84,.093,'Define claim, service, time, comparator and decision threshold',fc='#E6EDF2',size=9.4,bold=True)
box(.025,.729,.45,.087,'1  Numerical status',fc='#DFEAF3',size=9.4,bold=True);box(.525,.729,.45,.087,'2  Empirical claim scope',fc='#DFEFEC',size=9.4,bold=True)
arrow(.3,.875,.25,.816);arrow(.7,.875,.75,.816)
box(.025,.49,.45,.187,'Check an applicable model or source contract.\nIf supported and nonempty: compute [L, U].\nIf conflicting or unsupported: HOLD,\nor state an explicitly conditional result.',size=8.3)
box(.525,.49,.45,.187,'Check each required E0–E4 link:\nidentity, operation, event, delivery, value.\nMissing required link: HOLD the stronger claim.\nSupport is specific to the defined scope.',size=8.3)
arrow(.25,.729,.25,.677);arrow(.75,.729,.75,.677)
box(.025,.29,.45,.145,'For a supported family, D ≥ T:\nYES if L ≥ T; NO if U < T.\nOtherwise: review or abstain.',size=8.9)
box(.525,.29,.45,.145,'A numerical YES or NO cannot\nreplace a missing evidence link.\nRelease only a supported empirical assertion.',size=8.5)
arrow(.25,.49,.25,.435);arrow(.75,.49,.75,.435)
box(.07,.035,.86,.19,'Report the numerical status AND the admitted claim scope.\nUnresolved: request evidence relevant to the decision or hold.\nResolved: stop that numerical review;\nstronger empirical attribution still requires its evidence links.',fc='#F6F1E7',ec='#B7A16A',size=8.7,bold=False)
arrow(.25,.29,.35,.225);arrow(.75,.29,.65,.225)
save(fig,M/'claim_scoped_review.pdf')
# Fig. 4. Preserve original precision/disclosure panels byte-identically in the inputs.
# New lower panel uses the EXACT displayed residual widths from S11.2.
widths=[D('52138614.742'),D('23269864.742'),D('8918640.662'),D('768.388')]
source=(I/'S11_source.tex').read_text();assert all(s in source.replace('{','').replace('}','').replace('\\','') for s in ['52,138,614.742','23,269,864.742','8,918,640.662','768.388'])
assert widths[0]-widths[1]==D('28868750');assert widths[1]-widths[2]==D('14351224.080');assert abs((widths[2]-widths[3])-D('8917872.27'))<D('.005')
reduction=(1-widths[3]/widths[0])*100;assert reduction.quantize(D('.000001'))==D('99.998526')
# Make lower panel the same width as the retained vector page; draw label and direct values.
original=fitz.open(I/'figure4_original_panels.pdf');op=original[0];W=op.rect.width
fig,ax=plt.subplots(figsize=(W/72,2.06));fig.subplots_adjust(left=.19,right=.90,top=.80,bottom=.26)
y=np.arange(4);vals=np.array([float(x) for x in widths]);ax.set_xscale('log');ax.scatter(vals,y,s=28,c=[GREY,BLUE,BLUE,TEAL],marker='D',zorder=4)
ax.plot(vals,y,color='#A4B0BA',lw=1.0,ls='--',zorder=2)
labels=['None','08:25','+ 08:30','+ 09:20'];ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(250,1.9e8);ax.set_ylim(3.42,-.42);ax.set_xticks([1e3,1e4,1e5,1e6,1e7,1e8],['1k','10k','100k','1m','10m','100m']);ax.grid(axis='x',which='major',color=GRID);ax.set_axisbelow(True);ax.set_xlabel('Remaining conditional diagnostic width (AUD, log scale)',fontsize=8.5);ax.set_ylabel('Cumulative exact\ninterval reviews',fontsize=8.2)
ax.set_title('(c) Price–quantity review: prioritize three five-minute intervals',loc='left',pad=10)
for j,(v,label) in enumerate(zip(vals,['52.139m','23.270m','8.919m','768.39'])):
 ax.annotate(label,(v,j),xytext=(-6,0) if j<3 else (6,0),textcoords='offset points',ha='right' if j<3 else 'left',va='center',fontsize=8.3,fontweight='bold' if j==3 else 'normal')
ax.text(.98,.03,'99.9985% smaller width after three exact reveals',transform=ax.transAxes,ha='right',va='bottom',fontsize=7.6,color=TEAL,bbox={'facecolor':'white','edgecolor':'none','pad':1.5})
ax.tick_params(axis='y',length=0);ax.spines['left'].set_visible(False)
save(fig,R/'out'/'figure4_panel_c.pdf');extra=fitz.open(R/'out'/'figure4_panel_c.pdf');eh=extra[0].rect.height;out=fitz.open();p=out.new_page(width=W,height=op.rect.height+eh+3);p.show_pdf_page(fitz.Rect(0,0,W,op.rect.height),original,0);p.show_pdf_page(fitz.Rect(0,op.rect.height+3,W,op.rect.height+3+eh),extra,0);out.set_metadata({'title':'Decision-relevant evidence review','producer':'PyMuPDF vector composition'});out.save(M/'figure2_recomputed.pdf',garbage=4,deflate=True);out.close();extra.close();original.close()
record['interval_review']={'source':'S11.2; Table S33; reported residual widths','widths_AUD':[str(x) for x in widths],'clock_labels_AEST':['none','08:25','08:30','09:20'],'reduction_percent':str(reduction),'scope':'hypothetical exact integrated energy; not settlement, cash saving or guaranteed resolution'}
# Fig. 5. Read exact matched ledgers. Separate pairwise order from unity test.
of=readzip('Ofgem_Two_Vintage_Replay.zip','results/matched_73_projects.csv');nz=readzip('NZ_Battery_Replay.zip','results/NZ_BCR_decisions.csv');assert len(of)==73 and len(nz)==5
rj=np.array([int(x['rank_june']) for x in of]);rd=np.array([int(x['rank_december']) for x in of]);sel=np.array([int(x['selected_june']) for x in of]).astype(bool);delta=rd-rj
assert sorted(rj)==sorted(rd)==list(range(1,74));assert sum(sel)==16 and all(int(x['selected_june'])==int(x['selected_december']) for x in of);assert np.count_nonzero(delta)==19 and np.count_nonzero(delta[sel])==4 and sum(D(x['score_december'])!=D(x['score_june']) for x in of)==71
assert [(int(x['rank_june']),int(x['rank_december'])) for x in of if x['project'].startswith('Drakelow (Innova)')]==[(16,19)]
by={x['case']:(D(x['onslow']),D(x['portfolio'])) for x in nz};assert by=={x[0]:(D(x[1]),D(x[2])) for x in old['institutional']['nz_pairs']};assert sum(v>w for v,w in by.values())==4 and sum(v>1 for v,w in by.values())==1 and sum(w>1 for v,w in by.values())==0
fig=plt.figure(figsize=(6.35,4.65));a=fig.add_axes([.15,.60,.81,.29]);a.axhline(0,color='#64748B',lw=.8,zorder=1);a.scatter(rj[~sel],delta[~sel],s=12,color=GREY,marker='o',label='Not selected (57)',zorder=3);a.scatter(rj[sel],delta[sel],s=22,facecolors='white',edgecolors=TEAL,marker='D',linewidths=1.0,label='Selected at both vintages (16)',zorder=4)
a.set_xlim(0,75);a.set_ylim(-9,8);a.set_yticks([-8,-4,0,4,8]);a.set_xlabel('June 2026 economic rank');a.set_ylabel('Dec. − June rank\n(positive = worse)');a.set_title('(a) Ofgem: changing rank does not imply changing selection',loc='left',pad=14);a.grid(axis='y',color=GRID)
a.annotate('Drakelow 16 → 19',xy=(16,3),xytext=(5,6),arrowprops={'arrowstyle':'-','lw':.75,'color':INK},fontsize=8)
a.text(.99,.98,'71 score changes · 19 rank changes\n4 selected projects changed rank',transform=a.transAxes,ha='right',va='top',fontsize=7.5,bbox={'fc':'white','ec':'none','pad':1.3});a.legend(loc='upper center',bbox_to_anchor=(.5,-.38),ncol=2,frameon=False,fontsize=7.5)
b=fig.add_axes([.04,.02,.94,.415]);b.axis('off');b.set_xlim(0,1);b.set_ylim(0,1);b.text(0,.99,'(b) New Zealand: which reported assumptions change the unity test?',va='top',fontweight='bold',fontsize=9.6);b.text(.00,.865,'Cells report Onslow / alternative portfolio BCR; bold outline marks Onslow > 1.',fontsize=7.7,va='top')
for x,title in [(.42,'Base load (exit)'),(.81,'Continued industrial load')]:b.text(x,.73,title,fontsize=8.1,ha='center',fontweight='bold')
for y,l,cases in [(.48,'2%',['rate_2','nzas_stays_2']),(.23,'5%',['base_5','nzas_stays_5'])]:
 b.text(.06,y,l,ha='left',va='center',fontweight='bold',fontsize=9.1)
 for x,case in zip([.42,.81],cases):
  v,w=by[case];yes=v>1; fc='#E3F2EE' if yes else '#F2F4F6';ec=TEAL if yes else '#A6B2BA';b.add_patch(Rectangle((x-.18,y-.105),.36,.21,facecolor=fc,edgecolor=ec,lw=1.8 if yes else .65));b.text(x,y+.027,f'{v:.2f} / {w:.2f}',ha='center',va='center',fontsize=11,fontweight='bold' if yes else 'normal');b.text(x,y-.058,'Onslow > 1' if yes else 'Both below 1',ha='center',va='center',fontsize=7.8,color=TEAL if yes else GREY)
v,w=by['rate_8'];b.text(.06,.027,f'8% · base load: {v:.2f} / {w:.2f} — portfolio ratio higher; both below 1.',fontsize=8.0,va='bottom',ha='left');save(fig,M/'institutional_decisions.pdf');record['institutional']=old['institutional']
# Fig. 6. Bounded percentage axis and explicit certificate gains/losses in the frozen pair.
cohorts=old['temporal']['cohorts'];assert sum(c[2] for c in cohorts[-2:])==917316 and sum(c[7] for c in cohorts[-2:])==914878 and sum(c[5] for c in cohorts[-2:])==877891
transitions={'Feb 2026':(16618,29),'Aug 2026':(20463,65)};assert all(c[7]-c[5]==transitions[c[0]][0]-transitions[c[0]][1] for c in cohorts[-2:]);assert sum(v[0] for v in transitions.values())==37081 and sum(v[1] for v in transitions.values())==94
fig,ax=plt.subplots(figsize=(6.35,4.3));fig.subplots_adjust(left=.24,right=.70,bottom=.22,top=.95)
methods=[('Independent blocks',GREY,'s'),('Cumulative',BLUE,'o'),('Prefix PLA',GOLD,'^'),('Exact-first/offset',TEAL,'D')];ys=np.arange(5)*1.22
for i,(mon,stage,n,bytes_,*counts) in enumerate(cohorts):
 y=ys[i];ax.axhspan(y-.53,y+.53,color='#F0F6F5' if i>=3 else '#FFFFFF',zorder=0);avail=[(j,c) for j,c in enumerate(counts) if c is not None];offsets=np.linspace(-.36,.36,len(avail))
 for dy,(j,c) in zip(offsets,avail):
  v=100*c/n;l,color,m=methods[j];ax.scatter(v,y+dy,marker=m,color=color,s=26,zorder=3,clip_on=False);right=v<97.7;ax.annotate(f'{v:.2f}',(v,y+dy),xytext=(4,0) if right else (-4,0),textcoords='offset points',ha='left' if right else 'right',va='center',fontsize=7.7,fontweight='bold' if j==3 else 'normal')
 extra=''
 if mon in transitions:g,l=transitions[mon];extra=f'\n+{g:,} / −{l:,} vs cumulative'
 ax.text(1.07,y,f'{n:,} queries\n{bytes_:,} bytes'+extra,transform=ax.get_yaxis_transform(),fontsize=7.6,ha='left',va='center')
ax.set_yticks(ys,[m+'\n'+s for m,s,*_ in cohorts]);ax.set_ylim(ys[-1]+.6,-.6);ax.set_xlim(84,100);ax.set_xticks([85,90,95,100]);ax.set_xlabel('Defined queries resolved (%)');ax.tick_params(axis='y',length=0);ax.grid(axis='x',color=GRID);ax.axvline(100,color='#9CA3AF',lw=.7,ls=':');ax.spines['left'].set_visible(False)
fig.legend(handles=[Line2D([],[],marker=m,color=c,ls='',label=l,markersize=5) for l,c,m in methods],loc='lower center',bbox_to_anchor=(.50,.005),ncol=2,frameon=False,fontsize=8);save(fig,M/'matched_payload_temporal.pdf');record['temporal']=old['temporal'];record['temporal']['gain_loss_vs_cumulative']=transitions
# Fig. 7. Display denominator and unclassified count in separate columns; no pooled rates.
margin=old['abstention']['margin'];statuses=old['abstention']['statuses'];assert sum(margin)==17922;assert all(sum(s[1:4])==s[4] for s in statuses);assert sum(s[1] for s in statuses[1:])==2436
fig=plt.figure(figsize=(6.35,3.25));a=fig.add_axes([.15,.22,.30,.64]);b=fig.add_axes([.49,.19,.495,.68]);y=np.arange(4);a.barh(y,margin,color=[BLUE,GREY,GREY,GREY],height=.53);a.set_yticks(y,['Exact tie','0–0.01 pp*','0.01–0.1 pp*','>0.1 pp']);a.invert_yaxis();a.set_xlim(0,18500);a.set_xticks([0,5000,10000,15000],['0','5k','10k','15k']);a.set_xlabel('January abstentions');a.set_title('(a) Absolute margin',loc='left',fontsize=9.1);a.grid(axis='x',color=GRID);a.set_axisbelow(True);a.tick_params(axis='y',length=0)
for i,c in enumerate(margin):a.text(c+230,i,f'{c:,}',va='center',fontsize=7.7)
a.text(0,-.32,'* Lower endpoint excluded.',transform=a.transAxes,fontsize=7.2,color=GREY)
b.axis('off');b.set_xlim(0,1);b.set_ylim(0,1);b.set_title('(b) Classification of decoder abstentions',loc='left',fontsize=9.0)
xs=[.32,.53,.73,.91];heads=['Total','Proved\nambiguous','Tighter\nYES','Unclassified']
for x,t in zip(xs,heads):b.text(x,.86,t,ha='center',va='center',fontsize=7.1,fontweight='bold',color=TEAL if x==.53 else INK)
for i,(label,amb,yes,unk,n) in enumerate(statuses):
 yy=.64-i*.24;b.axhspan(yy-.10,yy+.10,color='#F0F6F4' if i else '#F1F4F7',zorder=0);b.text(.01,yy,label.replace('New release','Exact-first'),va='center',ha='left',fontsize=7.2)
 for x,c in zip(xs,[n,amb,yes,unk]):b.text(x,yy,f'{c:,}',ha='center',va='center',fontsize=8.0,fontweight='bold' if x in [.53,.91] and c else 'normal',color=RED if x==.91 and c else INK)
b.text(.01,-.065,'Different encoders and workloads;\ncounts are not pooled rates.',fontsize=7.3,color=GREY,ha='left',va='top');save(fig,M/'necessary_abstention.pdf');record['abstention']=old['abstention']
# Supplement S1. Recover displayed binary cells without claiming new raw-data replay.
doc=fitz.open(I/'S1_original.pdf');p=doc[0];draws=p.get_drawings();cells=[x for x in draws if x.get('fill') and (abs(x['fill'][0]-.0862745)<.001 or abs(x['fill'][0]-.9294118)<.001)]
ys=sorted({round(d['rect'].y0,3) for d in cells});rows=[]
for y0 in ys:
 cc=sorted([x for x in cells if round(x['rect'].y0,3)==y0],key=lambda x:x['rect'].x0);rows.append([int(x['fill'][0]<.5) for x in cc])
assert len(rows)==4 and all(len(r)==90 for r in rows);assert [sum(r) for r in rows]==[79,62,57,52];bounds=[0,33,54,63,74,81,90];assert [[sum(r[a:b]) for a,b in zip(bounds,bounds[1:])] for r in rows]==[[33,21,9,0,7,9],[33,21,8,0,0,0],[33,19,5,0,0,0],[33,14,5,0,0,0]]
priority=[i+1 for i in range(90) if rows[2][i] and not rows[3][i]];assert priority==[40,41,42,47,48];doc.close()
fig,ax=plt.subplots(figsize=(7.27,3.32));fig.subplots_adjust(left=.36,right=.98,top=.80,bottom=.26);ax.set_xlim(.5,90.5);ax.set_ylim(3.65,-.65)
for i,r in enumerate(rows):
 for j,v in enumerate(r):ax.add_patch(Rectangle((j+.56,i-.35),.88,.70,facecolor=TEAL if v else '#E4E9EC',edgecolor='none'))
for x in priority:ax.add_patch(Rectangle((x-.49,1.55),.98,1.92,fill=False,edgecolor=GOLD,lw=.9))
for x in bounds[1:-1]:ax.axvline(x+.5,color='#788A98',lw=.85)
for lo,hi,l in zip(bounds,bounds[1:],['22 Jan','4 Jun','11 Jun','12 Jun','14 Jun','16 Jun']):ax.text((lo+hi+1)/2,-.54,l,ha='center',va='bottom',fontsize=7.0,fontweight='bold')
ax.set_xticks([1,10,20,30,40,50,60,70,80,90]);ax.set_xlabel('Admitted five-minute endpoint index (six episodes; non-contiguous)');ax.set_yticks(range(4),['Energy target > 1 MW (79/90)','Raise Regulation enabled (62/90)','Computed Raise availability > 0 (57/90)','Assigned Raise target > 0 (52/90)']);ax.tick_params(axis='y',length=0);ax.spines['left'].set_visible(False);ax.spines['right'].set_visible(False)
fig.text(.02,.955,'Wivenhoe 2025: market fields are not measurements of service delivery',fontweight='bold',fontsize=10.1)
fig.legend(handles=[Patch(fc=TEAL,label='Positive / enabled'),Patch(fc='#E4E9EC',label='Criterion not met'),Patch(fc='none',ec=GOLD,label='Five availability/target mismatches')],loc='lower center',bbox_to_anchor=(.59,.015),frameon=False,ncol=3,fontsize=7.0);save(fig,S/'wivenhoe_signals.pdf')
record['S1']={'source':'R50R9 retained vector cells, cross-checked with S2 Table S11','rows':rows,'episode_bounds':bounds,'priority_columns':priority,'row_totals':[sum(r) for r in rows]}
(R/'out'/'figure_inputs_R50R10.json').write_text(json.dumps(record,indent=2,sort_keys=True)+'\n');print('R50R10 SIX FIGURE BUILD: PASS')
