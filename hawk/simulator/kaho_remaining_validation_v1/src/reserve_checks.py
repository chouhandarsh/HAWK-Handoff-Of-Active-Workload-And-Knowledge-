"""Secondary evidence for first-wave clustering and non-monotonic outcomes."""
from reserve import *
from itertools import combinations
import numpy as np

def main():
    out=path(3)
    cross=[];reveals=[];wave=[]
    for setting in P['settings']:
        groups={}
        for row in setting_rows('evaluation',setting):
            m=row['metrics'];d=row['details']
            a=m['active'];r=m['reserve']
            if r==12:
                init={u:t for u,s,t in d['retired'] if s==1 and u<=a}
                wave.append(dict(scenario=setting,active=a,seed=m['seed'],**{'u'+str(i):init.get(i) for i in range(1,9)}))
            if r<13:groups.setdefault((a,m['seed']),{})[r]=m
        for (a,seed),ms in groups.items():
            for r in range(12):
                l=ms[r];h=ms[r+1]
                if h['work_pct']<l['work_pct']-1e-8 or h['no_shortage']<l['no_shortage']:
                    reveals.append(dict(scenario=setting,seed=seed,active=a,r=r,work_before=l['work_pct'],work_after=h['work_pct'],
                        immediate_before=l['immediate'],immediate_after=h['immediate'],requests_before=l['requests'],requests_after=h['requests'],
                        shortage_before=l['shortage_episodes'],shortage_after=h['shortage_episodes']))
        for a in P['active']:
            sub=[v for v in wave if v['scenario']==setting and v['active']==a]
            for i,j in combinations(range(1,a+1),2):
                valid=[(v['u'+str(i)],v['u'+str(j)]) for v in sub if v['u'+str(i)] is not None and v['u'+str(j)] is not None]
                if len(valid)<2:continue
                x,y=np.array(valid).T
                corr=float(np.corrcoef(x,y)[0,1]) if x.std()>1e-8 and y.std()>1e-8 else None
                cross.append(dict(scenario=setting,active=a,u1=i,u2=j,paired=len(x),pearson=corr,
                    within_60s=np.mean(abs(x-y)<60),shifted_60s=np.mean(abs(x-np.roll(y,1))<60)))
    csvout(out/'first_wave_times.csv',wave)
    csvout(out/'first_wave_correlations.csv',cross)
    csvout(out/'reversals.csv',reveals)
    # Re-aggregate independently with the CSV module and compare all reported group means.
    totals={};fallback=[]
    with (out/'raw_results.csv').open() as f:
        for x in csv.DictReader(f):
            if int(x['handoff_misses']):
                file=bundle_path(3,'evaluation',x['scenario'],int(x['seed']))
                record=next(i for i in unpack(file)['records'] if i['active']==int(x['active']) and i['reserve']==int(x['reserve']))
                for r in record['log']:
                    if r['e']=='own_fallback':fallback.append(dict(scenario=x['scenario'],seed=x['seed'],active=x['active'],reserve=x['reserve'],**r))
            key=(x['scenario'],x['active'],x['reserve'])
            acc=totals.setdefault(key,[0]*7)
            for j,value in enumerate([1,*[float(x[h]) for h in ['full','work_pct','no_shortage','energy_j','violations','requests']]]):
                acc[j]+=value
    with (out/'summary.csv').open() as f:
        for q in csv.DictReader(f):
            acc=totals.pop((q['scenario'],q['active'],q['reserve']))
            assert acc[0]==int(q['n'])
            for j,h in enumerate(['full','work_pct','no_shortage','energy_j','violations','requests'],1):
                assert abs(acc[j]/acc[0]-float(q[h]))<1e-6
    assert not totals
    if fallback:csvout(out/'fallback_events.csv',fallback)
    write(out/'verification.json',dict(reconciled=read(out/'evaluation/complete.json'),aggregate_checks=['full','work_pct','no_shortage','energy_j','violations','requests'],
        exact_replays=sum(r['matched'] for r in read(out/'replay.json')),reversals=len(reveals)))
if __name__=='__main__':main()
