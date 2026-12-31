import unittest,tempfile
from physical import *
from check_states import compare
from reference import reference
from audit import audit
import orjson,zstandard

class RetirementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seed=1100000
        cls.world=make_world(CFG,cls.seed)
    def execute(self,case='nominal',arm='Dynamic'):
        return Physical(self.world,ARMS[arm],self.seed,**STRESS[case]).run()
    def test_boundary_and_random(self):
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(compare(Path(td),500)['failures'],0)
    def test_parity(self):
        for arm,p in ARMS.items():
            original=RetirementMission(CFG,self.world,p,LINK,self.seed).run()
            self.assertEqual(strip(self.execute(arm=arm).log.rows),original.log.rows)
    def test_fixed(self):
        self.assertEqual(self.execute(arm='20').completed,self.execute().completed)
    def test_surprise(self):
        a=self.execute()
        b=self.execute('return_120')
        self.assertEqual(strip(a.log.rows),strip(b.log.rows))
        self.assertGreater(primary(b)['violations'],primary(a)['violations'])
    def test_depletion(self):
        m=self.execute('timeout_600')
        self.assertTrue(m.lost)
        self.assertFalse(m.bs_cache)
        self.assertEqual(len(m.lost),primary(m)['failed'])
    def test_skipped(self):
        r=primary(self.execute('known_outage'))
        self.assertEqual(r['ack'],0)
        self.assertEqual(r['skipped'],r['retirements'])
    def test_reconstruct(self):
        for case in STRESS:
            m=self.execute(case)
            with tempfile.TemporaryDirectory() as td:
                p=Path(td)/'tmp'
                p.write_bytes(zstandard.ZstdCompressor().compress(orjson.dumps(m.log.rows)))
                self.assertEqual(audit(p,self.world,CFG,STRESS[case],primary(m))[0],len(m.log.rows))
