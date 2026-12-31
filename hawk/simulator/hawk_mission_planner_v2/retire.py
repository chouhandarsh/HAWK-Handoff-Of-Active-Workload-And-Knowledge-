"""Phase D. Adjust return envelope only. Realized return costs enter at landing."""
from protection import *
from copy import copy
from random import Random
from math import isfinite
from dataclasses import replace
from datetime import datetime,timezone
LEVELS=[0,2,5,10,15,20]
GUARDS=['fixed20','fixed25','fixed30','return','dynamic','robust']

def connection(rate,status='ok',cached=False):
    if not rate or not isfinite(rate) or rate<=0 or status=='offline':
        return Link(payload='',mbps=1.,status='offline')
    return Link(payload='' if cached else 'light',mbps=rate,status=status)

def envelope(w,margin):
    if not margin:return w
    v=copy(w);v.tracks={}
    for g,t in w.tracks.items():
        x=v.tracks[g]=copy(t)
        x.required=[a+margin*t.ret(p) for a,p in zip(t.required,t.points)]
        assert all(a<=b+EPS for a,b in zip(x.required,x.required[1:]))
        assert t.c.power_w['survey']/t.c.survey_speed_mps>=(1+margin)*t.c.power_w['travel']/t.c.travel_speed_mps
    return v

class Guard(Planner):
    def __init__(self,w,a,r,*,guard='robust',delta=0.,error=0.,noise=False,**kw):
        self.delta=delta if guard=='robust' else 0.
        self.error=error;self.noise=noise;self.guard=guard
        self.returns={};self.debits={}
        super().__init__(envelope(w,self.delta),a,r,fixed=int(guard[-2:])/100 if guard.startswith('fixed') else 0.,**kw)
        if guard=='return':self.save_j=0.
    def depart(self,u,reason):
        if u.id in self.available:return
        link=self.link
        back=self.tracks[u.grid].ret(u.point)
        self.returns[u.id]=back
        can_save=link.payload and u.pack.joules+EPS>=(1+self.delta)*back+self.config.safe_j+link.energy(self.config)
        old=self.save_j
        self.save_j=link.energy(self.config) if can_save else 0.
        if not can_save and link.payload:self.link=replace(link,status='offline')
        try:return super().depart(u,reason)
        finally:self.link=link;self.save_j=old
    def fire(self,event,key):
        if event!='land':return super().fire(event,key)
        uid,used=key;u=self.vehicles[uid]
        self.land_due.pop(uid)
        z=Random(f'{self.map.seed}/{uid}/{u.sortie}/return').uniform(-1,1) if self.noise else 1.
        extra=self.error*z*self.returns.pop(uid)
        used+=extra
        u.pack.joules-=used;self.energy+=used
        self.record('land',u,pack=u.pack.id,joules=u.pack.joules,extra=extra)
        # For these bounded stress tests the 54 kJ reserve exceeds any extra debit.
        if u.pack.joules<0:raise ArithmeticError('outside bounded return domain')
        u.point=self.config.base_m
        self.service.enqueue(self,u)

def metrics(m):
    land=[x['joules'] for x in m.log if x['e']=='land']
    low=min(land);safe=m.config.safe_j
    return dict(**score(m),low=low,violation=int(low<safe-1e-5),failed=int(low<0),
                violations=sum(x<safe-1e-5 for x in land),unused=mean(land)-safe,landings=len(land),
                survey=sum(x.get('productive',0) for x in m.log),ack=sum(x['e']=='ack' for x in m.log),
                loads=sum(x['e']=='load' for x in m.log),replacement=sum(x.get('kind')=='replacement' for x in m.log))
def mission(w,guard,delta,error,noise):
    return Guard(w,4,2,guard=guard,delta=delta,error=error/100,noise=noise,method='static').run()
def calibrate():
    out=[]
    for i in range(12):
        w=Map('default',20300000+i)
        for level in LEVELS:
            m=mission(w,'robust',level/100,20,False)
            out.append(dict(seed=w.seed,margin=level/100,**metrics(m)))
    chosen=min(d/100 for d in LEVELS if all(not x['violation'] for x in out if x['margin']==d/100))
    write(D/'D_lock.json',dict(delta=chosen,dev=out,utc=datetime.now(timezone.utc).isoformat(),
        code=[sha(D/k) for k in ['retire.py','protection.py','committed.py']],levels=LEVELS,guards=GUARDS,
        design='100 maps from 20400000, symmetric iid uniform per aircraft/sortie or systematic, static FIFO'))
    print('frozen',chosen,flush=True)
def job(seed):
    path=D/f'raw/D/{seed}.zst'
    if path.exists():return
    w=Map('default',seed)
    rows=[];delta=read(D/'D_lock.json')['delta']
    for policy in GUARDS:
        for noise in [False,True]:
            for level in LEVELS:
                m=mission(w,policy,delta,level,noise)
                rows.append(dict(policy=policy,noise=noise,level=level,**metrics(m),
                   returns=[(x['u'],x['s'],x['joules'],x['extra']) for x in m.log if x['e']=='land']))
    packed(path,dict(seed=seed,digest=w.digest,rows=rows))
if __name__=='__main__':
    assert read(D/'C.json')['code']==sha(D/'protection.py')
    if not (D/'D_lock.json').exists():calibrate()
    lock=read(D/'D_lock.json')
    assert lock['code']==[sha(D/k) for k in ['retire.py','protection.py','committed.py']]
    with ProcessPoolExecutor(3) as pool:list(pool.map(job,range(20400000,20400100)))
    write(D/'D.json',dict(lock=sha(D/'D_lock.json'),cases=7200))
