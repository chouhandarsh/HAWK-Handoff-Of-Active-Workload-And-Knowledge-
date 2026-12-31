"""Shared records, separate hash locks, atomic per-seed results and replay."""
from terrain import *
from datetime import datetime,timezone
from concurrent.futures import ProcessPoolExecutor
import platform,argparse,time,os
from importlib.metadata import version
from reconcile import audit

PHASES={3:'phase3_reserve',4:'phase4_active',5:'phase5_bargaining',6:'phase6_integrated',7:'phase7_fleet_reduction'}
def now():return datetime.now(timezone.utc).isoformat()
def path(k):
    return Path(os.environ.get('KAHO_OUTPUT',ROOT)).resolve()/PHASES[k]
def params(k):return read(ROOT/f'configs/p{k}.json')
def parser(k,additional=()):
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=('development','freeze','evaluation','replay','report',*additional))
    p.add_argument('--workers',type=int,default=4)
    p.add_argument('--out',type=Path,default=Path(os.environ.get('KAHO_OUTPUT',ROOT)))
    args=p.parse_args();os.environ['KAHO_OUTPUT']=str(args.out.resolve())
    return args
def lock_data(k,modules,extra=()):
    files=[ROOT/'EXPERIMENT_PROTOCOL.md',ROOT/'MANUSCRIPT_EQUATION_MAPPING.md',ROOT/'configs/scenarios.json',
        ROOT/f'configs/p{k}.json',P0/'configs/default.yaml',KT/'timing.csv',KT/'summary.json',
        *(ROOT/'src'/(name+'.py') for name in ('terrain','campaign','dispatch','reconcile','inference',*modules))]
    data=dict(python=platform.python_version(),dependencies={p:version(p) for p in ('numpy','orjson','zstandard','PyYAML','scipy','pandas')},
        input_sha256={str(f.relative_to(PARENT)):sha(f) for f in files},
        pilot_sha256={str(f.relative_to(path(k))):sha(f) for f in extra},phase0=evidence['source_sha256'])
    return data
def lock(k,modules,stage,extra=()):
    p=path(k)/'protocol_lock.json'
    data=lock_data(k,modules,extra)
    if stage=='freeze':
        assert not p.exists() and (path(k)/'development/complete.json').exists()
        write(p,dict(parameters=data,frozen_utc=now()))
    else:
        assert read(p)['parameters']==data,'A frozen input changed'
def batch(k,split,jobs,worker,nworkers):
    output=path(k)/split
    if split=='development':assert not (path(k)/'protocol_lock.json').exists()
    output.mkdir(parents=True,exist_ok=True)
    if (output/'complete.json').exists():raise RuntimeError('Already completed, use fresh --out')
    write(output/'seeds.json',jobs)
    t=time.perf_counter();cases=events=0;index=[]
    with ProcessPoolExecutor(max_workers=nworkers) as pool:
        for i,(name,n,ne,digest) in enumerate(pool.map(worker,jobs,chunksize=2),1):
            cases+=n;events+=ne
            index.append(dict(job=name,cases=n,events=ne,sha256=digest))
            if i%100==0 or i==len(jobs):print(split,i,'/',len(jobs),cases,'cases',round(time.perf_counter()-t,1),'s',flush=True)
    csvout(output/'index.csv',index)
    write(output/'complete.json',dict(finished=now(),jobs=len(jobs),cases=cases,events=events,workers=nworkers,wall_s=time.perf_counter()-t))
def bundle_path(k,split,setting,seed):
    return path(k)/split/'jobs'/setting/f'{seed}.json.zst'
def check_job(file,record):
    return (str(file.relative_to(file.parents[2])),len(record['records']),sum(len(r['log']) for r in record['records']),sha(file))
def record_run(mission,arm,**kw):
    m=mission.run()
    c=m.config
    return dict(arm=arm,active=c.initial_active,reserve=c.physical_fleet-c.initial_active,link=asdict(m.link),log=m.log,
         check=[m.work,m.done,m.retired,m.energy,m.requests],extra=m.extra,**kw)
def verify_record(world,r,detail=False):
    result=audit(world,r['log'],r['active'],r['reserve'],Link(**r['link']),detail)
    row=result[0] if detail else result
    expected=[row[k] for k in ['done_wu','tasks_done','retirements','energy_j','requests']]
    assert all(abs(x-y)<1e-5 for x,y in zip(expected,r['check'])),(r['check'],expected)
    row.update(seed=world.seed,scenario=world.setting,arm=r['arm'],map_id=world.digest,**r['extra'])
    return result
def collect(k,split,setting=None):
    base=path(k)/split
    assert (base/'complete.json').exists()
    with (base/'index.csv').open() as f:
        for row in csv.DictReader(f):
            p=base/row['job']
            if setting and p.parent.name!=setting:continue
            assert sha(p)==row['sha256']
            yield unpack(p)
def config_record(k):
    p=path(k)
    write(p/'configuration.json',dict(design=params(k),phase0=BASE,changes=SCENARIOS,transfer=dict(sizes=MEASURED['sizes'],median_ms=MEASURED['median_ms'])))
    return p
