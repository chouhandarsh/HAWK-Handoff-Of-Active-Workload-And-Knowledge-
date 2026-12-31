"""Selected replay diagnostic. Linear XY motion within each logged operation."""
from campaign import *
def check(w,r):
    c=w.c;D=c.deadline_s;legs=[];loc={};openlegs={};late=0.
    def add(u,t,end,a,b):
        if end>t:legs.append((t,end,u,a,tuple((y-x)/(end-t) for x,y in zip(a,b))))
    for e in r['log']:
        t,u=e['t'],e['u']
        if e['e']=='assign':
            openlegs[u]=e
            add(u,e['ready']+e['rx'],e['arrival'],loc.get(u,c.base_m),w.tracks[e['g']].entry[e['lo']])
        elif e['e']=='work':
            track=w.tracks[e['g']];start=openlegs.pop(u)['arrival']
            for o in track.operations(e['lo'],e['end']):
                add(u,start,start+o.seconds,o.start,o.end)
                start+=o.seconds
                if o.task and start+r['extra']['solve_s']>D:late+=w.world.tasks[o.task].weight_wu
            assert abs(t-start)<1e-5
            loc[u]=track.points[e['end']-1]
        elif e['e']=='recover':
            add(u,t,t+e['save_s'],loc[u],loc[u])
            add(u,t+e['save_s'],t+e['save_s']+e['travel'],loc.pop(u),c.base_m)
    active=[];hits=0;closest=None
    for t,b,u,p,v in sorted(legs):
        active=[l for l in active if l[1]>t+1e-8]
        for h,j,z,q,a in active:
            if u==z:continue
            x=q[0]+a[0]*(t-h)-p[0];y=q[1]+a[1]*(t-h)-p[1]
            dx=a[0]-v[0];dy=a[1]-v[1]
            dt=max(0,min(min(j,b)-t,-(x*dx+y*dy)/max(1e-15,dx*dx+dy*dy)))
            if dist((p[0]+v[0]*dt,p[1]+v[1]*dt),c.base_m)<10 or dist((q[0]+a[0]*(t+dt-h),q[1]+a[1]*(t+dt-h)),c.base_m)<10:continue
            d=((x+dx*dt)**2+(y+dy*dt)**2)**.5
            if closest is None or d<closest:closest=d
            hits+=d<10
        active.append((t,b,u,p,v))
    return dict(seed=w.seed,scenario=w.setting,arm=r['arm'],proximity=hits,min_m=closest,delay_s=r['extra']['solve_s'],shift_loss_pp=100*late/w.total)
if __name__=='__main__':
    rows=[]
    for j in read(path(6)/'evaluation/seeds.json'):
        if (j[-1]-params(6)['eval_base'])%params(6)['stride']:continue
        w=Map(*j[2:])
        rows.extend(check(w,r) for r in unpack(bundle_path(*j))['records'])
    csvout(path(6)/'trajectory.csv',rows)
    print(len(rows),sum(r['proximity'] for r in rows),max(r['shift_loss_pp'] for r in rows))
