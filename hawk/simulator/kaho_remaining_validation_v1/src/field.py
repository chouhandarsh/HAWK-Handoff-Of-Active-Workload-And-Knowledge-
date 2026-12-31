from dispatch import *
from time import perf_counter
from types import SimpleNamespace
sys.path.append(str(ARCH/'kaho_game_v1/src'))
from solver import solve
class Field(Mission):
    policy='B6'
    def fulfilled(self,u,leg):
        self.release.append(u.id)
    def review(self):
        if not self.release:return
        start=perf_counter()
        ids=tuple(sorted(self.release));self.release.clear()
        offers={}
        for i in ids:
            u=self.vehicles[i]
            for j,b in self.busy.items():
                if b.end>=b.hi:continue
                l=self.project(u,Request(b.grid,b.end,b.hi),'field')
                if l and l.finish<self.config.deadline_s+EPS:
                    # One distinct contiguous suffix per incumbent. Keep its protected prefix.
                    score=.5*(l.workload+l.progress/max(EPS,self.config.deadline_s-self.now))/self.map.total
                    offers[i,j]=(score,l)
        def evaluate(x):
            chosen=[j for j in x if j]
            if len(set(chosen))<len(chosen):return None
            return SimpleNamespace(phi=sum(offers[i,j][0] for i,j in zip(ids,x) if j))
        game=SimpleNamespace(ids=ids,zero=(0,)*len(ids),actions=[(0,*(j for k,j in offers if k==i)) for i in ids],evaluate=evaluate)
        game.grids={j:SimpleNamespace(work=self.tracks[b.grid].amount(b.end,b.hi)) for j,b in self.busy.items()}
        ans=solve(game,self.policy)
        self.record('review',players=ids,actions=ans.profile,phi=ans.phi,checks=ans.deviation_checks)
        for i,j in zip(ids,ans.profile):
            u=self.vehicles[i]
            if not j:self.depart(u,'complete');continue
            b=self.busy[j]
            self.record('trim',self.vehicles[j],hi=b.end)
            b.hi=b.end;b.reason='complete'
            self.attach(u,offers[i,j][1],field=True)
        self.extra['solve_s']=self.extra.get('solve_s',0.)+perf_counter()-start
