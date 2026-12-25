"""Synthetic/provisional Antigravity envelope fixtures only. No live agy."""
import datetime as dt
import json
import sys
import unittest
from unittest.mock import patch

import collect_antigravity as ca

NOW = dt.datetime(2026, 12, 25, tzinfo=dt.timezone.utc)
PLAN = "Google AI Pro"
def bucket(ident="gemini-5h", period="5h", fraction=.75, reset_hours=2, **extra):
    return {"id": ident, "name": "Synthetic window", "window": period,
            "remaining_fraction": fraction,
            "reset_time": (NOW + dt.timedelta(hours=reset_hours)).isoformat(), **extra}
def payload(*buckets):
    # The wrapper shape is provisional; official status-line schema is different.
    return {"status": "SUCCESS", "num_turns": 0,
            "usage": {"input_tokens": 0, "output_tokens": 0, "total_tokens": 0},
            "command": {"name": "usage", "data": {"groups": [{"name": "Synthetic", "buckets": list(buckets)}]}}}

class TestAntigravity(unittest.TestCase):
    def test_two_windows_and_zero(self):
        p = payload(bucket(), bucket("gemini-weekly", "weekly", 0, 48))
        p["email"] = "synthetic@example.invalid"
        p["response"] = "not retained"
        out = ca.shell_snapshot(p, PLAN, NOW)
        self.assertEqual(out["provider"], "Google")
        self.assertEqual(out["plan"], PLAN)
        self.assertEqual(out["windows"], [
            {"scope":"Antigravity Gemini","window_minutes":300,"remaining_percent":75.0,"reset_after_seconds":7200.0},
            {"scope":"Antigravity Gemini","window_minutes":10080,"remaining_percent":0.0,"reset_after_seconds":172800.0},
        ])
        self.assertNotIn("email", out)
        self.assertNotIn("response", out)

    def test_invalid_hidden_unstarted_and_unknown_are_not_used(self):
        p = payload(
            bucket("invalid", "5h", .7, 2),
            bucket("gemini-weekly", "weekly", 0, 48, disabled=True),
            bucket("3p-weekly", "weekly", 0, 48, hidden=True),
            bucket("3p-5h", "5h", .5, 0),
            bucket("3p-5h", "5h", 1, -100000),
            bucket("3p-5h", "weekly", .5, 2),
            bucket("3p-5h", "5h", .5, 10),
            bucket("3p-5h", "5h", False, 2),
            bucket("3p-5h", "5h", 1.1, 2),
            bucket("3p-5h", "5h", None, 2, remaining_amount=2),
            bucket("3p-5h", "5h", .5, 2, disabled="unknown"),
            bucket("gemini-5h", "5h", .25, 2))
        snap = ca.shell_snapshot(p, PLAN, NOW)
        self.assertEqual(len(snap["windows"]), 1)
        self.assertEqual(snap["windows"][0]["remaining_percent"], 25)
        p["command"]["data"]["groups"].append({"description":"Enterprise usage hidden", "buckets":[]})
        self.assertEqual(len(ca.shell_snapshot(p, PLAN, NOW)["windows"]), 1)

    def test_hidden_group_ignored(self):
        p = payload(bucket())
        p["command"]["data"]["groups"][0]["hidden"] = True
        with self.assertRaises(ValueError):
            ca.shell_snapshot(p, PLAN, NOW)

    def test_epoch_or_missing_reset_rejected(self):
        a = bucket()
        a["reset_time"] = "1970-01-01T00:00:00Z"
        b = bucket("gemini-weekly", "weekly", 1, 4)
        del b["reset_time"]
        with self.assertRaises(ValueError):
            ca.shell_snapshot(payload(a,b), PLAN, NOW)

    def test_invalid_or_unknown_schema_fails_closed(self):
        for bad in [None, [], {"quota":{"gemini-5h":{}}}, {"status":"ERROR"},
                    {"status":"SUCCESS","command":{"name":"usage","data":{"groups":{}}}},
                    payload()]:
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    ca.shell_snapshot(bad, PLAN, NOW)

    def test_duplicate_bucket_refused(self):
        with self.assertRaises(ValueError):
            ca.shell_snapshot(payload(bucket(), bucket()), PLAN, NOW)

    def test_nonzero_turn_or_token_refused(self):
        for extra in [{"num_turns":1},{"num_turns":False},{"usage":{"input_tokens":1}},
                      {"usage":{"total_tokens":False}}, {"usage":"unknown"}]:
            with self.subTest(extra=extra):
                with self.assertRaises(ValueError):
                    ca.shell_snapshot({**payload(bucket()),**extra}, PLAN, NOW)

    def test_unsupported_plan_refused(self):
        with self.assertRaises(ValueError):
            ca.shell_snapshot(payload(bucket()), "unverified arbitrary input", NOW)

    def test_json_duplicate_and_nonfinite_and_invalid_refused(self):
        for raw in [b'{"x":1,"x":2}',b'{"bad":NaN}',b'{"bad":Infinity}',b'\xff',b'noise']:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    ca._decode_json(raw)

    def test_command_argv_version_and_bounds(self):
        calls = []
        def runner(argv, *, timeout, maximum):
            calls.append((argv,timeout,maximum))
            return b"agy 1.6.4\n" if argv[-1] == "--version" else json.dumps(payload(bucket())).encode()
        with patch.object(ca.shutil, "which", return_value="/example/synthetic/agy") as which:
            data = ca.collect_antigravity(PLAN, run=runner, now=NOW)
        which.assert_called_once_with("agy")
        self.assertEqual(calls, [(["/example/synthetic/agy","--version"],5,4096),
                                 (["/example/synthetic/agy","usage","--json"],ca.TIMEOUT_SECONDS,ca.MAX_OUTPUT)])
        self.assertEqual(data["snapshot"]["windows"][0]["remaining_percent"], 75)

    def test_old_or_unknown_version_no_usage_call(self):
        for version in [b'1.5.21', b'1.5.22-beta', b'unknown']:
            with self.subTest(version=version), patch.object(ca.shutil,"which",return_value="synthetic"), patch.object(ca,"_bounded_exec",return_value=version) as runner:
                with self.assertRaises(ValueError):
                    ca.collect_antigravity(PLAN, now=NOW)
                runner.assert_called_once_with(["synthetic","--version"],timeout=5,maximum=4096)
        self.assertEqual(ca._version(b"1.5.22"), (1,5,22))

    def test_missing_cli_no_process(self):
        with patch.object(ca.shutil,"which",return_value=None), patch.object(ca,"_bounded_exec") as runner:
            with self.assertRaises(ValueError):
                ca.collect_antigravity(PLAN,now=NOW)
            runner.assert_not_called()

    def test_output_bound_and_timeout(self):
        # Run only Python's synthetic offline child, not any vendor CLI.
        ok = ca._bounded_exec([sys.executable,"-c","print('synthetic')"], timeout=4, maximum=100)
        self.assertEqual(ok, b"synthetic\n")
        with self.assertRaisesRegex(ValueError,"too large"):
            ca._bounded_exec([sys.executable,"-c","print('x'*1000)"],timeout=4,maximum=50)
        with self.assertRaisesRegex(ValueError,"timed out"):
            ca._bounded_exec([sys.executable,"-c","import time;time.sleep(2)"],timeout=.12,maximum=100)
        with self.assertRaisesRegex(ValueError,"unavailable"):
            ca._bounded_exec([sys.executable,"-c","raise SystemExit(1)"],timeout=4,maximum=100)

if __name__ == "__main__":
    unittest.main()
