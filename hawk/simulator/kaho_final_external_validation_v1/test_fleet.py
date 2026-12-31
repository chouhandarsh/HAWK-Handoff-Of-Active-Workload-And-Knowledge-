import unittest
from fleet import Map,trial_ext,verify_record,auction

class Check(unittest.TestCase):
    def test_suffix_conflict_and_infeasibility(self):
        routes,cost=auction([1,2,3],{1:{():0,(7,):3},2:{():0,(7,):4},3:{():0}})
        self.assertEqual(routes,{1:(),2:(7,),3:()})
        self.assertLess(cost['rounds'],10)
        self.assertEqual(len({x for r in routes.values() for x in r}),1)
    def test_unchanged_safety_and_identity(self):
        for arm in ('CBBA','greedy'):
            for n,a in [(4,4),(9,2),(12,3),(16,12)]:
                w=Map('short',7099111)
                r,z=trial_ext(w,arm,a,n)
                self.assertEqual(z['physical'],n)
                self.assertEqual(z['violations'],0)
                self.assertEqual(z['duplicate_tasks'],0)
                self.assertEqual(verify_record(w,r)['tasks_done'],z['tasks_done'])
if __name__=='__main__':unittest.main()
