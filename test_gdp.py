import json, unittest
from datetime import date
from pathlib import Path
from copy import deepcopy
from gdp import evaluate,calculate

class GDP(unittest.TestCase):
    def setUp(self):
        self.today=date(2026,12,14)
        self.extra={'台灣GDP官方':dict(status='seed',asof='2026-11-27',
            source='https://eng.dgbas.gov.tw/News_Content.aspx?n=4438&s=236907',
            value={'2026':13.28,'2027':6.51}),
            'FED SEP':dict(status='seed',asof='2026-12-09',
            source='https://www.federalreserve.gov/monetarypolicy/fomcprojtabl20261209.htm',
            value={'GDP':{'2026':2.9,'2027':2.5,'2028':2.2}})}
    def test_official(self):
        _,x=evaluate(self.extra,{},self.today)
        self.assertEqual(x['台股']['score'],-.909)
        self.assertEqual(x['美股']['score'],-.01)
    def test_repeat(self):
        book,x=evaluate(self.extra,{},self.today)
        self.assertEqual((book,x),evaluate(self.extra,{'gdp_archive':book},self.today))
    def test_revision(self):
        book,x=evaluate(self.extra,{},self.today)
        self.extra['台灣GDP官方'].update(asof='2026-12-14',value={'2026':13.28,'2027':6.04})
        _,new=evaluate(self.extra,{'gdp_archive':book},self.today)
        self.assertEqual(new['台股']['revision'],-.47)
    def test_missing(self):
        _,x=evaluate(self.extra,{'gdp_archive':{}},self.today)
        self.assertIsNone(x['台股']['revision'])
        self.assertAlmostEqual(x['台股']['score'],(.2*3.51-.4*6.77)/1.2)
    def test_rollover(self):
        book,_=evaluate(self.extra,{},self.today)
        _,x=evaluate(self.extra,{'gdp_archive':book},date(2027,1,1))
        self.assertIsNone(x['美股']['revision'])
        self.assertNotIn('台股',x)
    def test_imf(self):
        self.extra['台灣GDP官方']['status']='stale'
        self.extra['台美全年GDP預測']=dict(status='ok',value={'TWN 2026':10.7,'TWN 2027':4.3})
        _,x=evaluate(self.extra,{},self.today)
        self.assertIsNone(x['台股']['revision'])
    def test_momentum(self):
        self.assertLess(calculate(13.28,6.51,3,6.04)['score'],calculate(11.05,6.51,3,6.04)['score'])
if __name__=='__main__':unittest.main()
