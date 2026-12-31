import json, numpy as np
from pathlib import Path
import os, orjson, zstandard; REPO=Path(__file__).resolve().parents[2]; os.chdir(REPO/'results/09_objects_found/real_size_check')
SURVEY={}
for x in orjson.loads(zstandard.ZstdDecompressor().decompress((REPO/'results/10_survey_methods/rows_final.zst').read_bytes())): SURVEY.setdefault((x['setting'],x['seed']),[]).append(x); rng=np.random.default_rng(20261231)
def ci(x): b=x[rng.integers(0,len(x),(10000,len(x)))].mean(1); return f"{x.mean():+.2f} [{np.quantile(b,.025):+.2f}, {np.quantile(b,.975):+.2f}]"
for name,st in(('f_conf','short'),('f_short','short'),('f_long','default')):
    r=json.load(open(name+'.json')); seeds=sorted({x[1] for x in r}); arms=list(dict.fromkeys(x[3] for x in r)); ix={s:i for i,s in enumerate(seeds)}
    P={a:np.zeros((len(seeds),11)) for a in arms}
    for _,s,n,a,f in r: P[a][ix[s],n-4]=f*100
    if name!='f_conf':
        for k in('DARP','CBBA','Static'): P[k]=np.zeros((len(seeds),11))
        for s in seeds:
            for x in SURVEY[st,s]:
                if x['arm'] in('DARP','CBBA','Static'): P[x['arm']][ix[s],x['fleet']-4]=x['found']*100
    print('\n##',name,len(seeds),'maps'); 
    for a in P: print(f"  {a:22s} {P[a].mean():.2f}")
    new=P['SHARE_FROZEN|real']; print('  final HAWK minus published HAWK', ci((new-P['OLD|orig']).mean(1)))
    print('  size effect alone (old rule)', ci((P['OLD|real']-P['OLD|orig']).mean(1)))
    for k in('COLD','DARP','CBBA','Static'):
        if k in P: print('  final HAWK minus',k,ci((new-P[k]).mean(1)),f"relative {100*(new.mean()/P[k].mean()-1):+.1f}%")
    if 'DARP+handoff|real' in P: print('  final HAWK minus DARP+handoff(real)',ci((new-P['DARP+handoff|real']).mean(1))); print('  DARP+handoff(real) minus DARP',ci((P['DARP+handoff|real']-P['DARP']).mean(1)))
