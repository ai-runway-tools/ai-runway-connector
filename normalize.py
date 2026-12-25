"""Metadata-only per-call normalization. No networking or prompt collection.
Use provider SDK's final response.usage / usage_metadata, not full response or streams.
Actual cost is only populated when source explicitly gives billed amount.
"""
import json, math
from decimal import Decimal
from datetime import datetime, timezone

def n(v,name):
    if isinstance(v,bool) or not isinstance(v,int) or v < 0: raise ValueError(f"invalid {name}")
    return v
def maybe(d,k):
    return n(d[k],k) if k in d and d[k] is not None else None
def cnt(d,k): return n(d[k],k)
def normalize(provider,model,usage,observed_at):
    if not isinstance(usage,dict) or not isinstance(model,str) or not model or len(model)>100:raise ValueError("metadata object/model required")
    ts=datetime.fromisoformat(observed_at.replace('Z','+00:00'))
    if ts.tzinfo is None:raise ValueError("timezone required")
    result={"provider":provider,"model":model,"observed_at":ts.astimezone(timezone.utc).isoformat(),"billed_usd":None,"input_total":None,"uncached_input":None,"cached_input":None,"cache_write":None,"output_total":None,"reasoning_tokens":None,"reported_total":None,"notes":[]}
    u=usage
    if provider in ('openai','grok'):
        # Responses API usage: cached tokens included in input, reasoning in output. Do not add either twice.
        i=cnt(u,'input_tokens');o=cnt(u,'output_tokens')
        di=u.get('input_tokens_details') or {};doo=u.get('output_tokens_details') or {}
        c=maybe(di,'cached_tokens');wr=maybe(di,'cache_write_tokens');rt=maybe(doo,'reasoning_tokens')
        if c is not None and c>i or wr is not None and wr>i or rt is not None and rt>o:raise ValueError('invalid token breakdown')
        if c is not None and wr is not None and c+wr>i:raise ValueError('inconsistent cache categories')
        result.update(input_total=i,output_total=o,cached_input=c,cache_write=wr,uncached_input=(i-c-wr if c is not None and wr is not None else None),reasoning_tokens=rt,reported_total=maybe(u,'total_tokens'))
        if provider=='grok':
            ticks=maybe(u,'cost_in_usd_ticks')
            if ticks is not None:result['billed_usd']=str(Decimal(ticks)/Decimal(10**10));result['notes'].append('xAI reported actual billed cost including applicable tools and discounts.')
            if c is not None and wr is None:result['uncached_input']=i-c
        else:result['notes'].append('No actual billed amount inferred from response usage. Reconcile organization cost report separately.')
    elif provider=='anthropic':
        # Anthropic input_tokens is uncached; cache reads and creation reported separately.
        i=cnt(u,'input_tokens');o=cnt(u,'output_tokens');rd=maybe(u,'cache_read_input_tokens');wr=maybe(u,'cache_creation_input_tokens')
        result.update(uncached_input=i,cached_input=rd,cache_write=wr,input_total=i+rd+wr if rd is not None and wr is not None else None,output_total=o)
        result['notes'].append('Use reported cache duration details when pricing writes; reconcile actual cost from billing.')
    elif provider=='gemini':
        # usageMetadata from final GenerateContent response. Thought tokens are reported separately.
        i=cnt(u,'promptTokenCount');c=maybe(u,'cachedContentTokenCount');o=maybe(u,'candidatesTokenCount');rt=maybe(u,'thoughtsTokenCount')
        if c is not None and c>i:raise ValueError('invalid cached token count')
        result.update(input_total=i,cached_input=c,uncached_input=i-c if c is not None else None,output_total=o+rt if o is not None and rt is not None else None,reasoning_tokens=rt,reported_total=maybe(u,'totalTokenCount'))
        result['notes'].append('Tool-use prompt, cache storage and other charges may be separate; reported total retained without reconstructing missing fields.')
    else:raise ValueError('provider not supported')
    return result

if __name__=='__main__':
    # Input only explicitly extracted per-call metadata. No provider connections or prompt logs.
    import sys
    raw=sys.stdin.read(1048577)
    if len(raw)>1048576:raise ValueError("metadata too large")
    a=json.loads(raw)
    if set(a)!={'provider','model','usage','observed_at'}:raise ValueError("only provider, model, usage, observed_at allowed")
    print(json.dumps(normalize(**a),allow_nan=False))
