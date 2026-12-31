"""Reserve admission from a frozen decision epoch. Phase 7 suffix menu."""
from committed import *
from fleet import Request,solve,auction,SimpleNamespace,Airframe,Pack
from heapq import heapify,heappop,heappush
from statistics import mean
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
SETTINGS=['default','heterogeneous','short','long','scarce','limited','high','six','rate05']
def world(s,seed):return Map('default' if s=='scarce' else s,seed)
def resources(s):return (6,3) if s=='six' else (4,1 if s=='scarce' else 2)

def capacity(ready,needs,returns):
    return max(0,ready-max([0]+[i-sum(x<=t for x in returns) for i,t in enumerate(sorted(needs),1)]))

def forecast(m):
    """Single generation of mandatory requests. Shadow FIFO with finite charged packs."""
    c=m.config;s=c.service;now=m.now
    assert s.mode=='swap'
    needs=[(now,q) for q in m.queue if not q.blocked]
    land=list(m.land_due.values())
    for b in m.busy.values():
        if b.reason=='battery':
            needs.append((b.finish,Request(b.grid,b.end,b.hi)))
        land.append(b.finish+dist(c.base_m,b.point)/c.travel_speed_mps+(m.link.save if m.save_j else 0))
    bays=list(m.swap_due.values())+[now]*(s.swap_bays-len(m.swap_due))
    ports=list(m.charge_due.values())+[now]*(s.chargers-len(m.charge_due))
    heapify(ports);heapify(bays)
    packs=[now]*len(m.service.full)+list(m.charge_due.values())
    heapify(packs)
    def replenish(t):
        end=max(t,heappop(ports))+s.charge_s
        heappush(ports,end);heappush(packs,end)
    for _ in m.service.spent:replenish(now)
    for t in sorted(m.swap_due.values()):replenish(t)
    supply=list(m.ready_due.values())+[t+s.turnaround_s for t in m.swap_due.values()]
    for t in sorted([now]*len(m.service.queue)+land):
        if not packs:break
        end=max(t,heappop(bays),heappop(packs))+s.swap_s
        heappush(bays,end);replenish(end);supply.append(end+s.turnaround_s)
    return sorted(needs,key=lambda x:x[0]),sorted(supply)

def loss(m,needs,supply,n):
    times=[m.now]*n+supply
    c=m.config
    total=0.
    for i,(at,q) in enumerate(needs):
        t=m.tracks[q.g]
        def estimate(x):
            if x>=c.deadline_s:return 0.
            b=t.plan(q.lo,q.hi,x,c.base_m,c.capacity_j,m.save_j)
            return b.workload if b else 0.
        total+=estimate(at)-estimate(max(at,times[i]) if i<len(times) else c.deadline_s)
    return total

class Planner(Joint):
    def __init__(self,*args,rp='original',method='game',alpha=.5,**kw):
        self.rp=rp;self.method=method;self.alpha=alpha
        self.land_due={};self.swap_due={};self.charge_due={};self.ready_due={}
        self.timers={'land':self.land_due,'swap_done':self.swap_due,'charge_done':self.charge_due,'ready':self.ready_due}
        self.checks=0;self.residual=0.;self.active_reviews=0;self.multi=0
        super().__init__(*args,**kw)
    def schedule(self,when,kind,key):
        if kind in self.timers:self.timers[kind][key[0] if kind=='land' else key]=when
        super().schedule(when,kind,key)
    def fire(self,event,key):
        if event in self.timers:self.timers[event].pop(key[0] if event=='land' else key)
        super().fire(event,key)
    def review(self):
        D=self.config.deadline_s
        if self.method=='static':
            while self.release:self.depart(self.vehicles[self.release.pop()],'complete')
            return
        if self.now>=D or not any(b.end<b.hi for b in self.busy.values()):
            return super().review()
        idle=self.order();n=len(idle)
        count=max(0,n-len(self.queue)-1)
        costs={}
        if self.rp=='field':count=0
        if self.rp in ('RP2','RP3','RP4') and idle:
            needs,supply=forecast(self)
            count=capacity(n,[t for t,q in needs],[] if self.rp=='RP2' else supply)
            count=min(count,max(0,n-len(self.queue)))
            if self.rp=='RP4':
                # Charge marginal workload lost to delayed replacement. Use one generation of demand.
                for k in range(count):
                    costs[idle[-count+k]]=loss(self,needs,supply,n-k-1)-loss(self,needs,supply,n-k)
        ids=tuple(sorted(self.release+(idle[-count:] if count else [])));self.release.clear()
        if not ids:return
        offers={};H=D-self.now
        for i in ids:
            for j,b in self.busy.items():
                if b.end>=b.hi:continue
                l=self.project(self.vehicles[i],Request(b.grid,b.end,b.hi),'field')
                if not l:continue
                net=l.workload
                if i in costs:
                    # Displaced immediate mandatory prefix on this same suffix is
                    # not incremental work. Compare with the forecast FIFO schedule.
                    queue=[q for _,q in needs]
                    for h,q in enumerate(queue):
                        if (q.g,q.lo)==(b.grid,b.end):
                            times=[self.now]*n+supply
                            at=max(times[h],b.finish) if h<len(times) else D
                            alt=self.tracks[b.grid].plan(b.end,b.hi,at,self.config.base_m,self.config.capacity_j,self.save_j) if at<D else None
                            net-=alt.workload if alt else 0.
                    if net<=costs[i]+EPS:continue
                score=(self.alpha*l.workload+(1-self.alpha)*l.progress/H)/self.map.total
                offers[i,j]=(score,l)
        self.active_reviews+=1
        self.multi+=int(len({i for i,j in offers})>1)
        def evaluate(x):
            chosen=[j for j in x if j]
            if len(set(chosen))<len(chosen):return None
            return SimpleNamespace(phi=sum(offers[i,j][0] for i,j in zip(ids,x) if j))
        game=SimpleNamespace(ids=ids,zero=(0,)*len(ids),actions=[(0,*(j for k,j in offers if k==i)) for i in ids],evaluate=evaluate)
        if self.method=='cbba':
            menus={i:{():0.,**{(j,):v[0] for (k,j),v in offers.items() if k==i}} for i in ids}
            routes,_=auction(ids,menus)
            profile=tuple(routes[i][0] if routes[i] else 0 for i in ids)
        else:
            ans=solve(game,'B5' if self.method=='greedy' else 'B6')
            profile=ans.profile;self.checks+=ans.deviation_checks
            self.residual=max(self.residual,ans.maximum_residual or 0.)
        self.record('review',players=ids,actions=profile,phi=evaluate(profile).phi,checks=0)
        for i,j in zip(ids,profile):
            u=self.vehicles[i]
            if not j:self.depart(u,'complete');continue
            b=self.busy[j];self.record('trim',self.vehicles[j],hi=b.end)
            b.hi=b.end;b.reason='complete'
            self.attach(u,offers[i,j][1],field=True)

def score(m):
    counts=Counter(x['e'] for x in m.log)
    return dict(pct=100*m.work/m.map.total,full=int(m.done==m.map.n),short=counts['shortage'],
                optional=sum(x.get('kind')=='assistance' for x in m.log),requests=m.requests,
                checks=m.checks,residual=m.residual,multi=m.multi,reviews=m.active_reviews)
def dev(pair):
    s,seed=pair
    p=D/f'raw/C/{seed}.zst'
    if not p.exists():
        w=world(s,seed)
        packed(p,dict(setting=s,seed=seed,map=w.digest,arms={r:score(Planner(w,*resources(s),rp=r).run()) for r in ['field','original','RP1','RP2','RP3','RP4']}))
    return unpack(p)
def develop():
    jobs=[(s,20200000+j*1000+i) for j,s in enumerate(SETTINGS) for i in range(12)]
    with ProcessPoolExecutor(3) as pool:rows=list(pool.map(dev,jobs))
    vals={r:[mean(x['arms'][r][k] for x in rows) for k in ['pct','full','short','optional']] for r in rows[0]['arms']}
    sel=max(['RP1','RP2','RP3','RP4'],key=lambda r:(vals[r][0],-vals[r][2],vals[r][1]))
    print(vals,sel)
    write(D/'C.json',dict(code=sha(__file__),means=vals,selected=sel,rank=['pct','-short','full','first']))
if __name__=='__main__':develop()
