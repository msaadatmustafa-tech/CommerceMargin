import unittest
from decimal import Decimal as D
from commerce_margin import calc,FIELDS
class Tests(unittest.TestCase):
    def row(self,**kw):
        r=dict(zip(FIELDS,['A',100,40,10,0,0,10,5,0,0,0,20])); r.update(kw); return r
    def test_base(self):
        r=calc(self.row()); self.assertEqual(r['expected_profit'],'35.00'); self.assertEqual(r['break_even_price'],'58.83'); self.assertEqual(r['target_price'],'76.93'); self.assertEqual(r['stress_profit'],'30.00')
    def test_returns(self): self.assertEqual(calc(self.row(return_pct=10,return_shipping=5,recover_cost_pct=100))['expected_profit'],'28.50')
    def test_impossible(self): self.assertEqual(calc(self.row(fee_pct=100))['break_even_price'],'')
    def test_invalid(self):
        for v in [-1,101,'NaN']:
            with self.assertRaises(ValueError): calc(self.row(fee_pct=v))
    def test_loss(self): self.assertEqual(calc(self.row(price=20))['status'],'LOSS')
    def test_full_return(self): self.assertEqual(calc(self.row(return_pct=100))['expected_margin_pct'],'')
if __name__=='__main__': unittest.main()
