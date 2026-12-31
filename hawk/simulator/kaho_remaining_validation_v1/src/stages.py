from active import *
def simulate(job):
    k,split,s,seed=job
    w=Map(s,seed)
    if k==4:rr,info=trials(w)
    else:
        from policies import play
        rr,info=play(k,split,w)
    return w,dict(records=rr,info=info,seed=seed,setting=s)
def worker(job):
    k,split,s,seed=job;p=bundle_path(k,split,s,seed)
    if not p.exists():
        w,b=simulate(job);packed(p,b)
    else:w=Map(s,seed)
    b=unpack(p)
    rows=[verify_record(w,r) for r in b['records']]
    packed(p.with_suffix('.scores'),rows)
    return check_job(p,b)
def main():
    k=int(sys.argv.pop(1));args=parser(k);d=params(k);out=path(k)
    modules=['active','field','stages']+(['policies'] if k>4 else [])
    dev=args.stage=='development'
    if dev:config_record(k)
    else:lock(k,modules,args.stage,[out/'development/complete.json']+([out/'selection.json'] if k==7 else []))
    if args.stage=='freeze':return
    jobs=[(k,'development' if dev else 'evaluation',s,(d['dev_base'] if dev else d['eval_base'])+i*d['stride']+j) for i,s in enumerate(d['settings']) for j in range(d['development'] if dev else d['confirmation'] if s in d['primary'] else d.get('secondary',100))]
    if args.stage in ('development','evaluation'):
        batch(k,args.stage,jobs,worker,args.workers)
        if k==7 and dev:
            from policies import select
            select()
    elif args.stage=='replay':
        checks=[]
        for j in jobs:
            if (j[-1]-d['eval_base'])%d['stride']:continue
            w,b=simulate(j);old=unpack(bundle_path(*j))
            assert [r['log'] for r in old['records']]==[r['log'] for r in b['records']]
            checks.append(dict(seed=j[-1],matched=len(b['records'])))
        write(out/'replay.json',checks)
    else:
        from outputs import report
        report(k)
if __name__=='__main__':main()
