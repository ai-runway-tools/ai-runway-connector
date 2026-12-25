"""Read-only subscription metadata normalizers. No account credentials or raw chats."""
import datetime as dt, math, re
UTC=dt.timezone.utc
def timestamp(now=None):
    now=now or dt.datetime.now(UTC)
    if now.tzinfo is None: raise ValueError('UTC-aware time required')
    return now.astimezone(UTC)
def valid_num(v,lo,hi): return not isinstance(v,bool) and isinstance(v,(int,float)) and math.isfinite(v) and lo<=v<=hi
def window(scope,minutes,used,reset,now):
    if not valid_num(minutes,.1,525600) or not valid_num(used,0,100) or not valid_num(reset,0,9999999999): return None
    remaining=reset-now.timestamp()
    if remaining<=0 or remaining>minutes*60: return None
    return {'scope':scope,'window_minutes':minutes,'remaining_percent':round(100-used,4),'reset_after_seconds':round(remaining,3)}
def snapshot(provider,plan,windows,now):
    if not isinstance(plan,str) or not plan.strip() or len(plan)>100: raise ValueError('Explicit plan label required')
    if not windows: raise ValueError('No fresh supported quota windows')
    if len(windows)>32: raise ValueError('Too many windows')
    if len({(w['scope'],w['window_minutes']) for w in windows})!=len(windows): raise ValueError('Ambiguous duplicate quota window')
    return {'provider':provider,'plan':plan,'observed_at':now.isoformat(),'windows':windows}
def codex_snapshot(payload,plan,now=None):
    now=timestamp(now); root=payload.get('result',payload); buckets=root.get('rateLimitsByLimitId')
    if not isinstance(buckets,dict) or not buckets:
        b=root.get('rateLimits'); buckets={b.get('limitId') or 'codex':b} if isinstance(b,dict) else {}
    windows=[]
    for key,b in buckets.items():
        if not isinstance(key,str) or not re.fullmatch(r'codex(?:_[A-Za-z0-9_-]{1,60})?',key) or not isinstance(b,dict): continue
        if b.get('limitId') not in (None,key): continue
        scope='ChatGPT Work/Codex' if key=='codex' else 'ChatGPT/Codex '+key
        for slot in ('primary','secondary'):
            x=b.get(slot)
            if not isinstance(x,dict): continue
            w=window(scope,x.get('windowDurationMins'),x.get('usedPercent'),x.get('resetsAt'),now)
            if w: windows.append(w)
    return snapshot('OpenAI',plan,windows,now)
def claude_snapshot(payload,plan,now=None):
    now=timestamp(now); limits=payload.get('rate_limits')
    if not isinstance(limits,dict): raise ValueError('Claude rate limits unavailable')
    windows=[]
    for slot,minutes in (('five_hour',300),('seven_day',10080)):
        x=limits.get(slot)
        if not isinstance(x,dict): continue
        w=window('Claude/Claude Code allowance',minutes,x.get('used_percentage'),x.get('resets_at'),now)
        if w: windows.append(w)
    return snapshot('Claude',plan,windows,now)
def daily_token_buckets(payload):
    root=payload.get('result',payload); buckets=root.get('dailyUsageBuckets')
    if buckets is None:return None
    if not isinstance(buckets,list) or len(buckets)>10000: raise ValueError('Invalid token buckets')
    out={}
    for b in buckets:
        if not isinstance(b,dict): raise ValueError('Invalid token bucket')
        day=b.get('startDate'); tokens=b.get('tokens')
        if not isinstance(day,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}',day) or not valid_num(tokens,0,9007199254740991) or not isinstance(tokens,int): raise ValueError('Invalid token bucket')
        dt.date.fromisoformat(day)
        if day in out: raise ValueError('Duplicate token bucket')
        out[day]=tokens
    return [{'date':day,'tokens':out[day]} for day in sorted(out)]
def antigravity_status_snapshot(payload,plan,now=None):
    now=timestamp(now)
    if payload.get('product')!='antigravity':raise ValueError('Antigravity statusline required')
    quotas=payload.get('quota')
    if not isinstance(quotas,dict):raise ValueError('Antigravity quota unavailable')
    windows=[]
    groups={'gemini':'Gemini','3p':'Claude/GPT'};duration={'5h':300,'weekly':10080}
    for name,x in quotas.items():
        if not isinstance(name,str) or not isinstance(x,dict) or x.get('disabled') is True:continue
        parts=name.rsplit('-',1)
        if len(parts)!=2 or parts[0] not in groups or parts[1] not in duration:continue
        fraction=x.get('remaining_fraction'); end=x.get('reset_time')
        if not valid_num(fraction,0,1) or not isinstance(end,str):continue
        try:
            reset=dt.datetime.fromisoformat(end.replace('Z','+00:00'))
            if reset.tzinfo is None:continue
            w=window('Antigravity '+groups[parts[0]],duration[parts[1]],100*(1-fraction),reset.timestamp(),now)
        except (ValueError,OverflowError):continue
        if w:windows.append(w)
    return snapshot('Google',plan,windows,now)
