import unittest, datetime as dt, json
from quickstart import demo,snapshot_inputs
class QuickstartTests(unittest.TestCase):
    def setUp(self):
        self.now=dt.datetime(2026,12,25,12,tzinfo=dt.timezone.utc)
        self.payload={"provider":"OpenAI","plan":"Plus","observed_at":self.now.isoformat(),"windows":[{"scope":"ChatGPT Work/Codex","window_minutes":10080,"remaining_percent":28,"reset_after_seconds":259200}]}
    def test_demo(self):
        r=demo();self.assertEqual((r["base_at_reset"],r["high_at_reset"],r["status"]),(74,90,"MONITOR"))
    def test_snapshot(self):
        r=snapshot_inputs({"snapshot":self.payload,"activity_daily_tokens":[{"private":"do not share"}]},self.now)
        self.assertEqual(r["windows"][0],{"window_index":1,"window_length_hours":168.0,"hours_until_reset_at_reading":72.0,"remaining_allowance_percent":28})
        self.assertNotIn("private",json.dumps(r));self.assertNotIn("OpenAI",json.dumps(r))
    def test_stale_future(self):
        for sec in (301,-1):
            with self.assertRaises(ValueError):snapshot_inputs(self.payload,self.now+dt.timedelta(seconds=sec))
    def test_reset(self):
        self.payload["windows"][0]["reset_after_seconds"]=1
        with self.assertRaises(ValueError):snapshot_inputs(self.payload,self.now+dt.timedelta(seconds=1))
    def test_invalid_window(self):
        for key,value in (("remaining_percent",True),("remaining_percent",101),("reset_after_seconds",999999999),("window_minutes",0)):
            updated=dict(self.payload);updated["windows"]=[dict(self.payload["windows"][0],**{key:value})]
            with self.assertRaises(ValueError):snapshot_inputs(updated,self.now)
    def test_duplicate(self):
        self.payload["windows"]*=2
        with self.assertRaises(ValueError):snapshot_inputs(self.payload,self.now)
    def test_unknown_fields(self):
        self.payload["token"]="synthetic example"
        with self.assertRaises(ValueError):snapshot_inputs(self.payload,self.now)
    def test_observed_values(self):
        r=snapshot_inputs(self.payload,self.now+dt.timedelta(seconds=120))
        self.assertEqual(r["reading_age_seconds"],120);self.assertEqual(r["windows"][0]["hours_until_reset_at_reading"],72)
