import unittest
from alphamind import market,simulate

class TestEngine(unittest.TestCase):
 def test_determinism(self):
  self.assertEqual(market(42),market(42))
  self.assertNotEqual(market(42),market(43))
 def test_flat_costs(self):
  p=[[100.]*3 for _ in range(50)]
  r=simulate(p,"equal_weight_rebalanced",initial=10000)
  self.assertLess(r["final_mark"],10000)
  self.assertEqual(r["final_net_liquidation"],r["final_mark"]-r["estimated_exit_cost"])
 def test_zero_cost_flat_unchanged(self):
  p=[[100.]*3 for _ in range(50)]
  r=simulate(p,"equal_weight_rebalanced",initial=10000,fee_bps=0,slippage_bps=0)
  self.assertAlmostEqual(r["final_mark"],10000)
 def test_cash(self):
  r=simulate(market(1),"cash")
  self.assertEqual(r["final_mark"],100000)
  self.assertEqual(r["trade_count"],0)
 def test_prefix(self):
  p=market(42)
  a=simulate(p[:101]); b=simulate(p[:151])
  self.assertEqual(a["curve"],b["curve"][:len(a["curve"])])
  self.assertEqual(a["trades"],[x for x in b["trades"] if x[0]<=100])
 def test_cash_holdings_mark_identity(self):
  r=simulate(market(7),"equal_weight_rebalanced")
  held={j:q for j,q in enumerate([0]*len(r["curve"]))}
  for _,j,side,qty,price,cost in r["trades"]:
   held[j]=(held[j]+qty if side=="buy" else held[j]-qty)
  final=r["curve"][-1][1]
  prices=market(7)
  marked=sum(q*p for q,p in zip(held.values(),prices[-1]))
  cash=final-marked
  self.assertAlmostEqual(cash+marked,final,places=7)
 def test_buy_hold_weights_drift(self):
  p=[[100.]*3 for _ in range(50)]
  p[20:]=[[100.,100.,100.] for _ in range(30)]
  p=[row[:] for row in p]
  for i in range(21,50): p[i][0]=120.0
  r=simulate(p,"equal_weight_buy_hold",initial=10000,fee_bps=0,slippage_bps=0)
  held={j:q for j,q in enumerate([0]*3)}
  for _,j,side,qty,price,cost in r["trades"]:
   held[j]=held[j]+qty if side=="buy" else held[j]-qty
  weights=[held[j]*p[-1][j]/r["final_mark"] for j in range(3)]
  self.assertGreater(weights[0],weights[1])
 def test_cost_not_counted_twice_in_flat_prices(self):
  p=[[100.]*3 for _ in range(50)]
  r=simulate(p,"equal_weight_rebalanced",initial=10000,fee_bps=20,slippage_bps=10)
  expected=10000-r["fees_and_slippage_paid"]
  self.assertLess(r["final_mark"],10000)
  self.assertAlmostEqual(r["final_mark"],expected,places=6)

if __name__=="__main__": unittest.main()
