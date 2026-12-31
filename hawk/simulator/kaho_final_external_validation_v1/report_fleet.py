import csv,sys,json
from pathlib import Path
from collections import defaultdict
import numpy as np
from scipy.stats import beta,binom
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from fleet import HERE,OLD,unpack,read,write,sha,Map,verify_record,trial_ext

rows=[]
for seed in read(HERE/'evaluation_complete.json')['seeds']:
    b=unpack(HERE/'runs/evaluation'/f'{seed}.json.zst');w=Map('short',seed)
    assert len(b['records'])==30
    for rec,saved in zip(b['records'],b['rows']):
        actual=verify_record(w,rec)
        for k in ('work_pct','full','energy_j','violations','physical','tasks_done'):
            assert abs(actual[k]-saved[k])<1e-7
        rows.append(saved)
with (OLD/'phase7_fleet_reduction/raw_results.csv').open(newline='') as f:
    for r in csv.DictReader(f):
        if r['scenario']=='short' and r['arm'] in ('A','Max','E','F','G'):
            rows.append({k:(float(v) if k in ('seed','physical','work_pct','full','violations','energy_j') else v) for k,v in r.items()})
assert len(rows)==800*15*7
with (HERE/'raw_results.csv').open('w',newline='') as f:
    fields=['seed','arm','physical','initial_split','work_pct','full','violations','energy_j']
    out=csv.DictWriter(f,fields);out.writeheader();out.writerows({k:r[k] for k in fields} for r in rows)
groups=defaultdict(list)
for r in rows:groups[r['arm'],int(r['physical'])].append(r)
summ=[]
for (arm,n),g in sorted(groups.items()):
    assert len(g)==800 and len({int(r['seed']) for r in g})==800
    x=sum(int(r['full']) for r in g);bad=sum(int(r['violations']) for r in g)
    lcb=lambda a:float(beta.ppf(a,x,801-x)) if x else 0.
    q=dict(arm=arm,physical=n,success=x,n=800,work_pct=np.mean([float(r['work_pct']) for r in g]),violations=bad,lcb105=lcb(.05/105),lcb75=lcb(.05/75),certified=int(not bad and lcb(.05/105)>=.95))
    assert bool(q['certified'])==bool(not bad and binom.sf(x-1,800,.95)<=.05/105)
    summ.append(q)
with (HERE/'summary.csv').open('w',newline='') as f:
    out=csv.DictWriter(f,summ[0]);out.writeheader();out.writerows(summ)
draw=np.random.default_rng(94021).integers(0,800,size=(10000,800),dtype=np.int16)
pairs=[]
for n in range(2,17):
    baseline=sorted(groups['G',n],key=lambda r:int(r['seed']))
    for arm in ('CBBA','greedy'):
        other=sorted(groups[arm,n],key=lambda r:int(r['seed']))
        assert [r['seed'] for r in baseline]==[r['seed'] for r in other]
        for metric in ('work_pct','full'):
            diff=np.array([float(a[metric])-float(b[metric]) for a,b in zip(other,baseline)])*(100 if metric=='full' else 1)
            means=np.concatenate([diff[x].mean(axis=1) for x in np.array_split(draw,20)])
            pairs.append(dict(physical=n,left=arm,right='G',metric=metric,difference=diff.mean(),lo=np.quantile(means,.025),hi=np.quantile(means,.975)))
with (HERE/'paired_comparisons.csv').open('w',newline='') as f:
    out=csv.DictWriter(f,pairs[0]);out.writeheader();out.writerows(pairs)
plt.rcParams.update({'font.family':'serif','font.size':8,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(3.5,2.8),layout='constrained')
for marker,arm in zip(['o','s','^','D','v'],['A','F','G','greedy','CBBA']):
    g=[x for x in summ if x['arm']==arm];ax.plot([x['physical'] for x in g],[x['success']/800 for x in g],marker=marker,markersize=3,label=arm)
ax.axhline(.95,color='black',ls='--',lw=.7);ax.set(xlabel='Physical UAVs',ylabel='Mission completion probability',ylim=(-.02,1.04));ax.legend(ncol=2,fontsize=7)
fig.savefig(HERE/'fleet_reliability.pdf');fig.savefig(HERE/'fleet_reliability.png',dpi=600);plt.close(fig)
results={a:next((x['physical'] for x in summ if x['arm']==a and x['certified']),None) for a in ['A','Max','E','F','G','greedy','CBBA']}
write(HERE/'verification.json',dict(rows=len(rows),independently_reconciled=24000,certificates=105,violations=sum(x['violations'] for x in summ),minima=results,raw_sha256=sha(HERE/'raw_results.csv')))
print(json.dumps(results))
with (HERE/'RESULTS.md').open('w') as f:
    f.write('# Short-deadline fleet comparison\n\n')
    f.write('800 independent matched maps per fleet and policy. The adjusted one-sided alpha is 0.05/105 across seven policies and 15 sizes. The experiment uses nominal energy and modeled checkpoint transfers.\n\n')
    f.write('| Policy | Smallest certified physical fleet |\n|---|---:|\n')
    for a,n in results.items():f.write(f'| {a} | {n if n is not None else "Unresolved through 16"} |\n')
    f.write('\nSee summary.csv for all success counts and both multiplicity bounds. See paired_comparisons.csv for 10,000-resample intervals. Each new event record was independently reconciled. The adapted auction uses one unfinished suffix per action, with perfect shared state and no simulated communication or computation delays. This is distinct from the recovered cell-based Phase 2C benchmark.\n')
    f.write('\n'+(HERE/'REPORT_NOTES.md').read_text(encoding='utf8'))
