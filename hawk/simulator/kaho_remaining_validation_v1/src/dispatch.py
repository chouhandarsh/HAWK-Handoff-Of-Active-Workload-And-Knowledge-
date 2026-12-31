"""Event-driven served routes with finite packs, pending work and versioned ACKs."""
from terrain import *
from dataclasses import dataclass,field
import heapq,itertools
from math import fsum

@dataclass
class Airframe:
    id:int
    pack:Pack
    point:tuple
    sortie:int=0
    since:float=0.
    grid:int=0
    model:str=''

@dataclass
class Request:
    g:int
    lo:int
    hi:int
    at:float=0.
    number:int=0
    version:str=''
    shortage:bool=False
    blocked:bool=False
    origin:int=0

class Mission:
    def __init__(self,world,a,r,*,link=None,fixed=0.,assignment=None,one_sortie=False):
        self.map=world;self.tracks=world.tracks
        self.config=c=replace(world.c,initial_active=a,physical_fleet=a+r)
        self.link=Link(mbps=rate(world.setting)) if link is None else link
        self.fixed=fixed;self.one_sortie=one_sortie
        self.save_j=self.link.energy(c) if self.link.status!='offline' else 0.
        self.vehicles={i:Airframe(i,Pack(i,c.capacity_j),c.base_m) for i in range(1,a+r+1)}
        self.service=ServiceCenter(c)
        self.available=set(self.vehicles)
        self.queue=[Request(*triplet) for triplet in (world.split(a) if assignment is None else assignment)]
        self.busy={};self.sequence=itertools.count()
        self.now=0.;self.events=[];self.log=[];self.versions={};self.planned={};self.held={}
        self.requests=0;self.retired=0;self.work=0.;self.done=0;self.energy=0.;self.available_at={}
        self.release=[];self.reviews=set()
        self.extra={}
    def record(self,event,uav=None,**details):
        self.log.append(dict(t=self.now,e=event,u=uav.id if uav else 0,s=uav.sortie if uav else 0,**details))
    def schedule(self,when,kind,key):
        assert when>=self.now-EPS
        heapq.heappush(self.events,(max(self.now,when),next(self.sequence),kind,key))
    def order(self):
        return sorted(self.available,key=lambda i:(self.vehicles[i].since,i))
    def project(self,u,q,kind='replacement',*,version='',wait=0.,airborne=False,save=None):
        c=self.config
        entry=self.now+wait
        receive=self.link.receive if version else 0.
        rxj=self.link.rxenergy(c) if version else 0.
        return self.tracks[q.g].plan(q.lo,q.hi,self.now,u.point,u.pack.joules,
            self.save_j if save is None else save,kind,entry,receive,rxj,version,self.fixed)
    def prepare(self,u,q):
        # Same-chain recovery. A known outage or missing/corrupt checkpoint falls back to own.
        kind='replacement' if q.number else 'initial'
        own=self.project(u,q,kind)
        if not own and self.save_j:
            own=self.project(u,q,kind,save=0.)
        if q.version and self.link.payload:
            arrival=self.planned.get(q.version) if self.link.status=='ok' else None
            if q.version in self.versions:arrival=self.now
            if arrival is not None:
                result=self.project(u,q,kind,version=q.version,wait=max(0.,arrival-self.now))
                if result: return result
        return own
    def attach(self,u,leg,number=0,field=False):
        assert u.id not in self.busy and (field or u.id in self.available)
        if not field:
            self.available.remove(u.id)
            assert u.point==self.config.base_m and u.pack.joules==self.config.capacity_j
            u.sortie+=1
        u.grid=leg.grid;leg.request=number
        self.busy[u.id]=leg
        self.record('assign',u,g=leg.grid,lo=leg.lo,hi=leg.hi,kind=leg.kind,request=number,
            pack=u.pack.id,joules=u.pack.joules,ready=leg.ready,arrival=leg.arrival,
            version=leg.version,rx=leg.receive,rx_j=leg.receive_j)
        if leg.version:
            self.schedule(leg.ready,'load',(u.id,leg.version))
        self.schedule(leg.finish,'finish',(u.id,leg.token))
    def dispatch(self):
        if self.now>=self.config.deadline_s or self.one_sortie and self.now>0:return
        # Existing replacement slots precede backlogged initial grids, then FIFO.
        keep=[]
        for q in sorted(self.queue,key=lambda r:(not bool(r.number),r.at,r.g,r.lo)):
            if q.blocked:
                keep.append(q);continue
            if not q.number and sum(leg.kind in ('initial','replacement') for leg in self.busy.values())>=self.config.initial_active:
                keep.append(q);continue
            ready=self.order()
            u=self.vehicles[ready[0]] if ready else Airframe(0,Pack(0,self.config.capacity_j),self.config.base_m)
            leg=self.prepare(u,q)
            if leg is None:
                q.blocked=True
                self.record('blocked',g=q.g,lo=q.lo,hi=q.hi,request=q.number)
                keep.append(q);continue
            if not ready:
                if q.number and not q.shortage:
                    self.record('shortage',g=q.g,request=q.number)
                    q.shortage=True
                keep.append(q);continue
            if q.number and self.link.payload and not leg.version:
                self.record('own_fallback',u,request=q.number,version=q.version)
            self.attach(u,leg,q.number)
        self.queue=keep
    def depart(self,u,reason):
        c=self.config
        travel=dist(u.point,c.base_m)/c.travel_speed_mps
        back=travel*c.power_w['travel']
        version=f'{u.id}.{u.sortie}.{u.grid}.{self.done}'
        enabled=self.link.payload and self.link.status!='offline' and u.pack.joules>=back+c.safe_j+self.save_j-EPS
        save=self.save_j if enabled else 0.
        dt=self.link.save if enabled else 0.
        if enabled:
            self.planned[version]=self.now+dt
            self.schedule(self.now+dt,'ack',(u.id,u.grid,version))
        elif self.link.payload:
            self.record('skip',u,version=version,reason='offline' if self.link.status=='offline' else 'energy')
        self.record('recover',u,g=u.grid,reason=reason,version=version,save_j=save,save_s=dt,
            size=self.link.size if enabled else 0,travel=travel,return_j=back)
        self.schedule(self.now+dt+travel,'land',(u.id,back+save))
        return version if enabled else ''
    def retire(self,u,leg):
        self.retired+=1
        self.record('retire',u,g=leg.grid,lo=leg.end,hi=leg.hi)
        version=self.depart(u,'battery')
        if self.one_sortie:return
        self.requests+=1
        self.queue.append(Request(leg.grid,leg.end,leg.hi,self.now,self.requests,version,origin=u.id))
        self.record('request',u,request=self.requests,g=leg.grid,lo=leg.end,hi=leg.hi,version=version)
        self.reviews.add('retirement')
    def fulfilled(self,u,leg):
        self.depart(u,'complete')
    def finish(self,uid,token):
        leg=self.busy.get(uid)
        if leg is None or token!=leg.token or abs(leg.finish-self.now)>EPS:return
        self.busy.pop(uid)
        u=self.vehicles[uid]
        self.work+=leg.workload;self.done+=leg.end-leg.lo
        self.energy+=u.pack.joules-leg.left_j
        u.pack.joules=leg.left_j;u.point=leg.point
        self.record('work',u,g=leg.grid,lo=leg.lo,end=leg.end,hi=leg.hi,reason=leg.reason,
                    wu=leg.workload,joules=leg.left_j,productive=leg.productive)
        if leg.reason=='battery':self.retire(u,leg)
        elif leg.reason=='deadline': self.depart(u,'deadline')
        else:self.fulfilled(u,leg)
    def fire(self,event,key):
        if event=='finish':self.finish(*key)
        elif event=='ack':
            uid,g,v=key
            ok=self.link.status=='ok'
            if ok:self.versions[v]=(g,self.now)
            self.record('ack' if ok else 'failure',self.vehicles[uid],g=g,version=v)
        elif event=='load':
            uid,v=key
            assert v in self.versions
            u=self.vehicles[uid];u.model=v
            self.record('load',u,g=u.grid,version=v,size=self.link.size)
        elif event=='land':
            uid,used=key
            u=self.vehicles[uid];u.pack.joules-=used;self.energy+=used
            assert u.pack.joules>=self.config.safe_j-1e-5
            u.point=self.config.base_m
            self.record('land',u,pack=u.pack.id,joules=u.pack.joules)
            self.service.enqueue(self,u)
        elif event=='swap_done':self.service.finish_swap(self,self.vehicles[key])
        elif event=='charge_done':self.service.finish_charge(self,key)
        elif event=='ready':
            u=self.vehicles[key];u.since=self.now;u.grid=0
            assert key not in self.available and u.pack.joules==self.config.capacity_j
            self.available.add(key)
            self.record('ready',u,pack=u.pack.id);self.reviews.add('ready')
        elif event=='deadline':
            self.record('deadline',remaining=self.map.n-self.done)
        else:raise ValueError(event)
    def review(self): pass
    def run(self):
        c=self.config
        self.dispatch()
        self.reviews.add('opening')
        self.review();self.reviews.clear()
        self.schedule(c.deadline_s,'deadline',None)
        while self.events:
            self.now=self.events[0][0]
            while self.events and self.events[0][0]<=self.now+1e-10:
                _,_,event,key=heapq.heappop(self.events)
                self.fire(event,key)
            self.service.pump(self)
            if self.reviews or self.release:
                self.review();self.reviews.clear()
            self.dispatch()
        assert not self.busy and not self.release
        packs=[u.pack for u in self.vehicles.values()]+list(self.service.all_uninstalled())
        assert len(packs)==len({p.id for p in packs})==c.physical_fleet+c.service.spare_packs
        incoming=fsum(r['added_j'] for r in self.log if r['e']=='charge_done')
        assert abs(fsum(p.joules for p in packs)+self.energy-incoming-len(packs)*c.capacity_j)<1e-5
        return self
