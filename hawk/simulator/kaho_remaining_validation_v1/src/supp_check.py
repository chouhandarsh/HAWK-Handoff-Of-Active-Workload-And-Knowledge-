from campaign import *
from collections import defaultdict
from math import isclose
p=path(3)/'supplement'
groups=defaultdict(lambda:[0]*7)
with (p/'raw_results.csv').open() as f:
 for x in csv.DictReader(f):
    v=groups[x['scenario'],x['active'],x['reserve']]
    for i,val in enumerate([1]+[float(x[h]) for h in ('no_shortage','full','immediate','requests','violations','work_pct')]):v[i]+=val
n=sum(v[0] for v in groups.values())
assert n==read(p/'complete.json')['cases']
count=len(groups)
with (p/'summary.csv').open() as f:
 for x in csv.DictReader(f):
    m,b,c,d,e,h,j=groups.pop((x['scenario'],x['active'],x['reserve']))
    for key,val in zip(('n','no_shortage','full','immediate','violations','work_pct'),(m,b/m,c/m,d/e if e else None,h,j/m)):
        if val is not None:assert isclose(val,float(x[key]),abs_tol=1e-9)
assert not groups
print(n,count)
write(p/'aggregate_verification.json',dict(cases=n,groups=count,passed=True))
