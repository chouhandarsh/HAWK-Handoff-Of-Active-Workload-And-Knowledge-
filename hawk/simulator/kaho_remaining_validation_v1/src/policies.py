from active import *
from itertools import product
from math import prod

def feasible(caps,b):
    if not caps:yield ();return
    for v in range(min(b,caps[0])+1):
        for tail in feasible(caps[1:],b-v):yield (v,*tail)
def bargain(U,b,d=None,weights=None):
    d=d or [v[0] for v in U];weights=weights or [1]*len(U)
    options=[]
    for r in feasible([len(v)-1 for v in U],b):
        gains=[v[i]-x for v,i,x in zip(U,r,d)]
        if min(gains)<0:continue
        options.append((prod(x**w for x,w in zip(gains,weights)),sum(gains),-sum(r),r))
    return max(options) if options else None
def allocation(w,b,method,base=None,link=Link()):
    base=base or [1]*len(w.tracks)
    grid=list(w.tracks.values());W=[t.total for t in grid]
    U=[];Q=[];areas=[]
    for t,n in zip(grid,base):
        x,y,X,Y=t.g.bounds;areas.append((X-x)*(Y-y))
        values=[];q=[]
        for extra in range(b+1):
            cuts=t.cut(n+extra)
            legs=[t.plan(i,j,0,w.c.base_m,w.c.capacity_j,link.energy(w.c)) for i,j in zip(cuts,cuts[1:])]
            if not all(legs):break
            gain=sum(l.workload for l in legs)
            values.append((gain/t.total+int(gain>=t.total-EPS)+sum(l.progress for l in legs)/w.c.deadline_s/t.total)/3)
            q.append(gain)
        U.append([v-values[0] for v in values]);Q.append(q)
    opt=bargain(U,b)
    r=[0]*len(grid)
    if method=='Nash':r=list(opt[-1])
    elif method=='Oracle':
        r=list(max(feasible([len(q)-1 for q in Q],b),key=lambda x:(sum(q[i] for i,q in zip(x,Q)),-sum(x))))
    else:
        for _ in range(b):
            def key(i):
                j=r[i]
                if method=='Max':return W[i]-Q[i][j]
                if method=='Greedy':return Q[i][j+1]-Q[i][j]
                return {'Area':areas[i],'Equal':1,'Work':W[i]}[method]/(j+1)
            legal=[i for i,q in enumerate(Q) if r[i]+1<len(q)]
            if not legal:break
            i=max(legal,key=key)
            if key(i)<=EPS:break
            r[i]+=1
    vals=[v[i] for v,i in zip(U,r)]
    obj=prod(vals) if min(vals)>=0 else None
    assert sum(r)<=b
    if method=='Nash':
        assert abs(obj-opt[0])<1e-10 and min(vals)>=0
        assert all(prod(u[i] for u,i in zip(U,x))<=obj+1e-12 for x in product(*[range(len(u)) for u in U]) if sum(x)<=b and all(u[i]>=0 for u,i in zip(U,x)))
    plan=[]
    for t,n,v in zip(grid,base,r):
        cuts=t.cut(n+v)
        plan.extend((t.g.id,i,j) for i,j in zip(cuts,cuts[1:]))
    return plan,dict(allocation='|'.join(map(str,r)),objective=obj,optimal_product=opt[0],ir=int(min(vals)>=0),extras=b,zero_product=int(opt[0]==0))
def play(k,split,w):
    if k==5:
        records=[]
        for b in params(5)['extras']:
            for method in ['Equal','Area','Work','Max','Greedy','Nash','Oracle']:
                start=perf_counter();plan,stats=allocation(w,b,method)
                elapsed=perf_counter()-start
                n=len(w.tracks)+b
                m=Mission(w,len(plan),n+2-len(plan),assignment=plan)
                m.extra=dict(**stats,solve_s=elapsed)
                records.append(record_run(m,method))
        return records,[]
    return integrated(k,split,w)

def integrated(k,split,w):
    from integrated import run
    return run(k,split,w)
def select():
    from integrated import choose
    choose()
