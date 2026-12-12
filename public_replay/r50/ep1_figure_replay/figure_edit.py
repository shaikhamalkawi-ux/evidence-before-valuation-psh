from pathlib import Path
from decimal import Decimal
import fitz,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np,json
from PIL import Image,ImageDraw
r=Path(__file__).resolve().parent; o=r/'original_figures';d=r/'out'/'fig_review'
d.mkdir(parents=True,exist_ok=True)
(r/'out'/'main').mkdir(parents=True,exist_ok=True)
(r/'out'/'supp'/'figures').mkdir(parents=True,exist_ok=True)
# Existing panel c, same stored values/coordinates; no scientific calculation.
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'axes.titleweight':'bold','axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'axes.edgecolor':'#475569','text.color':'#172b3d','axes.labelcolor':'#172b3d','xtick.color':'#172b3d','ytick.color':'#172b3d','figure.facecolor':'white'})
BLUE='#25577A';TEAL='#087E83';GREY='#697782';GRID='#E3E8EC'
widths=['52138614.742','23269864.742','8918640.662','768.388'];vals=np.array([float(x) for x in widths]);y=np.arange(4)
original=fitz.open(r/'visual_inputs/figure4_original_panels.pdf');op=original[0];W=op.rect.width
fig,ax=plt.subplots(figsize=(W/72,2.06));fig.subplots_adjust(left=.19,right=.90,top=.80,bottom=.26)
ax.set_xscale('log');ax.scatter(vals,y,s=28,c=[GREY,BLUE,BLUE,TEAL],marker='D',zorder=4);ax.plot(vals,y,color='#A4B0BA',lw=1.0,ls='--',zorder=2)
labels=['None','08:25','+ 08:30','+ 09:20'];ax.set_yticks(y,labels);ax.invert_yaxis();ax.set_xlim(250,1.9e8);ax.set_ylim(3.42,-.42);ax.set_xticks([1e3,1e4,1e5,1e6,1e7,1e8],['1k','10k','100k','1m','10m','100m']);ax.grid(axis='x',which='major',color=GRID);ax.set_axisbelow(True);ax.set_xlabel('Remaining conditional diagnostic width (AUD, log scale)',fontsize=8.5);ax.set_ylabel('Cumulative exact\ninterval reviews',fontsize=8.2)
ax.set_title('(c) Price–quantity review: prioritize three five-minute intervals',loc='left',pad=10)
for j,(v,label) in enumerate(zip(vals,['52.139m','23.270m','8.919m','768.39'])):
 ax.annotate(label,(v,j),xytext=((-6,3),(-6,6),(-6,6),(6,7))[j],textcoords='offset points',ha='right' if j<3 else 'left',va='bottom',fontsize=8.3,fontweight='bold' if j==3 else 'normal')
ax.text(.98,.03,'99.9985% smaller width after three exact reveals',transform=ax.transAxes,ha='right',va='bottom',fontsize=7.6,color=TEAL,bbox={'facecolor':'white','edgecolor':'none','pad':1.5});ax.tick_params(axis='y',length=0);ax.spines['left'].set_visible(False)
fig.savefig(r/'out/panel_c_edited.pdf',format='pdf',metadata={'Creator':'ECON-CERT visual-only annotation placement','CreationDate':None,'ModDate':None});plt.close(fig)
extra=fitz.open(r/'out/panel_c_edited.pdf');eh=extra[0].rect.height;out=fitz.open();p=out.new_page(width=W,height=op.rect.height+eh+3);p.show_pdf_page(fitz.Rect(0,0,W,op.rect.height),original,0);p.show_pdf_page(fitz.Rect(0,op.rect.height+3,W,op.rect.height+3+eh),extra,0);out.set_metadata({'title':'Decision-relevant evidence review'});dest=r/'out/main/figure2_recomputed.pdf';out.save(dest,garbage=4,deflate=True);out.close()
# Crop redundant in-figure heading only. Vector artwork retained, caption carries year and takeaway.
oldpath=o/'supp/figures/wivenhoe_signals.pdf';old=fitz.open(oldpath);p=old[0];rect=fitz.Rect(0,28,p.rect.width,p.rect.height);new=fitz.open();q=new.new_page(width=rect.width,height=rect.height);q.show_pdf_page(q.rect,old,0,clip=rect);new.set_metadata({'title':'Wivenhoe market-field ribbons'});dest2=r/'out/supp/figures/wivenhoe_signals.pdf';new.save(dest2,garbage=4,deflate=True);new.close()
# Verify unchanged scientific geometry: every drawing of main fig (paths, colors, widths) and all text tokens unchanged; Wivenhoe cropped-region pixel parity and retained visible text.
a=fitz.open(o/'main/figure2_recomputed.pdf')[0];b=fitz.open(dest)[0]
def norm_draw(p):
 return [(str(x['items']),x['type'],x.get('color'),x.get('fill'),round(x.get('width') or 0,4)) for x in p.get_drawings()]
from collections import Counter
# Text comparison independent of positional ordering.
assert Counter(a.get_text().split())==Counter(b.get_text().split()),(Counter(a.get_text().split())-Counter(b.get_text().split()),Counter(b.get_text().split())-Counter(a.get_text().split()))
# The text annotation shift must not alter plot paths. Check direct vector equality, if platform differs fail.
assert norm_draw(a)==norm_draw(b), 'Drawing geometry differs'
old=fitz.open(oldpath)[0];new=fitz.open(dest2)[0];pix=old.get_pixmap(matrix=fitz.Matrix(2,2),clip=rect,alpha=False);pix2=new.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False);assert (pix.width,pix.height)==(pix2.width,pix2.height);assert pix.samples==pix2.samples,'crop pixel mismatch'
# Preserve comparisons at matched page width.
for key,x,y in [('figure4',o/'main/figure2_recomputed.pdf',r/'out/main/figure2_recomputed.pdf'),('figureS1',oldpath,dest2)]:
 ims=[]
 for path in (x,y):
  pp=fitz.open(path)[0];p=pp.get_pixmap(matrix=fitz.Matrix(1050/pp.rect.width,1050/pp.rect.width),alpha=False);ims.append(Image.frombytes('RGB',(p.width,p.height),p.samples))
 c=Image.new('RGB',(2120,max(i.height for i in ims)+28),'white');dr=ImageDraw.Draw(c);dr.text((5,4),'ORIGINAL',fill='black');dr.text((1065,4),'EDITORIAL REVISION',fill='black');c.paste(ims[0],(5,24));c.paste(ims[1],(1065,24));c.save(d/f'{key}_before_after.png')
(r/'out/figure_edit.json').write_text(json.dumps({'main_figure_4':{'data':'same locked width values and exact same vector plot paths','text_tokens':'identical','change':'offset value labels away from connecting line','status':'PASS vector and text lock'},'supp_figure_S1':{'data':'unchanged vector visible region','crop_y_points':28,'pixel_parity_at_144dpi':True,'change':'remove redundant top heading; caption carries year and scope','status':'PASS cropped-region pixel equality'}},indent=2))
print('FIGURE FIDELITY PASS')
