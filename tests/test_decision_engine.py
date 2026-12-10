import unittest
from decision_engine import compare, csv_rows, evaluate
from pathlib import Path
S='sku,price,unit_cost,outbound_shipping,packaging,fixed_fee,fee_pct,ad_pct,return_pct,return_shipping,recover_cost_pct,target_margin_pct,monthly_units\nA,100,30,10,0,0,10,0,0,0,0,20,10\n'
class DecisionTests(unittest.TestCase):
    def test_known_values(self):
        r=compare(S); x=r['products'][0]['base']; self.assertEqual(x['profit'],'50.00'); self.assertEqual(x['break_even'],'44.45'); self.assertEqual(x['target_price'],'57.15'); self.assertEqual(r['base_monthly_profit'],'500.00')
    def test_shipping_stress(self):
        r=compare(S,{'shipping_multiplier':2}); self.assertEqual(r['monthly_delta'],'-100.00')
    def test_ad_stress(self):
        self.assertEqual(compare(S,{'ad_pct_delta':5})['monthly_delta'],'-50.00')
    def test_fee_credit(self):
        a=compare(S,{'return_pct_delta':50}); b=compare(S,{'return_pct_delta':50,'fee_refund_pct':100}); self.assertEqual(b['products'][0]['scenario']['fees'],'5.00'); self.assertGreater(float(b['monthly_delta']),float(a['monthly_delta']))
    def test_impossible(self):
        x=compare(S,{'return_pct_delta':100})['products'][0]['scenario']; self.assertIsNone(x['break_even']); self.assertIsNone(x['margin_pct']); self.assertEqual(x['decision'],'LOSS')
    def test_duplicate(self):
        with self.assertRaises(ValueError): compare(S+S.splitlines()[1]+'\n')
    def test_bad_scenario(self):
        for v in ['NaN','-1','11','0']:
            with self.subTest(v=v),self.assertRaises(ValueError): compare(S,{'price_multiplier':v})
    def test_nan(self):
        with self.assertRaises(ValueError): compare(S.replace('A,100','A,NaN'))
    def test_zero_units(self):
        self.assertEqual(compare(S.replace(',20,10\n',',20,0\n'))['base_monthly_profit'],'0.00')
    def test_dashboard(self):
        from dashboard import run
        self.assertEqual(run({'csv':S})['sku_count'],1)
