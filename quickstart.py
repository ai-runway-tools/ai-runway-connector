"""First-use offline demo; explicit, local-only allowance snapshot handoff."""
import argparse, datetime as dt, json, math, pathlib, sys
from server import dispatch, load, stamp
VERSION = "0.1.0-alpha.2"
FIXTURE_TIME = "2026-12-25T00:00:00Z"
PUBLIC_CALCULATOR = "https://ai-runway.goodbluff18.chatgpt.site/#calculator"
MAX_BYTES = 1024 * 1024
MAX_AGE_SECONDS = 300

def demo():
    fixture=load(pathlib.Path(__file__).with_name("fixture.json"))
    if fixture.get("source_type") != "synthetic": raise ValueError("Synthetic fixture required")
    req={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"forecast","arguments":{"provider":"example","window":"weekly","proposed_units":10}}}
    result=json.loads(dispatch(req,lambda:fixture,as_of=stamp(FIXTURE_TIME))["result"]["content"][0]["text"])
    if result.get("source_type")!="synthetic" or result.get("base_at_reset")!=74 or result.get("high_at_reset")!=90:
        raise ValueError("Unexpected synthetic demo")
    return result

def bounded_number(x,lo,hi):
    return not isinstance(x,bool) and isinstance(x,(int,float)) and math.isfinite(x) and lo<=x<=hi

def snapshot_inputs(payload,now=None):
    now=now or dt.datetime.now(dt.timezone.utc)
    if not isinstance(payload,dict) or now.tzinfo is None: raise ValueError("Expected normalized snapshot")
    if "snapshot" in payload:
        if set(payload)-{"snapshot","activity_daily_tokens"}: raise ValueError("Unexpected wrapper fields")
        payload=payload["snapshot"]
    if not isinstance(payload,dict) or set(payload)-{"provider","plan","observed_at","windows","credits_remaining"}:
        raise ValueError("Unexpected metadata")
    for field in ("provider","plan"):
        if not isinstance(payload.get(field),str) or not payload[field].strip() or len(payload[field])>100: raise ValueError("Invalid provider or plan")
    observed=stamp(payload["observed_at"]);age=(now-observed).total_seconds()
    if not 0<=age<=MAX_AGE_SECONDS: raise ValueError("Refresh reading; five minute maximum age")
    windows=payload.get("windows")
    if not isinstance(windows,list) or not 1<=len(windows)<=32: raise ValueError("Invalid windows")
    out=[];keys=set()
    for i,w in enumerate(windows,1):
        if not isinstance(w,dict) or set(w)-{"scope","window_minutes","remaining_percent","reset_after_seconds"}: raise ValueError("Unknown window fields")
        duration=w.get("window_minutes");remain=w.get("remaining_percent");reset=w.get("reset_after_seconds")
        if not bounded_number(duration,6,525600) or not bounded_number(remain,0,100) or not bounded_number(reset,0,duration*60): raise ValueError("Invalid quota values")
        if reset<=age: raise ValueError("Window reset; refresh")
        scope=w.get("scope")
        if scope is not None and (not isinstance(scope,str) or not scope.strip() or len(scope)>100 or not scope.isprintable()): raise ValueError("Invalid scope")
        key=(scope,duration)
        if key in keys: raise ValueError("Duplicate window")
        keys.add(key)
        out.append({"window_index":i,"window_length_hours":round(duration/60,6),"hours_until_reset_at_reading":round(reset/3600,6),"remaining_allowance_percent":remain})
    return {"reading_age_seconds":round(age,1),"observed_at":observed.isoformat(),"windows":out}

def read_payload(path):
    if path=="-": raw=sys.stdin.buffer.read(MAX_BYTES+1)
    else:
        with pathlib.Path(path).open("rb") as f: raw=f.read(MAX_BYTES+1)
    if len(raw)>MAX_BYTES: raise ValueError("Input exceeds 1 MiB")
    return json.loads(raw.decode("utf-16" if raw.startswith((b"\xff\xfe",b"\xfe\xff")) else "utf-8-sig"))

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--version",action="version",version=VERSION)
    ap.add_argument("--snapshot",metavar="FILE_OR_STDIN",help="Fresh normalized metadata file or - for stdin; no upload")
    a=ap.parse_args()
    try:
        if a.snapshot is None:
            r=demo()
            print("AI Runway "+VERSION+" | SYNTHETIC DEMO (no real account)")
            print("Allowance: 100 units; used: 40; planned new work: 10.")
            print("Base at reset: 74 units; high scenario: 90 units.")
            print("Status:",r["status"],"— current sample fits; estimates only.")
            print("No login, network or configuration changes.")
        else:
            data=snapshot_inputs(read_payload(a.snapshot))
            print("LOCAL METADATA ONLY — manually copy one window at a time.")
            print("Use percentage and time-to-reset together as of observation; refresh after tasks/reset.")
            print(json.dumps(data,indent=2,allow_nan=False))
        print("Free browser calculator:",PUBLIC_CALCULATOR)
        return 0
    except (ValueError,OSError,KeyError,TypeError,AttributeError,OverflowError):
        print("Invalid or stale selected input; use the synthetic demo or a fresh normalized reading. No data uploaded.",file=sys.stderr)
        return 2
if __name__=="__main__": raise SystemExit(main())
