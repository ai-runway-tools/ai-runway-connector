"""Run manually on your selected signed-in Codex device. Does not read chats or upload."""
import argparse,json,queue,subprocess,threading,time,shutil
from subscription_normalize import codex_snapshot,daily_token_buckets,timestamp
def collect_cmd(command,plan=None,include_daily=False,timeout=30):
    deadline=time.monotonic()+timeout
    p=subprocess.Popen(command,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    q=queue.Queue(maxsize=64); stop=threading.Event()
    def receive():
        try:
            while not stop.is_set():
                line=p.stdout.readline(1048577)
                if not line or len(line)>1048576:q.put(None);return
                try:q.put(json.loads(line))
                except (ValueError,UnicodeError):q.put(None);return
        except (OSError,ValueError):
            if not stop.is_set():q.put(None)
    threading.Thread(target=receive,daemon=True).start()
    def send(msg):p.stdin.write((json.dumps(msg)+'\n').encode());p.stdin.flush()
    def call(rid,method,params=None):
        msg={'id':rid,'method':method}
        if params is not None:msg['params']=params
        send(msg)
        while True:
            left=deadline-time.monotonic()
            if left<=0:raise ValueError('Codex account read timed out')
            try:r=q.get(timeout=left)
            except queue.Empty:raise ValueError('Codex account read timed out') from None
            if not isinstance(r,dict):raise ValueError('Codex account endpoint unavailable')
            if r.get('id')==rid and 'method' not in r:
                if r.get('error') is not None or not isinstance(r.get('result'),dict):raise ValueError('Codex account read unavailable; sign in/check client')
                return r['result']
    try:
        call(0,'initialize',{'clientInfo':{'name':'ai_runway','title':'AI Runway','version':'0.1.0'}})
        send({'method':'initialized','params':{}})
        account=call(1,'account/read',{'refreshToken':False}).get('account')
        if not isinstance(account,dict) or account.get('type')!='chatgpt':raise ValueError('Select a signed-in ChatGPT plan in Codex first')
        selected=account.get('planType')
        if not isinstance(selected,str) or not selected.strip():raise ValueError('ChatGPT plan unavailable')
        if plan is not None and selected.casefold()!=plan.casefold():raise ValueError('Selected ChatGPT plan differs')
        known={'plus':'Plus','pro':'Pro','business':'Business','team':'Business','enterprise':'Enterprise','edu':'Edu','free':'Free'}
        output={'snapshot':codex_snapshot(call(2,'account/rateLimits/read'),known.get(selected.casefold(),selected),timestamp())}
        if include_daily:
            try:output['activity_daily_tokens']=daily_token_buckets(call(3,'account/usage/read'))
            except ValueError:output['activity_daily_tokens']=None
        return output
    finally:
        stop.set()
        try:p.stdin.close()
        except OSError:pass
        try:p.wait(timeout=2)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=3)
        try:p.stdout.close()
        except OSError:pass
def collect_codex(plan=None,include_daily=False):
    binary=shutil.which('codex')
    if not binary:raise ValueError('Install Codex CLI and sign in first')
    return collect_cmd([binary,'-c','model_provider="openai"','app-server'],plan,include_daily)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--plan');p.add_argument('--include-daily',action='store_true');a=p.parse_args()
    try:print(json.dumps(collect_codex(a.plan,a.include_daily),allow_nan=False))
    except (ValueError,OSError): raise SystemExit('Could not collect signed-in Codex usage metadata. Check your local account and client.')
