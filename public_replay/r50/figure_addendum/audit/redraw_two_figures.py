#!/usr/bin/env python3
"""File 5: draw existing data only, from the frozen Visual_Replay ledger.
No source calculation or scientific analysis is executed. The retained upper
panels of Figure 4 are inserted as vector artwork. Scientific data, axis
limits, panel identities, categories, and caption claims are unchanged.
"""
from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle,Patch
import fitz
R=Path(__file__).resolve().parents[1]; V=R/'audit/visual_code';I=V/'inputs'; M=R/'main'; S=R/'supp/figures'
inputs=json.loads((V/'expected_figure_inputs.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'axes.titleweight':'bold','axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#344454','text.color':'#172b3d','axes.labelcolor':'#172b3d','xtick.color':'#172b3d','ytick.color':'#172b3d','figure.facecolor':'white'})
BLUE='#25577A';TEAL='#087E83';GOLD='#A66F22';GREY='#697782';GRID='#E3E8EC';INK='#172b3d'
meta={'Creator':'Deterministic figure typesetting from retained input ledger','CreationDate':None,'ModDate':None}
# Figure 4(c): identical plot geometry and labels; offset the four number labels
# above the plotted connector, particularly 768.39, to avoid line/text collision.
orig=fitz.open(I/'figure4_original_panels.pdf');op=orig[0];W=op.rect.width
fig,ax=plt.subplots(figsize=(W/72,2.06));fig.subplots_adjust(left=.19,right=.90,top=.80,bottom=.26)
y=np.arange(4);vals=np.array([float(x) for x in inputs['interval_review']['widths_AUD']]);ax.set_xscale('log');ax.scatter(vals,y,s=28,c=[GREY,BLUE,BLUE,TEAL],marker='D',zorder=4)
ax.plot(vals,y,color='#8393A0',lw=1.1,ls='--',zorder=2)
ax.set_yticks(y,['None','08:25','+ 08:30','+ 09:20']);ax.invert_yaxis();ax.set_xlim(250,1.9e8);ax.set_ylim(3.42,-.42);ax.set_xticks([1e3,1e4,1e5,1e6,1e7,1e8],['1k','10k','100k','1m','10m','100m']);ax.grid(axis='x',which='major',color=GRID);ax.set_axisbelow(True);ax.set_xlabel('Remaining conditional diagnostic width (AUD, log scale)',fontsize=8.5);ax.set_ylabel('Cumulative exact\ninterval reviews',fontsize=8.2)
ax.set_title('(c) Price–quantity review: prioritize three five-minute intervals',loc='left',pad=10)
# All label strings are exactly those from the retained source.
for j,(v,label) in enumerate(zip(vals,['52.139m','23.270m','8.919m','768.39'])):
 offset=(-6,3) if j==0 else ((-6,7) if j<3 else (6,8))
 ax.annotate(label,(v,j),xytext=offset,textcoords='offset points',ha='right' if j<3 else 'left',va='bottom',fontsize=8.3,fontweight='bold' if j==3 else 'normal')
ax.text(.98,.03,'99.9985% smaller width after three exact reveals',transform=ax.transAxes,ha='right',va='bottom',fontsize=7.6,color=TEAL,bbox={'facecolor':'white','edgecolor':'none','pad':1.5})
ax.tick_params(axis='y',length=0);ax.spines['left'].set_visible(False);ax.spines['bottom'].set_linewidth(1.0)
for t in ax.get_xticklabels()+ax.get_yticklabels():t.set_color(INK)
fig.savefig(R/'audit/figure4_panel_c.pdf',format='pdf',metadata=meta);plt.close(fig)
extra=fitz.open(R/'audit/figure4_panel_c.pdf');eh=extra[0].rect.height;out=fitz.open();p=out.new_page(width=W,height=op.rect.height+eh+3);p.show_pdf_page(fitz.Rect(0,0,W,op.rect.height),orig,0);p.show_pdf_page(fitz.Rect(0,op.rect.height+3,W,op.rect.height+3+eh),extra,0);out.set_metadata({'title':'Decision-relevant evidence review','producer':'PyMuPDF vector composition'});out.save(M/'figure2_recomputed.pdf',garbage=4,deflate=True);out.close();extra.close();orig.close()
# Figure S1: same 360 frozen binary cells and boundary geometry. Redundant
# figure-wide title repeats the external caption; omit it and trim top whitespace.
q=inputs['S1'];rows=q['rows'];bounds=q['episode_bounds'];priority=q['priority_columns']
fig,ax=plt.subplots(figsize=(7.27,3.32));fig.subplots_adjust(left=.36,right=.98,top=.80,bottom=.26);ax.set_xlim(.5,90.5);ax.set_ylim(3.65,-.65)
for i,r in enumerate(rows):
 for j,v in enumerate(r):ax.add_patch(Rectangle((j+.56,i-.35),.88,.70,facecolor=TEAL if v else '#E4E9EC',edgecolor='none'))
for x in priority:ax.add_patch(Rectangle((x-.49,1.55),.98,1.92,fill=False,edgecolor=GOLD,lw=.9))
for x in bounds[1:-1]:ax.axvline(x+.5,color='#788A98',lw=.85)
for lo,hi,l in zip(bounds,bounds[1:],['22 Jan','4 Jun','11 Jun','12 Jun','14 Jun','16 Jun']):ax.text((lo+hi+1)/2,-.54,l,ha='center',va='bottom',fontsize=7.0,fontweight='bold')
ax.set_xticks([1,10,20,30,40,50,60,70,80,90]);ax.set_xlabel('Admitted five-minute endpoint index (six episodes; non-contiguous)');ax.set_yticks(range(4),['Energy target > 1 MW (79/90)','Raise Regulation enabled (62/90)','Computed Raise availability > 0 (57/90)','Assigned Raise target > 0 (52/90)']);ax.tick_params(axis='y',length=0);ax.spines['left'].set_visible(False);ax.spines['right'].set_visible(False);ax.spines['bottom'].set_linewidth(1.0)
fig.legend(handles=[Patch(fc=TEAL,label='Positive / enabled'),Patch(fc='#E4E9EC',label='Criterion not met'),Patch(fc='none',ec=GOLD,label='Five availability/target mismatches')],loc='lower center',bbox_to_anchor=(.59,.015),frameon=False,ncol=3,fontsize=7.0)
fig.savefig(R/'audit/s1_no_internal_title.pdf',format='pdf',metadata=meta);plt.close(fig)
# Set a crop box above the first date label; no clipping of any scientific glyph.
d=fitz.open(R/'audit/s1_no_internal_title.pdf');p=d[0];p.set_cropbox(fitz.Rect(0,30,p.rect.width,p.rect.height));d.save(S/'wivenhoe_signals.pdf',garbage=4,deflate=True);d.close()
print('Two figures rendered from retained data arrays; no scientific rerun.')
