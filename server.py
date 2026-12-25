import argparse, json, sys, math, datetime as dt, pathlib, statistics
UTC=dt.timezone.utc
def stamp(s):
    d=dt.datetime.fromisoformat(s.replace('Z','+00:00'))
    if d.tzinfo is None: raise ValueError('timestamp must include timezone')
    return d.astimezone(UTC)
def num(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or x<0: raise ValueError('invalid measurement')
    return x
def query(m,args,as_of=None):
    now=as_of or dt.datetime.now(UTC)
    try:
        if set(args)-{'provider','window','proposed_units'}: raise ValueError('unknown argument')
        provider=args['provider']; window=args['window']; proposed=num(args.get('proposed_units',0)); p=m['providers'][provider][window]
        if p.get('unit') not in ('USD','requests','tokens','credits','quota_units'): raise ValueError('unknown quota unit')
        reset=stamp(p['reset_utc']); observed=stamp(p['observed_utc']); remaining_hours=(reset-now).total_seconds()/3600
        if observed>now or now-observed>dt.timedelta(hours=24) or remaining_hours<=0: raise ValueError('expired, future or stale observation; import a new snapshot')
        used=num(p['used']); limit=num(p['limit']); hist=[num(x) for x in p['daily_burn']]
        if len(hist)<3 or limit<=0: raise ValueError('insufficient evidence or inconsistent limit')
        p50=statistics.median(hist); p95=sorted(hist)[math.ceil(.95*len(hist))-1]; days=(reset-observed).total_seconds()/86400
        base=used+days*p50+proposed; high=used+days*p95+proposed
        runway=max(0,max(0,limit-used)/p50-(now-observed).total_seconds()/86400) if p50 else None
        return {'status':'REVIEW' if high>=limit else 'MONITOR','provider':provider,'window':window,'unit':p['unit'],'source_type':m['source_type'],'observed_utc':observed.isoformat(),'reset_utc':reset.isoformat(),'as_of':now.isoformat(),'hours_to_reset':round(remaining_hours,2),'used':used,'limit':limit,'remaining':max(0,limit-used),'remaining_is_observed':True,'proposed_units':proposed,'sample_days':len(hist),'daily_burn_p50':p50,'daily_burn_p95':p95,'base_at_reset':round(base,4),'high_at_reset':round(high,4),'runway_days_p50':round(runway,4) if runway is not None else None,'recommendation':'Review projected overrun. Reduce planned usage or schedule after reset.' if high>=limit else 'Monitor; no action required on present assumptions.','caveat':'Linear scenarios, not a probability or invoice. No actual change performed.'}
    except (KeyError,TypeError,ValueError,OverflowError,AttributeError) as e:
        return {'status':'REVIEW','reason':str(e),'caveat':'Unknown cost/quota is not zero; refresh local metadata.'}
SCHEMA={'type':'object','properties':{'provider':{'type':'string'},'window':{'type':'string'},'proposed_units':{'type':'number','minimum':0}},'required':['provider','window'],'additionalProperties':False}
TOOLS=[{'name':name,'description':desc,'inputSchema':SCHEMA,'annotations':{'readOnlyHint':True,'destructiveHint':False,'openWorldHint':False}} for name,desc in [('get_runway','Read remaining quota, usage and reset evidence from explicit local snapshot.'),('forecast','Estimate consumption at next reset with optional proposed quota units.'),('recommend','Return monitor-only or review advice based on forecast and supplied metadata.')]]
def dispatch(req,loader,as_of=None):
    if not isinstance(req,dict): return {'jsonrpc':'2.0','id':None,'error':{'code':-32600,'message':'Invalid request'}}
    if 'id' not in req:return None
    response={'jsonrpc':'2.0','id':req['id']}
    try:
        if req.get('jsonrpc')!='2.0': raise ValueError('Invalid JSON-RPC')
        method=req['method']; params=req.get('params') or {}
        if method=='initialize': result={'protocolVersion':params.get('protocolVersion','2025-03-26') if params.get('protocolVersion') in ('2024-11-05','2025-03-26','2025-06-18','2025-11-25') else '2025-03-26','capabilities':{'tools':{'listChanged':False}},'serverInfo':{'name':'ai-runway-local','version':'0.1.0'}}
        elif method=='ping': result={}
        elif method=='tools/list': result={'tools':TOOLS}
        elif method=='tools/call':
            if params.get('name') not in {t['name'] for t in TOOLS}: raise ValueError('Unknown tool')
            try: data=query(loader(),params.get('arguments',{}),as_of)
            except (OSError,ValueError,TypeError): data={'status':'REVIEW','reason':'Cannot read or validate selected local metadata file.'}
            result={'content':[{'type':'text','text':json.dumps(data,allow_nan=False,sort_keys=True)}],'isError':False}
        else: return {**response,'error':{'code':-32601,'message':'Method not found'}}
        return {**response,'result':result}
    except (ValueError,TypeError,KeyError,AttributeError): return {**response,'error':{'code':-32602,'message':'Invalid parameters'}}
def serve(loader,stdin=sys.stdin,stdout=sys.stdout,as_of=None):
    for line in stdin:
        try: req=json.loads(line); res=dispatch(req,loader,as_of)
        except (ValueError,TypeError): res={'jsonrpc':'2.0','id':None,'error':{'code':-32700,'message':'Parse error'}}
        if res is not None: print(json.dumps(res,allow_nan=False),file=stdout,flush=True)
def load(path):
    with pathlib.Path(path).open('rb') as f: raw=f.read(1048577)
    if len(raw)>1048576: raise ValueError('snapshot exceeds 1MiB')
    data=json.loads(raw)
    if not isinstance(data,dict) or data.get('source_type') not in ('synthetic','user_import'): raise ValueError('unsupported snapshot')
    return data
if __name__=='__main__':
    parser=argparse.ArgumentParser(description='AI Runway local monitor-only MCP connector');parser.add_argument('--metadata',required=True);parser.add_argument('--as-of',help='Fixed time only for synthetic demo')
    a=parser.parse_args(); initial=load(a.metadata)
    if a.as_of and initial['source_type']!='synthetic':parser.error('--as-of only for synthetic demo')
    def loader():
        data=load(a.metadata)
        if a.as_of and data['source_type']!='synthetic':raise ValueError('Fixed time only for synthetic demo')
        return data
    serve(loader,as_of=stamp(a.as_of) if a.as_of else None)
