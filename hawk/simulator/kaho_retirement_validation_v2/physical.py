"""Separate rated controller and actual pack ledgers. The controller never sees a shock."""
from bridge import *
from battery import cost, EPS
from dataclasses import replace
from geography import make_world
from uav import State
import heapq, math

STRESS = {
    'nominal':{},
    **{f'return_{pct}':dict(mult=pct/100) for pct in [105,110,115,120]},
    'delay_5':dict(delay=5.),'delay_30':dict(delay=30.),
    'capacity_95':dict(cap=.95),'capacity_90':dict(cap=.9),
    'upload_150':dict(power=1.5),'upload_200':dict(power=2.),
    'timeout_600':dict(delay=600.,timeout=True),
    'known_outage':dict(outage=True)
}

class Physical(RetirementMission):
    def __init__(self,world,policy,seed,*,mult=1.,delay=0.,cap=1.,power=1.,timeout=False,outage=False):
        super().__init__(CFG,world,policy,replace(LINK,availability=not outage),seed)
        self.mult,self.delay,self.rated_fraction,self.power,self.timeout=mult,delay,cap,power,timeout
        self.actual={}
        self.lost=set()
        self.booked={}
        self.expended=0.
        self.replenished=0.
        self.real_packs={i:CFG.capacity_j*cap for i in range(1,CFG.physical_fleet+CFG.service.spare_packs+1)}
    def record(self,event,uav=None,grid=None,**kw):
        extra={}
        if event=='op_start':
            duration,watts,fail=self.booked[uav.id]
            extra.update(true_s=duration,true_w=watts,will_deplete=fail)
        if uav:
            extra['true_j']=self.real_packs[uav.pack.id]
        if event=='charge_done':
            key=kw['charging_pack']
            extra['true_added_j']=self.rated_fraction*CFG.capacity_j-self.real_packs[key]
            self.replenished+=extra['true_added_j']
            self.real_packs[key]=self.rated_fraction*CFG.capacity_j
        super().record(event,uav,grid,**kw,**extra)
    def start(self,uav,op):
        # Called only after the original policy made its decision.
        dt=op.seconds+(self.delay if op.kind=='upload' else 0.)
        watts=self.config.power_w[op.power_mode]*(self.mult if op.kind=='return' else self.power if op.kind=='upload' else 1.)
        remaining=self.real_packs[uav.pack.id]
        fail=dt*watts>remaining+EPS
        if fail:
            dt=remaining/watts
        self.booked[uav.id]=(dt,watts,fail)
        super().start(uav,op)
    def schedule(self,when,kind,key):
        if kind=='operation_done':
            when=self.now+self.booked[key][0]
        super().schedule(when,kind,key)
    def finish_operation(self,uav):
        op=uav.operation
        dt,watts,fail=self.booked.pop(uav.id)
        self.real_packs[uav.pack.id]-=dt*watts
        self.expended+=dt*watts
        if fail:
            assert op.kind in ('return','upload')
            self.lost.add(uav.id)
            if op.kind=='return':
                uav.point=tuple(x+(y-x)*dt/op.seconds for x,y in zip(op.start,op.end))
            else:
                _,key,_=self.preservation.pop(uav.id)
            self.record('depleted',uav,kind=op.kind)
            if op.kind=='upload':
                self.record('upload_failed',uav,checkpoint=list(key),reason='depleted_without_ack')
            uav.operation=None
            return
        if op.kind=='upload' and self.timeout:
            seq,key,_=self.preservation[uav.id]
            self.preservation[uav.id]=(seq,key,True)
        super().finish_operation(uav)
    def run(self):
        # Mirror single-clock event ordering, allow explicitly logged losses.
        for u in self.vehicles.values(): self.record('state',u,previous=None)
        self.record('resources',charged_spares=len(self.service.full),swap_bays=self.config.service.swap_bays,chargers=self.config.service.chargers)
        self.schedule(self.config.deadline_s,'deadline',None)
        self.base.dispatch_waiting(self)
        while self.events:
            self.now=self.events[0][0]
            while self.events and self.events[0][0]==self.now:
                _,_,_,kind,key=heapq.heappop(self.events)
                self.fire(kind,key)
            self.service.pump(self)
            self.base.dispatch_waiting(self)
        self.validate()
        assert not self.booked and all(u.operation is None and (u.id in self.lost or u.point==self.config.base_m) for u in self.vehicles.values())
        assert abs(sum(self.real_packs.values())+self.expended-self.replenished-len(self.real_packs)*self.rated_fraction*CFG.capacity_j)<1e-5
        return self
def strip(rows):
    return [{k:v for k,v in r.items() if k not in ('true_s','true_w','true_j','true_added_j','will_deplete')} for r in rows]
def primary(m):
    ev=m.log.rows
    retires={(r['uav'],r['sortie']) for r in ev if r['event']=='battery_retirement'}
    lands=[r for r in ev if r['event']=='land']
    retired=[r['true_j']-CFG.safe_j for r in lands if (r['uav'],r['sortie']) in retires]
    n=sum(u.sortie for u in m.vehicles.values())
    violations=sum(r['true_j']<CFG.safe_j-EPS for r in lands)+len(m.lost)
    surveys=math.fsum(m.world.tasks[k].weight_wu for k in m.completed)
    count=lambda name:sum(r['event']==name for r in ev)
    return dict(work_pct=100*surveys/math.fsum(t.weight_wu for t in m.world.tasks.values()),
        full=int(m.completion_s is not None),completion_s=m.completion_s,
        safe_full=int(m.completion_s is not None and violations==0),productive_s=sum(u.survey_s for u in m.vehicles.values()),
        retired_excess_j=sum(retired)/len(retired) if retired else None,violations=violations,
        usable_fraction_violations=sum(r['true_j']<CFG.safe_j*m.rated_fraction-EPS for r in lands)+len(m.lost),
        any_violation=int(violations>0),lost=len(m.lost),return_pct=100*len(lands)/n,retirements=len(retires),sorties=n,
        ack=count('upload_succeeded'),skipped=count('preservation_skipped'),failed=count('upload_failed'),
        preserve_pct=100*count('upload_succeeded')/len(retires) if retires else None,
        reserve_deployments=count('replacement_dispatch'),shortages=count('reserve_shortage'),
        energy_j=m.expended,guard_overrides=sum(r.get('safety_intervention',False) for r in ev))
