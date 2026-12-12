"""Move only the original final legend group; never reconstruct a trace.
Inputs: R50R10 vector PDFs. Output: standalone vector PDFs, exact source-stream checks.
"""
from pathlib import Path
import hashlib,json,fitz,numpy as np
root=Path(__file__).resolve().parent
out=root/'out';out.mkdir(exist_ok=True)
# Original legend path bounding boxes, taken from PDF stream coordinates (bottom-left origin).
configs={'monthly_payload':(313.6875,41.54375,630.16875,67.44375,46.95,634.16875),
         'energy_envelope':(260.015625,179.29375,579.684375,216.94375,46.95,583.684375)}
scale=1.25
marker=b'Q q /A4 gs 1 g'
sha=lambda b:hashlib.sha256(b).hexdigest()
records=[]
for name,(x0,y0,x1,y1,ax0,ax1) in configs.items():
 src=root/'inputs'/f'{name}.pdf';d=fitz.open(src);p=d[0];w,h=p.mediabox.width,p.mediabox.height
 st=p.read_contents();assert st.count(marker)==1 and len(p.get_contents())==1
 i=st.index(marker);plot=st[:i+1];legend=st[i+2:];assert legend.startswith(b'q /A4 gs 1 g') and legend.endswith(b'Q\n')
 # integer extra height for an exact pixel-aligned render comparison at integer magnification
 import math
 extra=math.ceil(5+scale*(y1-y0)+7.2)
 tx=(ax0+ax1)/2-scale*(x0+x1)/2; ty=h+5-scale*y0
 transform=f'\nq {scale:.8f} 0 0 {scale:.8f} {tx:.8f} {ty:.8f} cm\n'.encode()
 new=plot+transform+legend+b'Q\n'
 assert new.startswith(plot) and new.endswith(legend+b'Q\n')
 assert 0 < scale*x0+tx < scale*x1+tx < w and h < scale*y0+ty < scale*y1+ty < h+extra
 def rendered(page,zoom=3):
  pix=page.get_pixmap(matrix=fitz.Matrix(zoom,zoom),alpha=False);return np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width,pix.n).copy()
 old_canvas=fitz.open(src); op=old_canvas[0]; op.set_mediabox(fitz.Rect(0,0,w,h+extra)); old=rendered(op)[extra*3:,:,:]; old_canvas.close()
 # Independent reference: original plot operations with no legend, same enlarged canvas.
 ref=fitz.open(src);rp=ref[0];ref.update_stream(rp.get_contents()[0],plot+b'\n');rp.set_mediabox(fitz.Rect(0,0,w,h+extra));no_legend=rendered(rp);ref.close()
 d.update_stream(p.get_contents()[0],new);p.set_mediabox(fitz.Rect(0,0,w,h+extra));d.save(out/f'{name}.pdf',garbage=4,deflate=True,no_new_id=True);d.close()
 final=fitz.open(out/f'{name}.pdf');fp=final[0];assert fp.read_contents()==new
 im=rendered(fp);assert np.array_equal(im[extra*3:,:,:],no_legend[extra*3:,:,:]),'Plot region differs from original vector operations without legend'
 # Pixels changing within old canvas must be localized to the original legend box (including stroke/AA).
 bottom=im[extra*3:,:,:];assert bottom.shape==old.shape
 diff=np.any(bottom!=old,axis=2);ys,xs=np.where(diff);assert len(xs)>0
 pad=3;assert xs.min()>=int(x0*3)-pad and xs.max()<=math.ceil(x1*3)+pad
 assert ys.min()>=int((h-y1)*3)-pad and ys.max()<=math.ceil((h-y0)*3)+pad
 fp.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False).save(out/f'{name}.png')
 records.append({'figure':name,'source_sha256':sha(src.read_bytes()),'plot_stream_sha256':sha(plot),'legend_stream_sha256':sha(legend),'output_sha256':sha((out/f'{name}.pdf').read_bytes()),'original_size_pt':[w,h],'extra_height_pt':extra,'legend_scale':scale,'old_canvas_changed_pixels':int(diff.sum()),'all_plot_operations_preserved':True,'plot_region_equals_legend_free_reference':True,'old_canvas_differences_localized_to_old_legend':True});final.close()
(out/'legend_audit.json').write_text(json.dumps(records,indent=2)+'\n');print(json.dumps(records,indent=2))
