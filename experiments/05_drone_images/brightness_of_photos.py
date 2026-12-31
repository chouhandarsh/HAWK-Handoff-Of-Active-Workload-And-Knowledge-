import sys,json,re; sys.path.insert(0,"."); from pathlib import Path; import os; HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE)); os.chdir(HERE.parents[1]/"results/05_drone_images/main"); from concurrent.futures import ProcessPoolExecutor
import numpy as np; from PIL import Image
from prepare import DIRS
def f(a):
    s,p=a; im=Image.open(p); im.draft("RGB",(240,180)); x=np.asarray(im.convert("RGB").resize((96,64)),float); y=x@[.299,.587,.114]
    return [s,Path(p).name,float(y.mean()),float(np.median(y)),float((y<50).mean()),float(y[:20].mean())]
if __name__=="__main__":
    J=[(s,str(p)) for s,d in DIRS.items() for p in sorted((Path(d)/"images").glob("*.jpg"))]
    with ProcessPoolExecutor(8) as e: r=list(e.map(f,J,chunksize=64))
    json.dump(r,open("night/lum.json","w"))
    for s in DIRS:
        q=[x for x in r if x[0]==s]; print(s,len(q),{t:(sum(x[3]<t for x in q),len({x[1].split("_")[0] for x in q if x[3]<t})) for t in (30,40,50,60,70)})
