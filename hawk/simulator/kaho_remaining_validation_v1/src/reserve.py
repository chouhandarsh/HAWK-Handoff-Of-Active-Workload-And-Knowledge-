"""Phase 3. Estimate the manuscript equations only from high-supply development missions."""
from campaign import *
from dispatch import Mission
from statistics import mean
from math import exp,ceil
P=params(3)

def g7(mu,target):
    if not 0<target<1 or not 0<=mu<500:raise ValueError('Outside declared domain')
    term=exp(-mu);total=term;k=0
    while total<target:
        k+=1;term*=mu/k;total+=term
        if k>5000:raise ArithmeticError('Quantile not resolved')
    return k
def g8(q,p=1.,floor=0):
    if not 0<p<=1 or min(q,floor)<0:raise ValueError('Invalid readiness')
    return max(floor,ceil(q/p))
def high_quantile(x,target):
    return sorted(x)[max(0,ceil(len(x)*target)-1)]
def jobs(split):
    dev=split=='development'
    base=P['dev_base' if dev else 'eval_base']
    for i,setting in enumerate(P['settings']):
        n=P['development'] if dev else P['confirmation'] if setting in P['primary'] else P['secondary']
        for j in range(n):
            yield (split,setting,base+i*P['stride']+j,P['active'] if j<P['secondary'] else [P['primary_active']])
@lru_cache(None)
def reserves(split,setting,a):
    sizes=set(P['reserves'])
    if split=='evaluation':
        for item in read(path(3)/'development/estimates.json'):
            if item['active']==a and item['scenario']==setting:
                sizes.update([item['prediction'],item['empirical_peak']])
    return sorted(sizes)

def simulate(job):
    split,setting,seed,actives=job
    w=Map(setting,seed)
    records=[record_run(Mission(w,a,r),'FIFO') for a in actives for r in reserves(split,setting,a)]
    return w,dict(seed=seed,setting=setting,geometry=w.digest,records=records)
def worker(job):
    split,setting,seed,actives=job
    p=bundle_path(3,split,setting,seed)
    if not p.exists():
        w,b=simulate(job);packed(p,b)
    else:w=Map(setting,seed)
    b=unpack(p)
    assert w.digest==b['geometry'] and len(b['records'])==sum(len(reserves(split,setting,a)) for a in actives)
    rows=[]
    for r in b['records']:
        row,details=verify_record(w,r,True)
        rows.append(dict(metrics=row,details=details))
    packed(p.with_name(str(seed)+'.metrics.zst'),rows)
    return check_job(p,b)
def setting_rows(split,setting):
    base=path(3)/split
    with (base/'index.csv').open() as f:
        for row in csv.DictReader(f):
            p=base/row['job']
            if p.parent.name!=setting:continue
            assert sha(p)==row['sha256']
            yield from unpack(p.with_name(p.name.split('.')[0]+'.metrics.zst'))
def fit():
    estimates=[];by_seed=[]
    for setting in P['settings']:
        d=list(setting_rows('development',setting));c=make_config(setting)
        for a in P['active']:
            group=[i for i in d if i['metrics']['active']==a]
            by={}
            for i in group:
                m=i['metrics']
                by.setdefault(m['seed'],{})[m['reserve']]=m
            high=[i for i in group if i['metrics']['reserve']==max(P['reserves'])]
            durations=[y-x for i in high for x,y in i['details']['occupied']]
            lam=mean(i['metrics']['requests'] for i in high)/c.deadline_s
            tau=mean(durations) if durations else 0.
            for seed,x in by.items():
                by_seed.append(dict(scenario=setting,active=a,seed=seed,smallest_no_shortage=min((r for r,m in x.items() if m['no_shortage']),default=None)))
            for target in P['targets']:
                probs={r:mean(x[r]['no_shortage'] for x in by.values()) for r in P['reserves']}
                candidate=min((r for r,p in probs.items() if p>=target),default=None)
                q=g7(lam*tau,target)
                estimates.append(dict(scenario=setting,active=a,target=target,n=len(high),lambda_s=lam,tau_s=tau,mu=lam*tau,
                    readiness=1.,floor=0,g7=q,prediction=g8(q),empirical_peak=high_quantile([i['metrics']['peak_occupied'] for i in high],target),
                    empirical_candidate=candidate,development_success=probs.get(candidate),supply_shortages=sum(i['metrics']['any_shortage'] for i in high),
                    high_unserved=sum(i['metrics']['unserved'] for i in high)))
    csvout(path(3)/'development/per_seed.csv',by_seed)
    csvout(path(3)/'development/estimates.csv',estimates)
    write(path(3)/'development/estimates.json',estimates)
def replay():
    checks=[]
    for j in jobs('evaluation'):
        if (j[2]-P['eval_base'])%P['stride']:continue
        w,b=simulate(j);file=bundle_path(3,*j[:3])
        assert b==unpack(file)
        checks.append(dict(setting=j[1],seed=j[2],matched=len(b['records'])))
    write(path(3)/'replay.json',checks)
def main():
    args=parser(3)
    if args.stage=='development':
        config_record(3);batch(3,'development',list(jobs('development')),worker,args.workers);fit();return
    lock(3,['reserve'],args.stage,[path(3)/'development/estimates.json',path(3)/'development/complete.json'])
    if args.stage=='evaluation':batch(3,'evaluation',list(jobs('evaluation')),worker,args.workers)
    if args.stage=='replay':replay()
    if args.stage=='report':
        from reserve_report import report
        report()
if __name__=='__main__':main()
