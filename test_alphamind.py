import unittest
from alphamind import market,simulate
class TestEngine(unittest.TestCase):
 def test_determinism(self):
  self.assertEqual(market(42),market(42))
  self.assertNotEqual(market(42),market(43))
 def test_flat_costs(self):
  p=[[100.]*3 for _ in range(50)]
  r=simulate(p,"equal_weight",initial=10000)
  self.assertLess(r["final_mark"],10000)
  self.assertEqual(r["final_net_liquidation"],r["final_mark"]-r["estimated_exit_cost"])
 def test_cash(self):
  r=simulate(market(1),"cash")
  self.assertEqual(r["final_mark"],100000)
  self.assertEqual(r["trade_count"],0)
 def test_prefix(self):
  p=market(42)
  a=simulate(p[:101]); b=simulate(p[:151])
  self.assertEqual(a["curve"],b["curve"][:len(a["curve"])])
  self.assertEqual(a["trades"],[x for x in b["trades"] if x[0]<=100])
if __name__=="__main__": unittest.main()
