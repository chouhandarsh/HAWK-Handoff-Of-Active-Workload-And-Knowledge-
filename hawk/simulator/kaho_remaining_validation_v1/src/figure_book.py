from campaign import *
from PIL import Image
import pymupdf
out=path(7).parent/'figures'
doc=pymupdf.open()
toc=[];index=[]
for k in range(3,8):
    original=path(k)/'figures'
    for p in sorted(original.glob('*.pdf')):
        alt=out/f'phase{k}'/p.name
        if alt.exists():p=alt
        with pymupdf.open(p) as src:
            assert len(src)==1 and not src[0].get_images() and p.with_suffix('.csv').exists()
            doc.insert_pdf(src)
        with Image.open(p.with_suffix('.png')) as png:
            assert abs(png.info['dpi'][0]-600)<1
            png.verify()
        toc.append([1,f'Phase {k}  {p.stem.replace("_"," ")}',len(doc)])
        index.append(dict(page=len(doc),phase=k,source=str(p.relative_to(out.parent)),sha256=sha(p)))
doc.set_toc(toc)
doc.save(out/'KAHO_figures.pdf',garbage=4,deflate=True)
csvout(out/'index.csv',index)
print(len(doc))
