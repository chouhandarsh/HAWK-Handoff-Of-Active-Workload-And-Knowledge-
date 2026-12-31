from policies import *
from collections import defaultdict

class Joint(Field):
    # Offer the same uncommitted suffix catalogue to ready aircraft.
    def review(self):
        if self.now>=self.config.deadline_s:return super().review()
        idle=self.order()
        standby=idle[len(self.queue)+1:] if any(b.end<b.hi for b in self.busy.values()) else []
        self.release.extend(standby)
        super().review()
    def depart(self,u,reason):
        if u.id not in self.available:return super().depart(u,reason)
    def attach(self,u,leg,number=0,field=False):
        if field and u.id in self.available:
            leg.kind='assistance'
            field=False
        super().attach(u,leg,number,field)

arms=['A','Max','E','F','G']
@lru_cache(None)
def selection():
    return read(path(7)/'selection.json')
def choose():
    rows=defaultdict(list)
    for p in (path(7)/'development/jobs').glob('*/*.scores'):
        for r in unpack(p):
            rows[r['scenario'],r['arm'],r['physical'],r['initial_split']].append(r)
    table=[];best={}
    for (s,arm,n,a),x in sorted(rows.items()):
        assert len(x)==params(7)['development']
        full=sum(r['full'] and not r['violations'] for r in x)
        work=fsum(r['work_pct'] for r in x);energy=fsum(r['energy_j'] for r in x)
        key=f'{s}/{arm}/{n}'
        best[key]=max(best.get(key,(-1,)),(full,work,-energy,-a))
        table.append(dict(scenario=s,arm=arm,physical=n,initial_split=a,n=len(x),full=full,mean_pct=work/len(x),mean_j=energy/len(x)))
    assert len(best)==len(params(7)['settings'])*75
    csvout(path(7)/'development_search.csv',table)
    write(path(7)/'selection.json',{k:-v[-1] for k,v in best.items()})

def trial(w,arm,a,r):
    link=Link(payload='' if arm in ('A','C') else 'full' if arm=='D' else 'light',mbps=rate(w.setting))
    cls=Mission if arm in ('A','B') else Joint if arm in ['G','H','I','J20','J25','J30'] else Field
    start=perf_counter()
    extra=dict(initial_split=a,initial_pool=r,bargained=0)
    plan=None
    if cls is Joint and arm!='H' and r>1 and a>=len(w.tracks):
        plan,stats=allocation(w,min(r-1,len(w.tracks)),'Nash',list(w.teams(a).values()),link)
        extra.update(bargained=len(plan)-a,**stats)
        a,r=len(plan),a+r-len(plan)
    m=cls(w,a,r,link=link,assignment=plan,fixed=int(arm[1:])/100 if arm.startswith('J') else 0.)
    m.policy={'Max':'B4','E':'B5'}.get(arm,'B6')
    m.extra=dict(**extra,solve_s=perf_counter()-start)
    result=record_run(m,arm)
    result['extra']['assists']=sum(e.get('kind')=='assistance' for e in m.log)
    return result

def run(k,split,w):
    assert sha(ROOT/'src/integrated.py')==params(k)['integration_sha256']
    if k==6:
        a=len(w.tracks)
        return [trial(w,arm,a,3 if a==6 else 2) for arm in ['A','B','C','D','E','F','G','H','I','J20','J25','J30','Max']],[]
    out=[]
    for n in range(2,17):
        for arm in arms:
            for a in (range(1,n+1) if split=='development' else [selection()[f'{w.setting}/{arm}/{n}']]):
                out.append(trial(w,arm,a,n-a))
    return out,[]
