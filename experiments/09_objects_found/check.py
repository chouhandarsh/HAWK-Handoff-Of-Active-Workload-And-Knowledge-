import mission as M, numpy as np, collections
for c in M.C: print(c,[round(float(M.curve(c,n)[0]),3) for n in (0,32,64,128,256,512,1000)])
w=M.F.Map("short",39900001); 
kinds=collections.Counter(k[0] for t in w.tracks.values() for k in t.keys); print(kinds, "cells area", sum(w.world.tasks[k].weight_wu for t in w.tracks.values() for k in t.keys if k[0]!="B")*5*80/4e6)
for sim in M.SIMS:
    for n in (4,8,12):
        x,l=M.simulate(w,sim,n,.5); done=collections.Counter()
        for e in x.log:
            if e["e"]=="work": done.update(w.tracks[e["g"]].keys[e["lo"]:e["end"]])
        assert max(done.values())==1 and len(done)==x.done                       # no cell counted twice
        ks=collections.Counter(e["kind"] for e in x.log if e["e"]=="assign")
        cond=M.conditions(w,w.seed,"weather"); r=M.score(x.log,w,cond,"hawk" if l.size else "cold",4,l,1)
        z=M.score(x.log,w,M.conditions(w,1,"clear"),"cold",4,l,1); y=M.score(x.log,w,M.conditions(w,1,"clear"),"cold",1,l,1)
        assert abs(r["area"]-z["area"])<1e-9 and .505*z["area"]<z["found"]<.513*z["area"] and r["found"]<.513*r["area"]
        # hand recomputation for cold: every sortie restarts at zero photos
        if not l.size:
            tot=sum(w.world.tasks[k].weight_wu for t in w.tracks.values() for k in t.keys if k[0]!="B"); s=0
            for e in x.log:
                if e["e"]=="work":
                    j=0
                    for k in w.tracks[e["g"]].keys[e["lo"]:e["end"]]:
                        if k[0]!="B": s+=w.world.tasks[k].weight_wu*float(np.interp(4*j+2,M.MS,M.CURVE[cond[e["g"]]][:,0])); j+=1
            assert abs(s/tot-r["found"])<1e-9,(s/tot,r["found"])
        print(sim,n,dict(ks),{k:(round(v,3) if v else v) for k,v in r.items() if k!="curve"})
print("checks passed")
