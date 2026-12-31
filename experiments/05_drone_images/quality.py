"""Share of labelled objects found and false alarms per image at a fixed score threshold (0.5), IoU 0.5, same class. CPU only."""
import json,sys; from pathlib import Path; import os; HERE=Path(__file__).resolve().parent; sys.path.insert(0,str(HERE)); os.chdir(HERE.parents[1]/"results/05_drone_images/main"); from concurrent.futures import ProcessPoolExecutor; import numpy as np
R=Path("raw"); C=json.load(open("frozen/images.json")); G=json.load(open("frozen/annotations.json")); IDS=[r["id"] for r in C["confirm_panel"]]; S=set(IDS); gt={}
for a in G["annotations"]:
    if a["image_id"] in S: gt.setdefault((a["image_id"],a["category_id"]),[]).append((a["bbox"],a["iscrowd"]))
CAT=[c["id"] for c in G["categories"]]; TOT=sum(1 for v in gt.values() for _,c in v if not c)
def iou(d,g,crowd):
    d,g=np.array(d,float),np.array(g,float); w=np.minimum(d[:,None,0]+d[:,None,2],g[None,:,0]+g[None,:,2])-np.maximum(d[:,None,0],g[None,:,0]); h=np.minimum(d[:,None,1]+d[:,None,3],g[None,:,1]+g[None,:,3])-np.maximum(d[:,None,1],g[None,:,1]); i=np.clip(w,0,None)*np.clip(h,0,None); a=(d[:,2]*d[:,3])[:,None]; return i/np.where(crowd[None,:],a,a+(g[:,2]*g[:,3])[None]-i)
def f(p,ts=(.3,.5,.7)):
    D={}
    for x in json.load(open(p)):
        if x["score"]>=min(ts) and x["category_id"] in CAT: D.setdefault((x["image_id"],x["category_id"]),[]).append((x["score"],x["bbox"]))
    o={}
    for t in ts:
        tp=fp=0
        for k,v in D.items():
            v=sorted((z for z in v if z[0]>=t),key=lambda z:-z[0])
            if not v: continue
            g=gt.get(k,[])
            if not g: fp+=len(v); continue
            c=np.array([bool(z[1]) for z in g]); m=iou([z[1] for z in v],[z[0] for z in g],c); used=set()
            for r in m:
                j=max((j for j in range(len(g)) if not c[j] and j not in used and r[j]>=.5),key=lambda j:r[j],default=None)
                if j is not None: used.add(j); tp+=1
                elif not any(r[j]>=.5 for j in range(len(g)) if c[j]): fp+=1
        o[str(t)]=[tp/TOT,fp/len(IDS)]
    return o
if __name__=="__main__":
    J={}
    for c in ("clean","fog_3","contrast_3","frost_3"):
        for s in (1729,2718,31415):
            for ph in ("confirm","recovery","handoff"):
                d=R/f"maturity/{ph}/{c}/published/{s}"
                if (d/"complete.json").exists():
                    for p in sorted(d.glob("*_target.json")): J[f"{ph}|{c}|{s}|{int(p.name[:4])}"]=str(p)
            for a in ("clean","fog_3","contrast_3","frost_3"):
                p=R/f"ab/{s}/{a}_on_{c}.json"
                if p.exists(): J[f"ab|{a}|{c}|{s}"]=str(p)
    with ProcessPoolExecutor(6) as e: r=dict(zip(J,e.map(f,J.values())))
    json.dump(dict(objects=TOT,images=len(IDS),q=r),open("quality/quality.json","w"))
