from field import *
from campaign import *
sys.path.append(str(ARCH/'kaho_active_fleet_v1/src'))
from equations import g1,g2,g3,g4,g5
def sizing(w):
    c=w.c;info=[];options={0:(0.,[])};native=[]
    for g,t in w.tracks.items():
        x,y,X,Y=t.g.bounds;area=(X-x)*(Y-y)
        assert g1(*c.area_m,X-x)==len(w.tracks)
        density=c.buildings.density_per_km2*c.buildings.followup_probability/1e6
        if c.buildings.layout=='mixed':density*=c.buildings.mixed_multipliers[g-1]
        est=g2(area,c.survey_speed_mps,c.camera_footprint_m[0]*(1-c.cross_overlap),c.observation_dwell_s,density)
        out=dist(c.base_m,((x+X)/2,(y+Y)/2))/c.travel_speed_mps
        energy=out*c.power_w['travel'];link=Link()
        q=g4(1,g3(c.capacity_j,energy,energy,link.energy(c),c.safe_j,c.power_w['survey']),c.deadline_s,out)
        n=g5([est],[q])[1]
        z=t.strips;N=len(z)-1;ok=set()
        for i in range(N):
            start=t.entry[z[i]];elapsed=dist(c.base_m,start)/c.travel_speed_mps;used=elapsed*c.power_w['travel']
            for j in range(i+1,N+1):
                ops=t.operations(z[i],z[j]) if j==i+1 else (o for seg in t.segments[z[j-1]:z[j]] for o in seg)
                for o in ops:
                    elapsed+=o.seconds;used+=o.seconds*c.power_w[o.power_mode]
                if elapsed<=c.deadline_s+EPS and used+t.ret(t.points[z[j]-1])+link.energy(c)+c.safe_j<=c.capacity_j+EPS:ok.add((i,j))
        dp=[options];mins=[0]
        for j in range(1,N+1):
            best=dp[-1].copy()
            mins.append(min((mins[i]+1 for i in range(j) if (i,j) in ok),default=999))
            for i in range(j):
                if (i,j) not in ok:continue
                for k,(v,path0) in dp[i].items():
                    value=v+t.amount(z[i],z[j])
                    if value>best.get(k+1,(-1,))[0]:best[k+1]=(value,path0+[(g,z[i],z[j])])
            dp.append(best)
        options=dp[-1]
        exact=999
        for mask in range(1<<(N-1)):
            i=0;bits=mask|(1<<(N-1))
            while bits:
                bit=bits&-bits;j=bit.bit_length()
                if (i,j) not in ok:break
                i=j;bits-=bit
            else:exact=min(exact,mask.bit_count()+1)
        assert exact==mins[-1]
        cuts=[z[i*N//n] for i in range(n+1)]
        native.extend((g,i,j) for i,j in zip(cuts,cuts[1:]) if j>i)
        info.append(dict(grid=g,area=area,estimate=est,known=t.total,observed=t.seconds[-1],capacity=q,predicted=n,exact=exact,
            density=sum(k.startswith('B') for k in t.keys)*1e6/area,partitions=1<<(N-1),**t.counts))
    return info,native,options
def trials(w):
    info,native,options=sizing(w)
    n=sum(i['predicted'] for i in info);m=sum(i['exact'] for i in info)
    assert m<999
    rec=[record_run(Mission(w,n,0,assignment=native,one_sortie=True),'G5')]
    for a in range(1,max(n+2,m)+1):
        v,plan=max((p for k,p in options.items() if k<=a),key=lambda p:p[0])
        row=record_run(Mission(w,a,0,assignment=plan,one_sortie=True),'static')
        assert abs(row['check'][0]-v)<EPS and (row['check'][1]==w.n)==(a>=m)
        rec.extend([row,record_run(Field(w,a,2),'dynamic')])
    return rec,info
