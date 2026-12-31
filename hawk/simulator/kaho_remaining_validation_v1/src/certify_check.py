"""Recheck certificates by direct binomial tail tests instead of beta quantiles."""
from campaign import *
from collections import Counter
from scipy.stats import binom
p=path(7)
choices=read(p/'selection.json')
counts=Counter();success=Counter();bad=Counter()
with (p/'raw_results.csv').open() as f:
    for r in csv.DictReader(f):
        s,a,n=r['scenario'],r['arm'],int(r['physical'])
        assert choices[f'{s}/{a}/{n}']==int(r['initial_split'])
        assert int(r['active'])+int(r['reserve'])==int(r['initial_pool'])+int(r['initial_split'])==n
        assert int(r['tasks_done'])<=int(r['tasks_total'])
        assert int(r['full'])==int(r['tasks_done']==r['tasks_total'])
        counts[s,a,n]+=1
        success[s,a,n]+=int(r['full'])
        bad[s,a,n]+=int(r['violations'])
assert len(counts)==len(choices)==1200
mins={}
for row in csv.DictReader((p/'fleet.csv').open()):
    s,a,t=row['scenario'],row['arm'],float(row['target'])
    valid=[]
    for n in range(2,17):
        k=s,a,n
        assert counts[k]==(800 if s in params(7)['primary'] else 100)
        if not bad[k] and binom.sf(success[k]-1,counts[k],t)<=.05/75:valid.append(n)
    v=min(valid,default=None)
    assert (int(float(row['minimum'])) if row['minimum'] else None)==v
    mins[s,a,t]=v
assert len(mins)==240
for row in csv.DictReader((p/'fleet.csv').open()):
    s,a,t=row['scenario'],row['arm'],float(row['target'])
    g=mins[s,'G',t];v=mins[s,a,t]
    if g and v:assert abs(float(row['reduction'])-100*(v-g)/v)<1e-8
    else:assert not row['reduction']
print(len(mins),sum(bad.values()))
write(p/'independent_certificates.json',dict(cases=sum(counts.values()),tests=len(mins),violations=sum(bad.values()),passed=True))
