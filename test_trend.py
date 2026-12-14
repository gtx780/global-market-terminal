import unittest, json
from datetime import datetime, timedelta
from pathlib import Path
from trend import analyze, refresh, grade, risk

class Tests(unittest.TestCase):
    def setUp(self):
        snapshot=json.loads(Path('site/data.json').read_text())
        self.now=datetime.fromisoformat(snapshot['updated'])
        self.data=snapshot['trends']

    def test_rebuild(self):
        for market,t in self.data.items():
            self.assertEqual(t, analyze(t['series'],market,self.now,t['source']))
            prices=[r[1] for r in t['series']]
            for period,average in t['ma'].items():
                n=int(period)
                self.assertAlmostEqual(average,sum(prices[-n:])/n,places=3)
            for h in t['horizons'].values():
                peak=max(prices[-h['window']:])
                self.assertAlmostEqual(h['drawdown'],prices[-1]/peak-1)
                self.assertAlmostEqual(h['score'],sum(h['components'].values())/len(h['components']),delta=.06)
                self.assertTrue(0<=h['score']<=100)

    def test_intraday(self):
        for k,t in self.data.items():
            cutoff=datetime.fromisoformat(t['asof']+('T05:00:00+00:00' if k=='台股' else 'T18:00:00+00:00'))
            self.assertEqual(analyze(t['series'],k,cutoff,t['source'])['asof'],t['series'][-2][0])

    def test_short_or_missing(self):
        t=self.data['台股']
        self.assertEqual(refresh(t['series'][-200:],'台股',self.now,'',None),{'status':'missing'})
        self.assertEqual(refresh([],'台股',self.now,'',t),dict(t,status='stale'))
        self.assertEqual(analyze(t['series'],'台股',self.now+timedelta(days=10),'')['status'],'stale')

    def test_boundaries(self):
        self.assertEqual(list(map(grade,[0,20,40,60,80,100])),['強勢空頭','偏空','震盪中性','偏多','強勢多頭','強勢多頭'])
        self.assertEqual(list(map(risk,[0,.05,.10,.20])),['低','中','高','極高'])
if __name__=='__main__':unittest.main()
