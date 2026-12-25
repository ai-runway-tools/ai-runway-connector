import datetime as dt,unittest
from statusline import render,pace
NOW=dt.datetime(2026,12,25,12,tzinfo=dt.timezone.utc)
def c(pct,left):
    return {'rate_limits':{'five_hour':{'used_percentage':pct,'resets_at':NOW.timestamp()+left}},'session_id':'synthetic-id','transcript_path':'synthetic-path','context_window':{'used_percentage':99},'cost':{'total_cost_usd':99}}
class Test(unittest.TestCase):
    def test_high(self):self.assertIn('pace 120%',render(c(60,9000),'claude','Pro',NOW))
    def test_early(self):self.assertNotIn('pace',render(c(40,17900),'claude','Pro',NOW))
    def test_privacy(self):
        r=render(c(0,9000),'claude','Pro',NOW);self.assertNotIn('synthetic',r);self.assertNotIn('99',r)
    def test_gateway(self):
        r=render({'rate_limits':{'spend_limit':{'used_percentage':104,'resets_at':NOW.timestamp()+3600,'used_usd':500}}},'claude','Enterprise',NOW)
        self.assertEqual(r,'AI Runway | Gateway spend: 104% used; LIMIT')
    def test_reset(self):self.assertIn('unavailable',render(c(90,-1),'claude','Pro',NOW))
    def test_context_only(self):self.assertIn('unavailable',render({'context_window':{'used_percentage':99}},'claude','Pro',NOW))
    def test_antigravity(self):
        r=render({'product':'antigravity','quota':{'gemini-5h':{'remaining_fraction':.5,'reset_time':(NOW+dt.timedelta(hours=2)).isoformat()}}},'antigravity','Pro',NOW)
        self.assertIn('Gemini 5h: 50% used',r)
    def test_bad_objects(self):self.assertIn('unavailable',render({'rate_limits':{'five_hour':[]}},'claude','Pro',NOW))
    def test_limit(self):self.assertEqual(pace(100,3,18000),('LIMIT',None))
