"""Save the deterministic checks as replayable evidence apart from mission samples."""
from campaign import *
from dispatch import Mission
import sys
sys.path.append(str(ROOT/'tests'))
from test_reserve import control

def controls():
    results=[]
    for name,a,r,status,kwargs in [
        ('ready',1,1,'ok',{}),('recycled',1,0,'ok',{}),('no_link',1,0,'offline',{}),
        ('verification_failure',1,0,'failed',{}),('deadline',1,0,'ok',dict(deadline_s=100)),
        ('simultaneous',2,1,'ok',dict(area_m=[200,300],grid_shape=[2,1],base_m=[100,0])),
        ('blocked',1,0,'ok',dict(endurance_s=5))]:
        w=control(**kwargs)
        rec=record_run(Mission(w,a,r,link=Link(status=status)),name)
        file=path(3)/'controls'/(name+'.json')
        write(file,dict(config=asdict(w.c),record=rec))
        results.append(verify_record(w,read(file)['record']))
    csvout(path(3)/'controls/summary.csv',results)
if __name__=='__main__':controls()
