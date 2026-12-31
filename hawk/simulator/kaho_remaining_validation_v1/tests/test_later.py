import sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from integrated import *
class Later(unittest.TestCase):
    def test_controls(self):
        self.assertIsNone(bargain([[0,1],[0,1]],1,[1,1]))
        self.assertEqual(bargain([[0,1],[0,1]],2)[3],(1,1))
        self.assertEqual(bargain([[0,1],[0,1]],1)[0],0)
        self.assertEqual(bargain([[0],[0,1]],4)[3],(0,1))
        self.assertEqual(bargain([[1,2,5],[1,2,3]],3)[3],(2,1))
        self.assertEqual(bargain([[1,2,5],[1,2,3]],0)[3],(0,0))
    def test_operational(self):
        for s in ['default','short','heterogeneous','clustered','long','limited','six']:
            w=Map(s,6100999)
            for arm in ['G','I','H','Max','F','E','J20','J30','D']:
                r=trial(w,arm,len(w.tracks),2)
                z=verify_record(w,r)
                self.assertEqual(z['physical'],len(w.tracks)+2)
                self.assertEqual(z['violations']+z['duplicate_tasks'],0)
                self.assertLessEqual(z['tasks_done'],w.n)
                self.assertLessEqual(z['capped_s'],w.c.deadline_s)
                if arm=='G':base=r['log']
                if arm in ['I','J20']:self.assertEqual(base,r['log'])
    def test_active(self):
        w=Map('default',4100999)
        records,grids=trials(w)
        self.assertEqual(sum(x['exact'] for x in grids),min(r['active'] for r in records if r['arm']=='static' and verify_record(w,r)['full']))
    def test_fairness(self):
        for s in ['short','long','heterogeneous','default']:
            w=Map(s,5100999)
            for b in (1,2,4):
                plan,stats=allocation(w,b,'Nash')
                self.assertEqual(stats['objective'],stats['optimal_product'])
                self.assertLessEqual(len(plan),len(w.tracks)+b)
                self.assertEqual(sum(j-i for g,i,j in plan),w.n)
