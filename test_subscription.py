import unittest,datetime as dt
from subscription_normalize import codex_snapshot,claude_snapshot,daily_token_buckets
class SubscriptionTests(unittest.TestCase):
    def test_codex_scoped_metadata(self):
        now=dt.datetime(2026,12,25,12,tzinfo=dt.timezone.utc);t=now.timestamp()
        b={'limitId':'codex','primary':{'usedPercent':25,'windowDurationMins':300,'resetsAt':t+7200},'secondary':{'usedPercent':42,'windowDurationMins':10080,'resetsAt':t+100000}}
        x=codex_snapshot({'rateLimits':b,'rateLimitsByLimitId':{'codex':b},'email':'private'},'Plus',now)
        self.assertEqual([w['remaining_percent'] for w in x['windows']],[75,58]);self.assertNotIn('email',x)
        self.assertEqual(len(codex_snapshot({'rateLimits':b},'Plus',now)['windows']),2)
        with self.assertRaises(ValueError):codex_snapshot({'rateLimitsByLimitId':{'gateway':b}},'Plus',now)
    def test_claude(self):
        now=dt.datetime(2026,12,25,12,tzinfo=dt.timezone.utc);t=now.timestamp()
        x=claude_snapshot({'rate_limits':{'five_hour':{'used_percentage':12.5,'resets_at':t+1200},'seven_day':{'used_percentage':60,'resets_at':t+3600}},'session':'discarded'},'Pro',now)
        self.assertEqual([w['remaining_percent'] for w in x['windows']],[87.5,40]);self.assertNotIn('session',x)
    def test_tokens(self):
        self.assertIsNone(daily_token_buckets({}))
        self.assertEqual(daily_token_buckets({'dailyUsageBuckets':[{'startDate':'2026-12-25','tokens':100}]}),[{'date':'2026-12-25','tokens':100}])
        with self.assertRaises(ValueError):daily_token_buckets({'dailyUsageBuckets':[{'startDate':'2026-12-25','tokens':True}]})
if __name__=='__main__':unittest.main()
