import sys, json, hashlib, csv, argparse
from pathlib import Path
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from time import perf_counter

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'kaho_remaining_validation_v1'
sys.path[:0]=[str(OLD/'src'),str(HERE/'recovered/kaho_final_benchmark')]
from integrated import *
from auction import auction

class Consensus(Joint):
    def review(self):
        if self.now>=self.config.deadline_s:
            return Field.review(self)
        idle=self.order()
        standby=idle[len(self.queue)+1:] if any(b.end<b.hi for b in self.busy.values()) else []
        self.release.extend(standby)
        if not self.release:return
        start=perf_counter();ids=tuple(sorted(self.release));self.release.clear();offers={}
        for i in ids:
            u=self.vehicles[i]
            for j,b in self.busy.items():
                if b.end>=b.hi:continue
                leg=self.project(u,Request(b.grid,b.end,b.hi),'field')
                if leg and leg.finish<self.config.deadline_s+EPS:
                    score=.5*(leg.workload+leg.progress/max(EPS,self.config.deadline_s-self.now))/self.map.total
                    offers[i,j]=(score,leg)
        menus={i:{():0.,**{(j,):v[0] for (k,j),v in offers.items() if k==i}} for i in ids}
        routes,cost=auction(ids,menus)
        profile=tuple(routes[i][0] if routes[i] else 0 for i in ids)
        self.record('review',players=ids,actions=profile,phi=sum(menus[i][routes[i]] for i in ids),checks=0)
        for i,j in zip(ids,profile):
            u=self.vehicles[i]
            if not j:self.depart(u,'complete');continue
            b=self.busy[j];self.record('trim',self.vehicles[j],hi=b.end)
            b.hi=b.end;b.reason='complete';self.attach(u,offers[i,j][1],field=True)
        for k,v in cost.items():self.extra[k]=self.extra.get(k,0)+v
        self.extra['solve_s']=self.extra.get('solve_s',0.)+perf_counter()-start

def trial_ext(w,arm,a,n):
    link=Link(payload='light',mbps=rate(w.setting));r=n-a
    cls=Consensus if arm=='CBBA' else Joint
    start=perf_counter();plan=None;extra=dict(initial_split=a,initial_pool=r,bargained=0)
    if r>1 and a>=len(w.tracks):
        plan,stats=allocation(w,min(r-1,len(w.tracks)),'Nash',list(w.teams(a).values()),link)
        extra.update(bargained=len(plan)-a,**stats);a,r=len(plan),n-len(plan)
    m=cls(w,a,r,link=link,assignment=plan);m.policy='B5';m.extra=dict(**extra,solve_s=perf_counter()-start)
    rec=record_run(m,arm);row=verify_record(w,rec)
    return rec,row

def job(j):
    split,seed=j;p=HERE/'runs'/split/f'{seed}.json.zst'
    if p.exists():
        b=unpack(p);assert b['seed']==seed
        return seed
    w=Map('short',seed);records=[];rows=[]
    sel=read(HERE/'selection.json') if split=='evaluation' else None
    for n in range(2,17):
        for arm in ('greedy','CBBA'):
            for a in (range(1,n+1) if sel is None else [sel[f'{arm}/{n}']]):
                rec,row=trial_ext(w,arm,a,n);records.append(rec);rows.append(row)
    packed(p,dict(seed=seed,records=records,rows=rows));return seed

def main():
    ap=argparse.ArgumentParser();ap.add_argument('stage',choices=['development','select','evaluation']);ap.add_argument('--workers',type=int,default=7);args=ap.parse_args()
    inputs=[HERE/'fleet.py',HERE/'FROZEN_PROTOCOL.md',HERE/'recovered/kaho_final_benchmark/auction.py',OLD/'phase7_fleet_reduction/protocol_lock.json']
    dig={str(p):sha(p) for p in inputs};lock=HERE/'design_lock.json'
    if lock.exists():assert read(lock)==dig
    else:write(lock,dig)
    dev=[j[-1] for j in read(OLD/'phase7_fleet_reduction/development/seeds.json') if j[2]=='short']
    ev=[j[-1] for j in read(OLD/'phase7_fleet_reduction/evaluation/seeds.json') if j[2]=='short']
    assert len(dev)==6 and len(ev)==800 and not set(dev)&set(ev)
    if args.stage=='select':
        groups=defaultdict(list)
        for s in dev:
            for r in unpack(HERE/'runs/development'/f'{s}.json.zst')['rows']:
                groups[r['arm'],r['physical'],r['initial_split']].append(r)
        best={}
        for (arm,n,a),rows in groups.items():
            assert len(rows)==6
            val=(sum(x['full'] and not x['violations'] for x in rows),fsum(x['work_pct'] for x in rows),-fsum(x['energy_j'] for x in rows),-a)
            key=f'{arm}/{n}';best[key]=max(best.get(key,(-1,)),val)
        target=HERE/'selection.json';assert not target.exists();write(target,{k:-v[-1] for k,v in best.items()});write(HERE/'selection_lock.json',{'sha256':sha(target),'design':sha(lock)});return
    if args.stage=='evaluation':
        assert read(HERE/'selection_lock.json')=={'sha256':sha(HERE/'selection.json'),'design':sha(lock)}
    seeds=dev if args.stage=='development' else ev
    with ProcessPoolExecutor(args.workers) as pool:
        for i,_ in enumerate(pool.map(job,[(args.stage,s) for s in seeds],chunksize=2),1):
            if i%100==0 or i==len(seeds):print(args.stage,i,'/',len(seeds),flush=True)
    write(HERE/f'{args.stage}_complete.json',{'seeds':seeds,'count':len(seeds)})
if __name__=='__main__':main()
