"""Call the archived decision engine, including its projected-energy branch."""
from bridge import *
from reference import reference
from types import SimpleNamespace as NS
from dataclasses import replace
from math import dist
import random
from routes import Operation
from battery import EPS, return_cost
from preservation import budget, retirement_j, retirement_pct
from policies import Policy

def inputs(c,link,payload,point,endpoint,energy,duration,mode,fixed,**kw):
    return dict(energy=energy, capacity=c.capacity_j, safety=c.safe_j, point=point,
        endpoint=endpoint, base=c.base_m, travel_w=c.power_w['travel'], speed=c.travel_speed_mps,
        size=payload['bytes'], rate=link.bandwidth_mbps*1_000_000, serialization_s=payload['serialization_s']*link.serialization_scale,
        hover_w=c.power_w['hover'],radio_w=link.inclusive_upload_w,delay=link.setup_latency_s,
        next_s=duration,power=c.power_w[mode],fixed=fixed,**kw)

def probe(c,link,payload,pt,end,j,dt,mode,fixed,version=1,final=False,cached=False,admitted=True):
    # Minimal real advance fixture. Stub only actuation and logging after a decision.
    m=RetirementMission.__new__(RetirementMission)
    m.config,m.link,m.policy,m.now=c,link,Policy('probe',fixed,'light'),0.
    m.admission={(1,1):None if admitted else 'first_checkpoint_unaffordable'}
    m.versions={(1,1):version}
    m.bs_cache={(1,1,version)} if cached else set()
    m.transfer=b=budget(payload,link,c.power_w['hover'])
    u=NS(id=1,sortie=1,pack=NS(joules=j),point=pt,grid=1,route_cursor=0)
    op=Operation('scan' if mode=='survey' else 'observation',pt,end,dt,mode,'task' if mode=='hover' else None)
    m.positions={1:NS(holder=1,cursor=0,done=False,route=(op,),remaining_tasks=1 if final else 2)}
    decisions=[]
    m.start=lambda *_:decisions.append(False)
    m.depart=lambda _,__,reason:decisions.append(reason=='battery')
    m.record=lambda *a,**k:None
    m.advance(u)
    assert len(decisions)==1
    v=version+int(bool(op.task))
    r=return_cost(pt,c)
    now=retirement_j(r,m.preservation_j(u,version),c.safe_j)
    after=retirement_j(return_cost(end,c),0. if (final and op.task) else m.preservation_j(u,v,True),c.safe_j)
    return dict(wire_s=b.wire_s,serialize_j=b.serialize_j,tx_j=b.wire_s*link.inclusive_upload_w,
        preservation_j=b.total_j,return_j=r,reserve_j=c.safe_j,now_j=now,next_j=after,
        percentage=retirement_pct(now,c.capacity_j),stop=decisions[0])

def compare(out,n=12000):
    rng=random.Random(1100301)
    rows=[]
    c=CFG
    for i in range(n+36):
        fixed=rng.choice([None,.20,.25,.30])
        pt=tuple(rng.uniform(0,2000) for _ in range(2))
        mode=rng.choice(['survey','hover'])
        end=tuple(rng.uniform(max(0,x-75),min(2000,x+75)) for x in pt) if mode=='survey' else pt
        dt=dist(pt,end)/5 if mode=='survey' else rng.uniform(.01,40)
        link=replace(LINK,bandwidth_mbps=10**rng.uniform(-1.5,1.5),setup_latency_s=rng.choice([0.,.25]))
        payload=dict(bytes=rng.choice([137825,44872481,rng.randint(1,50000000)]),
                     serialization_s=rng.choice([0.,.00210975,.20773945]))
        version=rng.choice([0,1,2,3])
        cached=rng.random()<.1 and bool(version)
        final=rng.random()<.15 and mode=='hover'
        j=rng.uniform(c.safe_j+dist(pt,c.base_m)*18,c.capacity_j)
        case='random'
        if i>=n:
            idx=i-n
            fixed=None
            link=replace(LINK,bandwidth_mbps=[.5,10.,20.][idx%3])
            payload=PAYLOADS['light']
            version=1
            cached=final=False
            mode='hover'
            dt=5.
            case=['now','next','base','max_distance','infeasible','cached'][idx//6]
            delta=[-.001,0.,.001][idx%3]
            d=500.
            if case=='max_distance':
                d=(c.capacity_j-c.safe_j-budget(payload,link,150).total_j)/18.
            if case=='infeasible':
                link=replace(link,bandwidth_mbps=.1)
                payload=PAYLOADS['full']
            if case=='base': d=0.
            if case=='cached': cached=True
            pt=end=(1000.+d,1000.)
            if case in ('now','base','max_distance'):
                # A zero-time capture boundary isolates current from next-operation triggering.
                dt=0.
            j=min(c.capacity_j,c.safe_j+d*18+budget(payload,link,150).total_j+dt*150+delta)
            if idx%6>=3: fixed=.2
        admitted=link.availability and budget(payload,link,c.power_w['hover']).total_j <= c.capacity_j-c.safe_j
        if case=='infeasible' and idx%6<3: admitted=True # sudden rate loss after admission
        before=bool(admitted and version and not cached)
        after=bool(admitted and not final and (mode=='hover' or (version and not cached)))
        data=inputs(c,link,payload,pt,end,j,dt,mode,fixed,current_due=before,next_due=after)
        a=reference(**data)
        b=probe(c,link,payload,pt,end,j,dt,mode,fixed,version,final,cached,admitted)
        residuals={k+'_residual':b[k]-a[k] for k in a if k!='stop'}
        fail=a['stop']!=b['stop'] or any(abs(v)>1e-7 for v in residuals.values())
        rows.append(dict(id=i,case=case,**data,version=version,cached=cached,final=final,admitted=admitted,
            **a,observed_stop=b['stop'],mismatch=int(a['stop']!=b['stop']),**residuals,failed=int(fail)))
    savecsv(out/'analytical_states.csv',rows)
    bad=[r for r in rows if r['failed']]
    savecsv(out/'analytical_failures.csv',bad,list(rows[0]))
    summary=dict(randomized=n,boundary=len(rows)-n,failures=len(bad),decision_mismatches=sum(r['mismatch'] for r in rows),
        max_absolute_residual={k:max(abs(r[k]) for r in rows) for k in residuals})
    savejson(out/'analytical.json',summary)
    return summary

def sweep(out):
    rows=[]
    for name,p in PAYLOADS.items():
        for d in range(0,2001,50):
            for rate in [.5,1.,5.,10.,20.]:
                point=(1000.+d,1000.)
                a=reference(**inputs(CFG,replace(LINK,bandwidth_mbps=rate),p,point,point,270000.,0.,'survey',None))
                rows.append(dict(payload=name,distance_m=d,rate_mbps=rate,**a,
                    nominal_20=20,nominal_25=25,nominal_30=30))
    savecsv(out/'thresholds.csv',rows)
