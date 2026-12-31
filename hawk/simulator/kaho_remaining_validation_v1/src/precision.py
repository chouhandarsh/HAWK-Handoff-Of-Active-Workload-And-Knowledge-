"""Independent Phase 3 precision supplement at development-selected counts."""
from reserve import *
def design():
    cells=read(path(3)/'development/estimates.json')
    config={}
    for i in cells:
        if i['target']!=.95:continue
        p=i['empirical_candidate']
        sizes={12,i['prediction'],i['empirical_peak']}
        if p is not None:sizes.update([p,max(0,p-1)])
        config.setdefault(i['scenario'],[]).extend((i['active'],s) for s in sorted(sizes))
    return config
def process(job):
    split,setting,seed,sets=job;file=bundle_path(3,split,setting,seed)
    w=Map(setting,seed)
    if not file.exists():
        packed(file,dict(seed=seed,setting=setting,geometry=w.digest,records=[record_run(Mission(w,a,r),'FIFO') for a,r in sets]))
    b=unpack(file)
    assert w.digest==b['geometry']
    data=[]
    for r in b['records']:
        one=verify_record(w,r)
        data.append({k:one[k] for k in ('scenario','seed','active','reserve','no_shortage','full','work_pct','immediate','requests','violations','peak_occupied','deferred','deferred_restored')})
    packed(file.with_name(str(seed)+'.metrics.zst'),data)
    return check_job(file,b)
def run():
    p=path(3);out=p/'supplement'
    lock(3,['reserve'],'evaluation',[p/'development/estimates.json',p/'development/complete.json'])
    config=design()
    frozen=json.loads(json.dumps(dict(source=sha(__file__),protocol=sha(ROOT/PHASES[3]/'SUPPLEMENT_PROTOCOL.md'),design=config,
        original=sha(p/'protocol_lock.json'))))
    if not (out/'lock.json').exists():write(out/'lock.json',dict(utc=now(),plan=frozen))
    assert read(out/'lock.json')['plan']==frozen
    jobs=[('supplement',s,3300000+2000*i+j,config[s]) for i,s in enumerate(P['settings']) for j in range(800)]
    if not (out/'complete.json').exists():batch(3,'supplement',jobs,process,5)
    from inference import pd,lower
    rows=[]
    with (out/'index.csv').open() as f:
        for item in csv.DictReader(f):
            file=out/item['job']
            assert sha(file)==item['sha256']
            rows.extend(unpack(file.with_name(file.name.split('.')[0]+'.metrics.zst')))
    csvout(out/'raw_results.csv',rows)
    df=pd.DataFrame(rows)
    ss=[]
    for x in read(p/'development/estimates.json'):
        if x['target']!=.95:continue
        g=df[(df.scenario==x['scenario'])&(df.active==x['active'])]
        for r,b in g.groupby('reserve'):
            good=b.no_shortage.sum();n=len(b);assert n==800 and b.seed.is_unique
            ss.append(dict(scenario=x['scenario'],active=x['active'],reserve=r,n=n,
                manuscript=int(r==x['prediction']),peak=int(r==x['empirical_peak']),candidate=int(r==x['empirical_candidate']),
                no_shortage=good/n,lower=lower(good,n),adjusted=lower(good,n,.05/g.reserve.nunique()),full=b.full.mean(),
                immediate=b.immediate.sum()/b.requests.sum() if b.requests.sum() else None,
                violations=b.violations.sum(),work_pct=b.work_pct.mean()))
    csvout(out/'summary.csv',ss)
if __name__=='__main__':run()
