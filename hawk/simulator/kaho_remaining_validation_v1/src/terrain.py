"""Geographic camera-centre routes. Build once per seed, share only immutable inputs."""
from dataclasses import dataclass, replace, asdict
from pathlib import Path
from math import dist,ceil,fsum
from bisect import bisect_right
from functools import lru_cache
import sys, json, hashlib, csv
import orjson, zstandard

ROOT=Path(__file__).resolve().parents[1]
ARCH=ROOT.parent
PARENT=ROOT.parents[2]
P0=ARCH/'kaho_mission_v1'
KT=PARENT/'results/knowledge_transfer'
def sha(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def read(path): return orjson.loads(Path(path).read_bytes())
def write(path,data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(orjson.dumps(data,option=orjson.OPT_INDENT_2|orjson.OPT_SORT_KEYS|orjson.OPT_NON_STR_KEYS))
def csvout(path,rows,keys=None):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('w',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,keys or list(rows[0]));w.writeheader();w.writerows(rows)
def packed(path,data):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    tmp=path.with_suffix('.part')
    tmp.write_bytes(zstandard.ZstdCompressor(level=3).compress(orjson.dumps(data,option=orjson.OPT_NON_STR_KEYS)))
    tmp.replace(path)
def unpack(path):
    return orjson.loads(zstandard.ZstdDecompressor().decompress(Path(path).read_bytes()))
evidence=read(P0/'results/raw/configuration_and_provenance.json')['evidence']
for module in ['config','battery','cells','geography','grids','routes','servicing','uav']:
    assert sha(P0/'src'/(module+'.py'))==evidence['source_sha256'][module+'.py']
assert sha(P0/'configs/default.yaml')==evidence['configuration_sha256']
sys.path.insert(1,str(P0/'src'))
from config import configuration,override,load
from geography import make_world
from routes import lawnmower
from battery import Pack
from servicing import ServiceCenter
from cells import union_area,footprint
BASE=load(P0/'configs/default.yaml')
SCENARIOS=read(ROOT/'configs/scenarios.json')
MEASURED=read(KT/'summary.json')
EPS=1e-8
def make_config(setting='default',**changes):
    raw=override(override(BASE,SCENARIOS[setting]),changes)
    # Phase 0 enforces the old one-aircraft/grid restriction at parse time only.
    # The route partition below checks the actual number of nonempty teams.
    a=raw['initial_active']
    c=configuration({**raw,'initial_active':min(a,raw['grid_shape'][0]*raw['grid_shape'][1])})
    assert 0<a<=c.physical_fleet
    return replace(c,initial_active=a)
@dataclass(frozen=True)
class Link:
    payload:str='light'
    mbps:float=10.
    status:str='ok'
    @property
    def size(self):
        return MEASURED['sizes']['full_bytes' if self.payload=='full' else 'payload_bytes'] if self.payload else 0
    @property
    def ser(self):
        return MEASURED['median_ms']['full_serialize_ms' if self.payload=='full' else 'serialize_ms']/1000 if self.payload else 0.
    @property
    def wire(self): return 8*self.size/(self.mbps*1e6)
    @property
    def save(self): return self.ser+self.wire
    @property
    def receive(self):
        if not self.payload:return 0.
        t=MEASURED['median_ms']
        return self.wire+(t['full_deserialize_ms'] if self.payload=='full' else t['deserialize_ms']+t['restore_ms'])/1000
    def energy(self,c): return self.ser*c.power_w['hover']+self.wire*c.power_w['communication']
    def rxenergy(self,c):return self.wire*c.power_w['communication']+(self.receive-self.wire)*c.power_w['hover']
def rate(setting):return {'rate05':.5,'rate20':20.}.get(setting,10.)
@dataclass(slots=True)
class Leg:
    grid:int
    lo:int
    hi:int
    end:int
    t:float
    ready:float
    arrival:float
    finish:float
    start_j:float
    left_j:float
    source:tuple
    point:tuple
    reason:str
    workload:float
    progress:float
    productive:float
    receive:float
    receive_j:float
    version:str
    kind:str
    request:int=0
    token:int=0

class Track:
    """Index by ordered task. Slice [lo,hi) includes all interior connectors.
    A new strip may start directly at its first camera centre. Other cuts resume
    at the preceding observation and traverse the original connector."""
    def __init__(self,c,w,g,ops):
        self.c=c;self.g=g
        self.keys=[];self.entry=[];self.points=[];self.segments=[];self.offset=[]
        self.seconds=[0.];self.joules=[0.];self.survey=[0.];self.wu=[0.];self.area=[0.]
        self.required=[];self.strips=[];self.strip_start=set();self.op0=[]
        block=[];column=None
        self.counts={}
        for op in ops:
            block.append(op)
            if not op.task: continue
            task=w.tasks[op.task];pos=len(self.keys)
            col=int(task.cell.split(':')[1])
            if col!=column:
                self.strips.append(pos);self.strip_start.add(pos);column=col
            self.keys.append(task.id);self.points.append(op.end)
            self.segments.append(tuple(block))
            for b in block: self.counts[b.kind]=self.counts.get(b.kind,0.)+b.seconds
            skip=block[:-1] if pos in self.strip_start else []
            self.op0.append(len(skip))
            self.entry.append(block[len(skip)].start)
            self.offset.append((self.seconds[-1]+fsum(v.seconds for v in skip),
                                self.joules[-1]+fsum(v.seconds*c.power_w[v.power_mode] for v in skip)))
            self.seconds.append(self.seconds[-1]+fsum(v.seconds for v in block))
            self.joules.append(self.joules[-1]+fsum(v.seconds*c.power_w[v.power_mode] for v in block))
            self.survey.append(self.survey[-1]+fsum(v.seconds for v in block if v.kind in ('scan','observation')))
            self.wu.append(self.wu[-1]+task.weight_wu)
            self.area.append(self.area[-1]+self.seconds[-1]*task.weight_wu)
            self.required.append(self.joules[-1]+self.ret(op.end))
            block=[]
        self.n=len(self.keys);self.strips.append(self.n)
        self.total=self.wu[-1]
        assert self.n and all(b>=a-EPS for a,b in zip(self.required,self.required[1:]))
        # Monotonicity inside a segment follows from power/speed >= return power/speed.
        assert c.power_w['survey']/c.survey_speed_mps>=c.power_w['travel']/c.travel_speed_mps
    def ret(self,point):return dist(point,self.c.base_m)*self.c.power_w['travel']/self.c.travel_speed_mps
    def amount(self,lo,hi):return self.wu[hi]-self.wu[lo]
    def cut(self,k):
        # Balanced by available preflight task weight. No inter-grid ordering.
        cuts=[0]
        for j in range(1,k):
            idx=bisect_right(self.wu,j*self.total/k)
            idx=min(range(max(0,idx-1),min(self.n,idx)+1),key=lambda x:abs(self.wu[x]-j*self.total/k))
            cuts.append(max(cuts[-1]+1,min(self.n-(k-j),idx)))
        return cuts+[self.n]
    def plan(self,lo,hi,now,source,joules,save_j,kind='initial',ready=None,rx=0.,rxj=0.,version='',fixed=0.,deadline=None):
        c=self.c;d=c.deadline_s if deadline is None else deadline
        assert 0<=lo<hi<=self.n
        if ready is None: ready=now
        travel=dist(source,self.entry[lo])/c.travel_speed_mps
        arrival=ready+travel+rx
        left=joules-travel*c.power_w['travel']-rxj
        s0,e0=self.offset[lo]
        limit=left+e0-save_j-c.safe_j
        energy_end=bisect_right(self.required,limit+EPS,lo,hi)
        time_end=bisect_right(self.seconds,d-arrival+s0+EPS,lo+1,hi+1)-1
        if fixed:
            # Stop at a current task boundary that reaches the additional cutoff.
            if left<=fixed*c.capacity_j+EPS: return None
            energy_end=min(energy_end,bisect_right(self.joules,left+e0-fixed*c.capacity_j-EPS,lo+1,hi+1))
        end=min(time_end,energy_end,hi)
        if end<=lo:return None
        reason='complete' if end==hi else 'battery' if energy_end<time_end else 'deadline'
        duration=self.seconds[end]-s0
        remain=left-(self.joules[end]-e0)
        assert remain>=self.ret(self.points[end-1])+c.safe_j+save_j-1e-5
        gain=self.amount(lo,end)
        progress=(d-arrival+s0)*gain-(self.area[end]-self.area[lo])
        return Leg(self.g.id,lo,hi,end,now,ready,arrival,arrival+duration,joules,remain,source,self.points[end-1],reason,
                   gain,progress,self.survey[end]-self.survey[lo],rx,rxj,version,kind)
    def operations(self,lo,end):
        for i in range(lo,end):
            yield from self.segments[i][self.op0[lo] if i==lo else 0:]
    def task_time(self,leg,i):
        return leg.arrival+self.seconds[i+1]-self.offset[leg.lo][0]

class Map:
    def __init__(self,setting,seed,c=None):
        self.setting=setting;self.seed=seed;self.c=c or make_config(setting)
        w=self.world=make_world(self.c,seed)
        ops=lawnmower(w,self.c)
        self.tracks={g.id:Track(self.c,w,g,ops[g.id]) for g in w.grids}
        self.total=fsum(t.total for t in self.tracks.values())
        self.n=len(w.tasks)
        assert sum(t.n for t in self.tracks.values())==self.n
        self.digest=hashlib.sha256(orjson.dumps([(k,t.grid,t.point,t.weight_wu) for k,t in w.tasks.items()])).hexdigest()
    def teams(self,a,equal=False):
        # At least one local route per grid. Unstarted routes wait when a < M.
        counts={g:1 for g in self.tracks}
        for _ in range(a-len(counts)):
            g=max(counts,key=lambda j:((1 if equal else self.tracks[j].total)/counts[j],-j))
            counts[g]+=1
        return counts
    def split(self,a,equal=False):
        result=[]
        for g,n in self.teams(a,equal).items():
            cuts=self.tracks[g].cut(n)
            result.extend((g,x,y) for x,y in zip(cuts,cuts[1:]))
        return result
