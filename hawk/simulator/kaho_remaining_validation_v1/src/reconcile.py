"""Replay saved route-range events using primitive operations rather than the planner."""
from math import dist,fsum
from collections import Counter,defaultdict
from statistics import median
from bisect import bisect_right
from terrain import EPS

def peak(intervals):
    events=sorted([(a,1) for a,b in intervals if b>a]+[(b,-1) for a,b in intervals if b>a])
    active=maximum=0
    for t,d in events:
        active+=d;maximum=max(active,maximum)
    return maximum

def quant(values,p):
    if not values:return None
    x=sorted(values);i=p*(len(x)-1);j=int(i)
    return x[j]+(i-j)*(x[min(j+1,len(x)-1)]-x[j])
def avg(x):return fsum(x)/len(x) if x else None

def replay_path(track,lo,end):
    # Reconstruct endpoint time, first observation, power integration, work and return envelope.
    if not hasattr(track,'verified_paths'):track.verified_paths={}
    key=(lo,end)
    if key in track.verified_paths:return track.verified_paths[key]
    c=track.c;current=track.entry[lo];dt=energy=productive=guard=0.;idx=lo;first=None
    for op in track.operations(lo,end):
        assert current==op.start
        current=op.end;dt+=op.seconds;energy+=op.seconds*c.power_w[op.power_mode]
        guard=max(guard,energy+dist(current,c.base_m)*c.power_w['travel']/c.travel_speed_mps)
        if op.kind in ('scan','observation'):productive+=op.seconds
        if op.task:
            assert op.task==track.keys[idx]
            if first is None:first=dt
            idx+=1
    assert idx==end and current==track.points[end-1]
    track.verified_paths[key]=(dt,energy,productive,guard,first)
    return track.verified_paths[key]

def audit(world,log,a,r,link,details=False):
    c=world.c;D=c.deadline_s;n=a+r
    real=c.capacity_j;tol=1e-5
    packs={i:i for i in range(1,n+1)};power={i:real for i in range(1,n+c.service.spare_packs+1)}
    free=set(packs);spares=set(power)-set(packs)
    onroute={};positions={i:c.base_m for i in packs};sorties=Counter();swaps={};charges={};landed={};depot={}
    seen=Counter();used=defaultdict(list);assigned=defaultdict(dict);land_times={};opaque=set()
    request={};served={};resumed={};occupancy=[];waiting=[];short=set();blocked=set()
    cost=productive=preserve=airborne=base_travel=0.;last=finished=0.;queue_peak=0;launch={};retired=[]
    versions=set();loads=set();download=set();ack_due={};flight_end={};first_ready={};request_by_key={}
    byte_count=0;deferred=same_id=restored=0;excess=[];offsorties=[];returns=[];service_wait=[];service_times=[]
    arrivals=[];all_points=[];spare_busy=[];originally_standby=set()
    for row in log:
        t,e,u,s=row['t'],row['e'],row['u'],row['s']
        assert last<=t+EPS and 0<=u<=n
        last=t;seen[e]+=1
        k=u,s
        if e=='assign':
            assert t<D and u not in onroute and row['pack']==packs[u]
            if row['kind']!='field':
                assert u in free and s==sorties[u]+1 and abs(power[packs[u]]-real)<tol
                free.remove(u);sorties[u]+=1;launch[k]=t
                if u>a:originally_standby.add(u)
            else:
                assert u not in free and s==sorties[u]
            p=packs[u];assert abs(power[p]-row['joules'])<tol
            g=row['g'];track=world.tracks[g]
            assert 0<=row['lo']<row['hi']<=track.n
            assert all(hi<=row['lo'] or row['hi']<=lo for lo,hi in assigned[g].values())
            assigned[g][u]=(row['lo'],row['hi'])
            travel=dist(positions[u],track.entry[row['lo']])/c.travel_speed_mps
            assert abs(row['ready']+travel+row['rx']-row['arrival'])<tol
            assert abs(row['rx']-(link.receive if row['version'] else 0.))<EPS
            assert abs(row['rx_j']-(link.rxenergy(c) if row['version'] else 0.))<EPS
            if row['version']:download.add((k,t,row['version']))
            consumed=travel*c.power_w['travel']+row['rx_j']
            base_travel+=travel
            power[p]-=consumed;cost+=consumed
            onroute[u]=row
            if row['request']:
                q=row['request'];b=request[q]
                assert q not in served and b['t']<=t+EPS and b['g']==g
                served[q]=t;request_by_key[k]=q
                if t>b['t']+EPS:
                    deferred+=1
                    if u==b['u']:same_id+=1
                    restored+=int(bool(row['version']) and row['version']==b['version'])
        elif e=='trim':
            b=onroute[u];g=b['g']
            lo,hi=assigned[g][u]
            assert lo<row['hi']<hi
            assigned[g][u]=(lo,row['hi'])
        elif e=='work':
            b=onroute.pop(u);g=b['g'];track=world.tracks[g]
            i,j=row['lo'],row['end']
            assert b['s']==s and b['lo']==i and b['g']==row['g'] and t<=D+EPS
            assert assigned[g].pop(u)==(i,row['hi']) and i<j<=row['hi']
            dt,joules,prod,guard,first=replay_path(track,i,j)
            assert abs(b['arrival']+dt-t)<tol
            p=packs[u];assert power[p]+tol>=c.safe_j+guard
            power[p]-=joules;cost+=joules;productive+=prod
            assert abs(power[p]-row['joules'])<tol and abs(prod-row['productive'])<tol
            assert abs(track.amount(i,j)-row['wu'])<tol
            positions[u]=track.points[j-1];used[g].append((i,j));finished=max(finished,t)
            if b['request']:
                resumed[b['request']]=b['arrival']+first
            if b['version']:assert (k,b['t'],b['version']) in loads
        elif e=='retire':
            retired.append((u,s,t));arrivals.append(t)
        elif e=='request':
            q=row['request'];assert q not in request
            request[q]=row
        elif e=='shortage':
            q=row['request'];assert q not in short and not free
            short.add(q)
        elif e=='blocked':
            if row['request']: blocked.add(row['request'])
        elif e=='recover':
            assert u not in onroute and u not in free
            back=dist(positions[u],c.base_m)/c.travel_speed_mps
            assert abs(back-row['travel'])<EPS
            total=back*c.power_w['travel']
            assert abs(total-row['return_j'])<tol
            if row['size']:
                assert row['size']==link.size and abs(link.save-row['save_s'])<EPS and abs(link.energy(c)-row['save_j'])<tol
                ack_due[row['version']]=t+row['save_s']
            op=total+row['save_j'];power[packs[u]]-=op;cost+=op;preserve+=row['save_j']
            byte_count+=row['size'];flight_end[k]=t+back+row['save_s'];base_travel+=back
        elif e in ('ack','failure'):
            v=row['version'];assert abs(t-ack_due.pop(v))<tol
            if e=='ack':versions.add(v)
        elif e=='load':
            b=onroute[u];v=row['version']
            assert v in versions and abs(t-b['ready'])<tol and (k,b['t'],v) in download
            loads.add((k,b['t'],v));byte_count+=row['size']
        elif e=='land':
            assert abs(flight_end.pop(k)-t)<tol and row['pack']==packs[u]
            assert abs(row['joules']-power[packs[u]])<tol and row['joules']>=c.safe_j-tol
            landed[u]=t;positions[u]=c.base_m;airborne+=t-launch[k]
            returns.append(t);land_times[k]=t
            excess.append(row['joules']-c.safe_j)
        elif e=='service_queue':
            assert u not in depot
            depot[u]=t;queue_peak=max(queue_peak,len(depot))
            assert row['queue_depth']==len(depot)
        elif e=='swap_start':
            p=row['replacement_pack'];spares.remove(p)
            assert abs(power[p]-real)<tol and u not in swaps
            service_wait.append(t-depot.pop(u));swaps[u]=(t,p)
            assert len(swaps)<=c.service.swap_bays
        elif e=='swap_done':
            start,p=swaps.pop(u);assert abs(t-start-c.service.swap_s)<tol
            assert packs[u]==row['removed_pack']
            packs[u]=p;first_ready[u]=t+c.service.turnaround_s
        elif e=='charge_start':
            p=row['charging_pack']
            assert p not in charges and abs(power[p]-row['starting_j'])<tol
            if u:service_wait.append(t-depot.pop(u))
            charges[p]=t
            assert len(charges)<=c.service.chargers
        elif e=='charge_done':
            p=row['charging_pack']
            assert abs(t-charges.pop(p)-c.service.charge_s)<tol and abs(power[p]+row['added_j']-real)<tol
            power[p]=real
            if not u:spares.add(p)
            else:first_ready[u]=t+c.service.turnaround_s
        elif e=='ready':
            assert abs(first_ready.pop(u)-t)<tol and u not in free and row['pack']==packs[u]
            free.add(u);service_times.append(t-landed.pop(u))
            if k in request_by_key:occupancy.append((launch[k],t))
            if u>a:spare_busy.append((launch[k],t))
        elif e=='deadline':
            assert abs(t-D)<tol
        elif e in ('skip','own_fallback','review','negotiation','clock','release','assist','alternative'):
            pass
        else:raise ValueError(e)
    assert not (onroute or swaps or charges or flight_end or ack_due or landed or depot)
    assert len(free)==n and len(spares)==c.service.spare_packs and not spares.intersection(packs.values())
    assert len(set(packs.values()))==n and loads==download
    work=0.;count=0;ratios=[];per_grid=[]
    for g,track in world.tracks.items():
        cursor=0;grid_wu=0.
        for i,j in sorted(used[g]):
            assert i>=cursor
            cursor=j;count+=j-i;grid_wu+=track.amount(i,j)
        work+=grid_wu;per_grid.append(grid_wu)
        if track.total>0:ratios.append(grid_wu/track.total)
    assert 0<=count<=world.n and 0<=work<=world.total+tol
    full=count==world.n
    assert abs(work-world.total)>EPS or full
    allreq=[b['t'] for b in request.values()]
    gaps=[];immediate=0
    for q,b in request.items():
        waiting.append(served.get(q,D)-b['t'])
        immediate+=int(q in served and served[q]<=b['t']+EPS)
        gaps.append(resumed.get(q,D)-b['t'])
    busy_s=sum(max(0.,min(D,y)-x) for x,y in occupancy)
    total_standby=sum(max(0.,min(D,y)-x) for x,y in spare_busy)
    k=len(allreq)
    mean_ratio=sum(ratios)/len(ratios)
    # Jain on positive-demand geographical grid service fractions.
    ss=sum(x*x for x in ratios)
    row=dict(active=a,reserve=r,physical=a+r,sorties=sum(sorties.values()),used_airframes=len(sorties),
        retirements=seen['retire'],requests=k,replacements=len(served),immediate=immediate,unserved=k-len(served),
        immediate_prob=immediate/k if k else None,shortage_prob=len(short)/k if k else None,
        shortage_episodes=len(short),any_shortage=int(bool(short)),no_shortage=int(not short),
        any_delayed=int(k>immediate),blocked_requests=len(blocked),blocked_launches=seen['blocked'],
        mean_wait_s=avg(waiting),median_wait_s=median(waiting) if waiting else None,p95_wait_s=quant(waiting,.95),
        censored_waits=k-len(served),peak_occupied=peak(occupancy),peak_simultaneous=max(Counter(allreq).values(),default=0),
        peak_pending=max([sum(req['t']<=tt and served.get(i,D)>=tt for i,req in request.items()) for tt in allreq],default=0),
        reserve_utilization=total_standby/(r*D) if r else None,occupancy_s=busy_s,
        service_queue_peak=queue_peak,service_wait_s=sum(service_wait),mean_service_s=avg(service_times),
        total_wu=world.total,done_wu=work,remaining_wu=max(0.,world.total-work),tasks_done=count,tasks_total=world.n,
        work_pct=100*work/world.total,full=int(full),completion_s=finished if full else None,capped_s=finished if full else D,
        last_landing_s=max(returns,default=0.),productive_s=productive,energy_j=cost,energy_per_wu=cost/work if work else None,
        preservation_j=preserve,bytes=byte_count,uploads=seen['ack'],upload_failures=seen['failure'],skips=seen['skip'],
        restored=seen['load'],handoff_misses=seen['own_fallback'],deferred=deferred,deferred_same_id=same_id,
        deferred_restored=restored,violations=sum(x< -tol for x in excess),duplicate_tasks=0,
        interruption_s=sum(gaps),unresolved_gaps=k-len(resumed),travel_s=base_travel,
        utilization=productive/(n*D),worst_grid_pct=100*min(ratios),jain=sum(ratios)**2/(len(ratios)*ss) if ss else None,
        imbalance=(sum((x-mean_ratio)**2 for x in ratios)/len(ratios))**.5,
        grid_pct='|'.join(f'{x*100:.8f}' for x in ratios))
    if details:
        return row,dict(request_s=allreq,retired=retired,wait_s=waiting,occupied=occupancy,service_s=service_times,
            wait_censored=[i not in served for i in request],initial=[t for u,s,t in retired if s==1 and u<=a])
    return row
