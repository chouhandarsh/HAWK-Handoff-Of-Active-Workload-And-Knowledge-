"""Phase A. Phase 7 frozen-prefix audit. No future event access."""
from pathlib import Path
import sys
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'kaho_final_external_validation_v1'))
from fleet import Map,Joint,Link,EPS,dist,packed,unpack,read,write,sha,fsum

def prefix(t,b,save,delay=0.,extra_j=0.):
    c=t.c
    travel=dist(b.source,t.entry[b.lo])/c.travel_speed_mps
    clock=b.ready+b.receive+travel+delay
    energy=b.start_j-b.receive_j-travel*c.power_w['travel']-extra_j
    out={}
    for op in t.operations(b.lo,b.hi):
        clock+=op.seconds
        energy-=op.seconds*c.power_w[op.power_mode]
        if clock>c.deadline_s+EPS or energy+EPS<c.safe_j+save+t.ret(op.end):break
        if op.task:
            assert op.task not in out
            out[op.task]=clock
    return out

def unique(sets):
    result=set()
    for group in sets:
        assert result.isdisjoint(group),'overlapping task ownership'
        result.update(group)
    return result

class Audit(Joint):
    def __init__(self,*a,**kw):
        super().__init__(*a,**kw)
        self.snaps=[];self.actual={};self.origin={}
    def attach(self,u,leg,number=0,field=False):
        self.origin[u.id]=len(self.log)
        super().attach(u,leg,number,field)
    def finish(self,uid,token):
        b=self.busy[uid];i=self.origin[uid]
        super().finish(uid,token)
        t=self.tracks[b.grid]
        self.actual[i]=dict(zip(t.keys[b.lo:b.end],(t.task_time(b,k) for k in range(b.lo,b.end))))
    def review(self):
        super().review()
        if self.now>=self.config.deadline_s:return
        unique([t.keys[b.lo:b.hi] for b in self.busy.values() for t in [self.tracks[b.grid]]])
        for g,t in self.tracks.items():
            crews=[(self.origin[u],b) for u,b in self.busy.items() if b.grid==g]
            past={k for x in self.actual.values() for k in x if k in t.keyset}
            predictions={}
            for i,b in crews:
                p=prefix(t,b,self.save_j)
                past.update(k for k,v in p.items() if v<=self.now+EPS)
                predictions[i]={k for k,v in p.items() if v>self.now+EPS}
            if len(past)<t.n:
                self.snaps.append((self.now,g,past,predictions,
                    sum(b.hi-b.lo for i,b in crews)-sum(sum(t.task_time(b,k)<=self.now+EPS for k in range(b.lo,b.hi)) for i,b in crews),
                    sum(b.arrival>self.now for i,b in crews)))
    def score(self):
        unique(self.actual.values())
        assert abs(self.work-sum(self.map.world.tasks[k].weight_wu for x in self.actual.values() for k in x))<1e-5
        def wu(keys):return fsum(self.map.world.tasks[k].weight_wu for k in keys)
        for now,g,past,pred,n,inbound in self.snaps:
            p=unique(pred.values())
            a=unique([{k for k,v in self.actual[i].items() if v>now+EPS} for i in pred])
            left=self.tracks[g].keyset-past
            assert p<=left and a<=left
            yield dict(t=now,g=g,assigned_n=n,inbound=inbound,remaining=wu(left),pred=wu(p),actual=wu(a),
                       false=int(p!=left and a==left),miss=int(p==left and a!=left),wrong=len(p^a))
def main():
    count=0
    for j,s in enumerate(['default','heterogeneous','short','rate05']):
        for i in range(25):
            seed=20100000+1000*j+i
            p=D/f'raw/A/{seed}.zst'
            if not p.exists():
                w=Map(s,seed)
                for t in w.tracks.values():t.keyset=set(t.keys)
                m=Audit(w,4,2).run()
                packed(p,dict(setting=s,seed=seed,digest=w.digest,rows=list(m.score()),log=m.log))
            count+=len(unpack(p)['rows'])
    write(D/'A.json',dict(missions=100,grid_epochs=count,code=sha(__file__)))
    print(count)
if __name__=='__main__':main()
