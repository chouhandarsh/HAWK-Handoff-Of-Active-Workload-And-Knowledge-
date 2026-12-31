import unittest,sys,copy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from reserve import *
from scipy.stats import poisson
from inference import lower,boot,contrast,pd
from reconcile import audit,peak

def control(**kwargs):
    args=dict(area_m=[100,300],base_m=[50,0],grid_shape=[1,1],camera_footprint_m=[100,100],
        cross_overlap=0.,along_overlap=0.,turn_90_s=0.,deadline_s=180,endurance_s=80.,
        initial_active=1,physical_fleet=1,power_w={key:100. for key in BASE['power_w']},
        buildings={'density_per_km2':0},service={'mode':'charge','chargers':1,'spare_packs':0,'charge_s':30.})
    args.update(kwargs)
    return Map('default',3000123,make_config(**args))

class Checks(unittest.TestCase):
    def test_quantile(self):
        for i in range(401):
            for p in [.9,.95,.99]:
                self.assertEqual(g7(i/10,p),poisson.ppf(p,i/10))
        self.assertEqual(g8(5,.8),7)
        self.assertEqual(g8(0,1,2),2)
        with self.assertRaises(ValueError):g8(4,0)
    def test_fallback(self):
        w=control()
        for status in ['ok','offline','failed']:
            r=record_run(Mission(w,1,0,link=Link(status=status)),'control')
            a=verify_record(w,r)
            self.assertEqual((a['tasks_done'],a['full'],a['sorties'],a['deferred_same_id'],a['used_airframes']),(3,1,2,1,1))
            self.assertEqual(a['shortage_episodes'],1)
            self.assertEqual(a['restored'],int(status=='ok'))
            self.assertEqual(a['upload_failures'],2*int(status=='failed'))
            self.assertEqual(a['skips'],2*int(status=='offline'))
            self.assertEqual(a['violations'],0)
    def test_original_timeline(self):
        w=control()
        for r,t in [(0,105.),(1,60.)]:
            row=verify_record(w,record_run(Mission(w,1,r,link=Link(payload='')),'test'))
            self.assertAlmostEqual(row['completion_s'],t)
            self.assertEqual(row['energy_j'],10000.)
    def test_zero_capacity(self):
        w=control(endurance_s=5)
        row=verify_record(w,record_run(Mission(w,1,2),'test'))
        self.assertEqual(row['sorties'],0);self.assertEqual(row['full'],0)
    def test_deadline(self):
        for deadline,tasks in [(25,2),(24.99,1),(100,2)]:
            w=control(deadline_s=deadline)
            row=verify_record(w,record_run(Mission(w,1,0),'test'))
            self.assertEqual(row['tasks_done'],tasks)
            self.assertEqual(row['full'],0)
    def test_batch(self):
        w=control(area_m=[200,300],grid_shape=[2,1],base_m=[100,0])
        row=verify_record(w,record_run(Mission(w,2,1),'test'))
        self.assertEqual(row['peak_simultaneous'],2)
        self.assertEqual(row['shortage_episodes'],1)
        self.assertEqual(row['physical'],3);self.assertEqual(row['sorties'],4)
        self.assertEqual(peak([(0,2),(2,4)]),1)
    def test_corruption(self):
        w=Map('default',3000000)
        record=record_run(Mission(w,6,2),'test')
        for event,key in [('assign','pack'),('work','joules'),('work','lo'),('recover','save_j'),('charge_done','added_j'),('swap_done','removed_pack')]:
            bad=copy.deepcopy(record)
            next(x for x in bad['log'] if x['e']==event)[key]+=1
            with self.assertRaises(AssertionError):verify_record(w,bad)
    def test_grouping(self):
        self.assertAlmostEqual(lower(100,100),.05**.01)
        self.assertEqual(boot([3,3,3],1),(3.,3.))
        df=pd.DataFrame({'seed':[0,1,2],'x':[1,0,1]})
        self.assertEqual(contrast(df,df.iloc[::-1],['x'],['x'],1,{})[0]['difference'],0)
        with self.assertRaises(AssertionError):contrast(df,df.iloc[:2],['x'],['x'],1,{})
    def test_coverage(self):
        for name in ('default','six','nine'):
            w=Map(name,3000123)
            self.assertAlmostEqual(union_area([footprint(x.center,w.c) for x in w.world.cells]),w.c.area_m[0]*w.c.area_m[1])
            self.assertEqual(set(k for t in w.tracks.values() for k in t.keys),set(w.world.tasks))
            for a in [2,4,6,8]:
                for r in [0,2,12]:
                    row=verify_record(w,record_run(Mission(w,a,r),'test'))
                    self.assertLessEqual(row['used_airframes'],a+r)
                    self.assertEqual(row['duplicate_tasks'],0)
if __name__=='__main__':unittest.main()
