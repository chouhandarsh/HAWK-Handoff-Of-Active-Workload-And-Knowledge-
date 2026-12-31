import unittest
from auction import auction
class Examples(unittest.TestCase):
    def test_insertion(self):
        a,b=('a',),('b',)
        result,_=auction([1],{1:{():0,a:4,b:2,('a','b'):5,('b','a'):7}})
        self.assertEqual(result[1],('b','a'))

    def test_outbid_and_rebid(self):
        # 1 bids 4 for A, then 2 for B. 2 wins A at 5.
        # 1 must release its dependent B bid and bid 3 for B alone.
        routes,stats=auction([1,2],{1:{():0,('a',):4,('b',):3,('a','b'):6},
                                     2:{():0,('a',):5}})
        self.assertEqual(routes,{1:('b',),2:('a',)})
        self.assertEqual(stats['rounds'],2)
        self.assertGreater(stats['bytes'],0)

    def test_tie_and_unreachable(self):
        menu={():0,('a',):1}
        routes,stats=auction([1,2,3],{1:menu,2:menu,3:{():0}})
        self.assertEqual(routes,{1:('a',),2:(),3:()})
        self.assertLessEqual(stats['rounds'],2)
    def test_empty(self):
        self.assertEqual(auction([],{} )[0],{})

