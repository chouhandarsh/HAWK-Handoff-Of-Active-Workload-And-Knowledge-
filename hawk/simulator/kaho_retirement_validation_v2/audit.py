"""Independent reconstruction from compressed event records. Does not call a controller."""
import math, orjson, zstandard as zstd
from collections import Counter
from pathlib import Path

def read_events(path):
    return orjson.loads(zstd.ZstdDecompressor().decompress(Path(path).read_bytes()))

def audit(path,world,c,shock,row):
    rows=read_events(path)
    cap=shock.get('cap',1.)*c.capacity_j
    packs={p:cap for p in range(1,c.physical_fleet+c.service.spare_packs+1)}
    flying,active,retired,done,lost,bad,usable={},{},set(),set(),set(),set(),set()
    counts=Counter()
    land=[]; excess=[]; energy=productive=0.; last=0.; now=0.; paid=set(); charged=set(); queue=set()
    for i,r in enumerate(rows):
        t,u,s,e,p=r['time_s'],r['uav'],r['sortie'],r['event'],r['pack']
        assert t>=last and i==r['seq']
        last=t
        counts[e]+=1
        k=(u,s)
        if e in ('initial_grid_dispatch','replacement_dispatch'):
            assert u not in flying and p not in flying.values() and abs(packs[p]-cap)<1e-6
            flying[u]=p
        if e=='op_start':
            assert flying[u]==p and u not in active
            active[u]=r
        elif e in ('op_end','depleted'):
            begin=active.pop(u)
            duration=t-begin['time_s']
            kind=begin['kind']
            assert begin['sortie']==s and begin['pack']==p and kind==r['kind']
            extra=shock.get('delay',0) if kind=='upload' else 0.
            factor=shock.get('mult',1) if kind=='return' else shock.get('power',1) if kind=='upload' else 1.
            watts=begin['power_w']*factor
            expected=min(begin['duration_s']+extra,packs[p]/watts)
            assert abs(duration-expected)<1e-7
            cost=duration*watts
            packs[p]-=cost
            energy+=cost
            if kind in ('scan','observation'): productive+=duration
            if packs[p]<c.safe_j-1e-5: bad.add(k)
            if packs[p]<cap*c.safety_fraction-1e-5: usable.add(k)
            if e=='depleted':
                assert abs(packs[p])<1e-5
                lost.add(u);flying.pop(u)
            else:
                assert math.dist((r['x_m'],r['y_m']),begin['end'])<1e-7
                if begin['task']: paid.add((k,begin['task'],t))
        elif e=='charge_start':
            assert r['charging_pack'] not in charged
            charged.add(r['charging_pack'])
        elif e=='charge_done':
            key=r['charging_pack'];charged.remove(key)
            assert abs(packs[key]+r['true_added_j']-cap)<1e-5
            packs[key]=cap
        elif e=='task_done':
            task=r['task']
            assert task not in done and t<=c.deadline_s+1e-8 and world.tasks[task].grid==r['grid']
            assert math.dist((r['x_m'],r['y_m']),world.tasks[task].point)<1e-7
            paid.remove((k,task,t));done.add(task);now=t
        elif e=='battery_retirement':
            assert k not in retired
            retired.add(k)
        elif e=='land':
            assert flying.pop(u)==p and math.dist((r['x_m'],r['y_m']),c.base_m)<1e-7
            land.append(k)
            if k in retired: excess.append(packs[p]-c.safe_j)
        elif e=='service_queue': queue.add(u)
        elif e=='ready': queue.remove(u)
        if p is not None: assert abs(packs[p]-r['true_j'])<1e-5,(e,p,packs[p],r,shock)
    assert not (flying or active or paid or charged or queue)
    nr=len(retired)
    assert counts['upload_succeeded']+counts['upload_failed']+counts['preservation_skipped']==nr
    assert counts['upload_attempt']==counts['upload_succeeded']+counts['upload_failed']
    full=len(world.tasks)==len(done)
    n=len(land)+len(lost)
    actual=dict(work_pct=100*sum(world.tasks[k].weight_wu for k in done)/sum(q.weight_wu for q in world.tasks.values()),
        productive_s=productive,retired_excess_j=sum(excess)/len(excess) if excess else None,full=int(full),
        completion_s=now if full else None,safe_full=int(full and not bad),violations=len(bad),usable_fraction_violations=len(usable),
        any_violation=int(bool(bad)),retirements=nr,lost=len(lost),return_pct=100*len(land)/n,sorties=n,
        ack=counts['upload_succeeded'],failed=counts['upload_failed'],skipped=counts['preservation_skipped'],
        preserve_pct=100*counts['upload_succeeded']/nr if nr else None,reserve_deployments=counts['replacement_dispatch'],
        shortages=counts['reserve_shortage'],energy_j=energy,
        guard_overrides=sum(r['event']=='retirement_decision' and r['mandatory_guard'] and r['stop_trigger']!='fixed' and r['fixed_pct'] is not None for r in rows))
    for key,value in actual.items():
        assert value==row[key] or math.isclose(value,float(row[key]),abs_tol=1e-5,rel_tol=1e-10),(key,value,row[key],path)
    return len(rows),[dict(uav=r['uav'],sortie=r['sortie'],outcome=r['event'],end_s=r['time_s'],remaining_j=r['true_j'],
        retired=int((r['uav'],r['sortie']) in retired),violation=int((r['uav'],r['sortie']) in bad)) for r in rows if r['event'] in ('land','depleted')]
