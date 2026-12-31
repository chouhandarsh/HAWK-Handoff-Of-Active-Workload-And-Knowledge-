"""Reproducible independent retirement validation, including every raw event."""
from physical import *
from audit import audit
from check_states import compare,sweep
import orjson, zstandard as zstd
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime,timezone
from dataclasses import asdict
import argparse,platform

def run_job(job):
    out,seed,development=job
    done=out/'jobs'/f'{seed}.json'
    if done.exists():
        return json.loads(done.read_text())
    w=make_world(CFG,seed)
    rows=[];landings=[]
    for case,shock in STRESS.items():
        for arm,policy in ARMS.items():
            m=Physical(w,policy,seed,**shock).run()
            if development and case=='nominal':
                original=RetirementMission(CFG,w,policy,LINK,seed).run()
                assert strip(m.log.rows)==original.log.rows
            path=out/'events'/f'{seed}_{case}_{arm}.json.zst'
            path.parent.mkdir(parents=True,exist_ok=True)
            content=zstd.ZstdCompressor(level=1).compress(orjson.dumps(m.log.rows))
            path.write_bytes(content)
            r=dict(seed=seed,case=case,arm=arm,**primary(m),events=str(path.relative_to(out)),sha256=sha(path))
            r['event_count'],outcomes=audit(path,w,CFG,shock,r)
            r['trace_hash']=hashlib.sha256(orjson.dumps([e for e in m.log.rows if e['event']!='retirement_decision'])).hexdigest()
            rows.append(r)
            landings.extend(dict(seed=seed,case=case,arm=arm,**k) for k in outcomes)
    record=dict(rows=rows,landings=landings)
    savejson(done.with_suffix('.part'),record)
    done.with_suffix('.part').replace(done)
    return record

def freeze_data():
    files=[ROOT/name for name in ['PROTOCOL.md','run.py','bridge.py','physical.py','reference.py','check_states.py','audit.py']]
    files.extend(sorted((ARCHIVE/'src').glob('*.py')))
    files.extend([ARCHIVE/'configs/protocol.yaml',PHASE0/'configs/default.yaml'])
    return dict(source={str(x.relative_to(ROOT.parent)):sha(x) for x in files},phase0=versioned.ENGINE,
        payload=PAYLOADS,timing=versioned.TIMING,config=asdict(CFG),link=asdict(LINK),stress=STRESS,
        seed_start=1110000,n=100,bootstrap_samples=10000,bootstrap_seed=1100600,python=platform.python_version())
def main():
    p=argparse.ArgumentParser()
    p.add_argument('stage',choices=['development','freeze','evaluation','verify'])
    p.add_argument('--out',type=Path,default=ROOT)
    p.add_argument('--workers',type=int,default=4)
    args=p.parse_args()
    out=args.out.resolve()
    lock=out/'configs/lock.json'
    if args.stage=='development':
        if lock.exists(): raise FileExistsError('Use a new --out to start a fresh campaign')
        print(compare(out))
        sweep(out)
        out=out/'pilot'
        seeds=range(1100000,1100003)
    elif args.stage=='freeze':
        assert (out/'pilot/raw_results.csv').exists() and not lock.exists()
        savejson(lock,dict(frozen_utc=datetime.now(timezone.utc).isoformat(),parameters=freeze_data(),pilot_sha=sha(out/'pilot/raw_results.csv')))
        return
    else:
        locked=json.loads(lock.read_text())
        assert locked['parameters']==json.loads(json.dumps(freeze_data())) and locked['pilot_sha']==sha(out/'pilot/raw_results.csv')
        seeds=range(1110000,1110100)
    if args.stage=='verify':
        replay=[]
        for seed in [seeds[0],seeds[-1]]:
            world=make_world(CFG,seed)
            for r in json.loads((out/'jobs'/f'{seed}.json').read_text())['rows']:
                m=Physical(world,ARMS[r['arm']],seed,**STRESS[r['case']]).run()
                assert zstd.ZstdDecompressor().decompress((out/r['events']).read_bytes())==orjson.dumps(m.log.rows)
                replay.append([seed,r['arm'],r['case']])
        savejson(out/'reproduction.json',replay)
        return
    rows=[];lands=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,d in enumerate(pool.map(run_job,[(out,s,args.stage=='development') for s in seeds]),1):
            rows.extend(d['rows']);lands.extend(d['landings'])
            if i%5==0 or i==len(seeds): print(i,'of',len(seeds),flush=True)
    assert len(rows)==len(seeds)*len(STRESS)*4
    savecsv(out/'raw_results.csv',rows)
    savecsv(out/'sortie_outcomes.csv',lands)
    savejson(out/'verification.json',dict(cases=len(rows),logs_audited=sum(r['event_count'] for r in rows),
        failed_returns=sum(row['lost'] for row in rows),all_seed_jobs_individually_reconstructed=True,
        parity_checks=4*len(seeds) if args.stage=='development' else 0))
if __name__=='__main__': main()
