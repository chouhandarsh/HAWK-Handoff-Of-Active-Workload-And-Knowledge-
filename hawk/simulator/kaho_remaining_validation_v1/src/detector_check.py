from campaign import *
import numpy as np
p=path(6)/'detector';table=[]
for task,archive in [('07_transfer','knowledge_transfer'),('08_stream','replacement')]:
    for file in (p/task).glob('*.npz'):
        with np.load(file) as a,np.load(PARENT/'results'/archive/file.name) as b:
            assert set(a.files)==set(b.files)
            table.append(dict(task=task,file=file.name,tiles=len(a.files),equal=sum(np.array_equal(a[n],b[n]) for n in a.files)))
csvout(p/'replay.csv',table)
print(len(table),sum(r['tiles'] for r in table),sum(r['equal'] for r in table))
x=[read(f)['donor_after'] for f in (p/'07_transfer').glob('checks*.json')]
assert len(x)==3 and all(v['equal_tiles']==v['tiles'] for v in x)
print(sum(v['detections'] for v in x),read(p/'08_stream/summary.json')['updates'])
for name in ['07_transfer/results','08_stream/means']:
    data=list(csv.DictReader((p/(name+'.csv')).open()))
    for model in sorted({r.get('model',r.get('arm')) for r in data}):
        sub=[r for r in data if r.get('model',r.get('arm'))==model and r.get('window','pooled')=='pooled']
        print(model,*[sum(float(r[m]) for r in sub)*100/len(sub) for m in ['map50','map50_95']])
