"""Opt-in local experimental Antigravity CLI usage collector (no uploads).

Only normal installed `agy --version` and `agy usage --json`; no model turn,
private endpoint, transcript, credential-file read, or login. The shell JSON
shape is provisional, unlike the documented status-line schema. Fail closed.
"""
import argparse
import datetime as dt
import json
import os
import queue
import re
import shutil
import subprocess
import sys
import threading
import time

from subscription_normalize import snapshot, timestamp, valid_num, window

MAX_OUTPUT = 1024 * 1024
VERSION_MIN = (1, 5, 22)
TIMEOUT_SECONDS = 20
PLANS = (
    "Free", "Google AI Plus", "Google AI Pro", "Google AI Pro trial",
    "Google AI Ultra", "Gemini Team Standard", "Gemini Team Premium",
    "Gemini Enterprise", "Other / unspecified",
)
BUCKETS = {
    "gemini-5h": ("Antigravity Gemini", 300),
    "gemini-weekly": ("Antigravity Gemini", 10080),
    "3p-5h": ("Antigravity Claude/GPT", 300),
    "3p-weekly": ("Antigravity Claude/GPT", 10080),
}
DURATIONS = {"5h": 300, "weekly": 10080, "7d": 10080}

def _decode_json(raw):
    if not isinstance(raw, bytes) or len(raw) > MAX_OUTPUT:
        raise ValueError("Invalid or oversized Antigravity output")
    def object_pairs(pairs):
        result = {}
        for key, val in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = val
        return result
    def invalid_constant(_):
        raise ValueError("Non-finite JSON value")
    try:
        return json.loads(raw.decode("utf-8-sig"), object_pairs_hook=object_pairs,
                          parse_constant=invalid_constant)
    except (ValueError, UnicodeError, RecursionError):
        raise ValueError("Unrecognized Antigravity JSON output") from None

def _version(raw):
    """Require exact, locale-neutral released version; no unknown/beta fallback."""
    try:
        text = raw.decode("ascii").strip()
    except (AttributeError, UnicodeError):
        raise ValueError("Antigravity version unavailable") from None
    match = re.fullmatch(r"(?:(?:agy|Antigravity CLI)(?: version)?\s+)?v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", text, re.IGNORECASE)
    if not match or tuple(map(int, match.groups())) < VERSION_MIN:
        raise ValueError("Antigravity CLI v1.5.22 or later required")
    return tuple(map(int, match.groups()))

def _bounded_exec(argv, timeout=TIMEOUT_SECONDS, maximum=MAX_OUTPUT):
    """Bound output while reading, not after unbounded subprocess capture."""
    if not 0 < timeout <= 60 or not 0 < maximum <= MAX_OUTPUT:
        raise ValueError("Invalid subprocess bounds")
    env = dict(os.environ)
    env["LC_ALL"] = "C"
    env["LANG"] = "C"
    # No shell, no stdin, no stderr capture, user-supplied command arguments or
    # credential paths. Inherit the normal client environment/sign-in.
    try:
        proc = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                stderr=subprocess.DEVNULL, shell=False, bufsize=0, env=env)
    except OSError:
        raise ValueError("Could not start installed Antigravity CLI") from None
    deadline = time.monotonic() + timeout
    result = queue.Queue(maxsize=1)

    def read_stdout():
        data = bytearray()
        try:
            while len(data) <= maximum:
                part = proc.stdout.read(min(65536, maximum + 1 - len(data)))
                if not part:
                    result.put(bytes(data))
                    return
                data.extend(part)
            result.put(None)
        except (OSError, ValueError):
            result.put(None)

    reader = threading.Thread(target=read_stdout, daemon=True)
    reader.start()
    try:
        try:
            raw = result.get(timeout=max(0, deadline - time.monotonic()))
        except queue.Empty:
            raise ValueError("Antigravity usage check timed out") from None
        if raw is None:
            raise ValueError("Antigravity output unreadable or too large")
        left = deadline - time.monotonic()
        if left <= 0:
            raise ValueError("Antigravity usage check timed out")
        try:
            exit_code = proc.wait(timeout=left)
        except subprocess.TimeoutExpired:
            raise ValueError("Antigravity usage check timed out") from None
        if exit_code != 0:
            raise ValueError("Antigravity usage unavailable; check selected account")
        return raw
    finally:
        if proc.poll() is None:
            try:
                proc.kill()
            except OSError:
                pass
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                pass
        reader.join(timeout=0.2)
        # Avoid blocking on an unexpected inherited pipe from another process.
        if not reader.is_alive():
            proc.stdout.close()

def shell_snapshot(payload, plan, now=None):
    """Recognize one provisional JSON envelope; never guess other shapes."""
    now = timestamp(now)
    if plan not in PLANS:
        raise ValueError("Choose your current Antigravity plan")
    if not isinstance(payload, dict) or payload.get("status") != "SUCCESS":
        raise ValueError("Antigravity quota command unavailable")
    if "num_turns" in payload and (type(payload["num_turns"]) is not int or payload["num_turns"] != 0):
        raise ValueError("Unexpected Antigravity model turns")
    usage = payload.get("usage")
    if usage is not None:
        if not isinstance(usage, dict):
            raise ValueError("Unexpected Antigravity usage info")
        # Any known nonzero token counter is incompatible with a quota-only read.
        for name in ("input_tokens", "output_tokens", "thinking_tokens", "cache_read_tokens", "total_tokens"):
            if name in usage and (not valid_num(usage[name], 0, 0)):
                raise ValueError("Unexpected Antigravity token use")
    command = payload.get("command")
    if not isinstance(command, dict) or command.get("name") != "usage":
        raise ValueError("Unrecognized Antigravity output schema")
    data = command.get("data")
    groups = data.get("groups") if isinstance(data, dict) else None
    if not isinstance(groups, list) or len(groups) > 32:
        raise ValueError("Unrecognized Antigravity quota groups")
    windows = []
    seen = set()

    for group in groups:
        if not isinstance(group, dict):
            continue
        if group.get("disabled") is True or group.get("hidden") is True:
            continue
        buckets = group.get("buckets")
        # Description-only Enterprise or PAYG groups may have no buckets.
        if not isinstance(buckets, list) or len(buckets) > 64:
            continue
        for b in buckets:
            if not isinstance(b, dict):
                continue
            ident = b.get("id")
            if not isinstance(ident, str) or ident not in BUCKETS:
                continue
            if b.get("disabled") is True or b.get("hidden") is True:
                continue
            # Unknown disable/visibility flag values are not considered active.
            if ("disabled" in b and b["disabled"] is not False) or ("hidden" in b and b["hidden"] is not False):
                continue
            scope, minutes = BUCKETS[ident]
            raw_window = b.get("window")
            if not isinstance(raw_window, str) or DURATIONS.get(raw_window) != minutes:
                continue
            fraction, date = b.get("remaining_fraction"), b.get("reset_time")
            # Count-only usage needs a known denominator; never infer percentage.
            if not valid_num(fraction, 0, 1) or not isinstance(date, str) or len(date) > 40:
                continue
            try:
                end = dt.datetime.fromisoformat(date.replace("Z", "+00:00"))
                if end.tzinfo is None:
                    continue
                w = window(scope, minutes, 100 * (1 - fraction), end.timestamp(), now)
            except (ValueError, OverflowError, OSError):
                continue
            # window() rejects stale/epoch/unknown or impossible reset deadlines.
            if w is None:
                continue
            if ident in seen:
                raise ValueError("Duplicate recognized Antigravity quota bucket")
            seen.add(ident)
            windows.append(w)
    return snapshot("Google", plan, windows, now)

def collect_antigravity(plan, *, run=None, now=None):
    """Only called on explicit user request; `run` allows offline fixture tests."""
    if plan not in PLANS:
        raise ValueError("Choose your current Antigravity plan")
    run = run or _bounded_exec
    binary = shutil.which("agy")
    if not binary:
        raise ValueError("Install Antigravity CLI and sign in yourself first")
    _version(run([binary, "--version"], timeout=5, maximum=4096))
    raw = run([binary, "usage", "--json"], timeout=TIMEOUT_SECONDS, maximum=MAX_OUTPUT)
    return {"snapshot": shell_snapshot(_decode_json(raw), plan, now)}

def _read_diagnostic(path):
    if path == "-":
        raw = sys.stdin.buffer.read(MAX_OUTPUT + 1)
    else:
        with open(path, "rb") as source:
            raw = source.read(MAX_OUTPUT + 1)
    return _decode_json(raw)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--collect", action="store_true", help="Explicitly run the installed quota-only CLI command")
    group.add_argument("--check-json", metavar="FILE_OR_STDIN", help="Validate a selected local JSON file, or - for stdin; never runs agy")
    p.add_argument("--plan", choices=PLANS, required=True, help="Choose the plan you are currently using; the quota command may not report it")
    a = p.parse_args()
    try:
        if a.collect:
            result = collect_antigravity(a.plan)
        else:
            # Diagnostic produces normalized data only, never dumps raw output.
            result = {"snapshot": shell_snapshot(_read_diagnostic(a.check_json), a.plan)}
        print(json.dumps(result, allow_nan=False))
        return 0
    except (ValueError, OSError, KeyError, TypeError, OverflowError):
        print("No fresh supported quota reading. Check your selected plan, Antigravity CLI v1.5.22+, and sign-in. No upload or fallback account request performed.", file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
