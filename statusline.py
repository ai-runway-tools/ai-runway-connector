"""Local Claude Code / Antigravity status line; no storage, network or token calls."""
import argparse,json,sys
from subscription_normalize import claude_snapshot,antigravity_status_snapshot,timestamp,valid_num
MAX_INPUT=1048576
def pace(used,seconds_left,duration):
    if used>=100:return 'LIMIT',None
    elapsed=duration-seconds_left
    if elapsed<max(900,duration*.15):return ('HIGH' if used>=85 else 'MONITOR'),None
    projected=used*duration/elapsed
    if used>=85 or projected>=100:return 'HIGH',projected
    return ('WATCH' if projected>=80 else 'MONITOR'),projected
def plain(provider,w):
    duration=w['window_minutes']*60;left=w['reset_after_seconds'];used=100-w['remaining_percent']
    status,projected=pace(used,left,duration)
    label='5h' if duration==18000 else '7d' if duration==604800 else 'window'
    group='' if provider=='Claude' else ('Gemini' if w['scope']=='Antigravity Gemini' else 'third-party')
    result=f'{group} {label}: {used:.0f}% used; {status}'.strip()
    if projected is not None:result+=f'; pace {projected:.0f}%'
    return result
def render(payload,provider,plan,now=None):
    now=timestamp(now)
    if not isinstance(payload,dict):return 'AI Runway | usage unavailable'
    if provider=='claude':adapter=claude_snapshot
    elif provider=='antigravity':adapter=antigravity_status_snapshot
    else:raise ValueError('Unsupported provider')
    parts=[]
    try:
        snap=adapter(payload,plan,now);parts.extend(plain(snap['provider'],w) for w in snap['windows'])
    except (ValueError,TypeError,AttributeError,OverflowError):pass
    if provider=='claude':
        limits=payload.get('rate_limits');spend=limits.get('spend_limit') if isinstance(limits,dict) else None
        if isinstance(spend,dict):
            used,reset=spend.get('used_percentage'),spend.get('resets_at')
            try:
                if valid_num(used,0,1e9) and valid_num(reset,now.timestamp()+1,9999999999):
                    status='LIMIT' if used>=100 else 'HIGH' if used>=85 else 'MONITOR'
                    parts.append(f'Gateway spend: {used:.0f}% used; {status}')
            except (ValueError,OverflowError):pass
    return 'AI Runway | '+(' | '.join(parts) if parts else 'usage unavailable')
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--provider',choices=['claude','antigravity'],required=True);p.add_argument('--plan',required=True);a=p.parse_args()
    try:
        raw=sys.stdin.buffer.read(MAX_INPUT+1)
        if len(raw)>MAX_INPUT:raise ValueError('Oversized input')
        result=render(json.loads(raw),a.provider,a.plan)
    except (ValueError,UnicodeError,OSError,OverflowError):result='AI Runway | usage unavailable'
    print(result)
if __name__=='__main__':main()
