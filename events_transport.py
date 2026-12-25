"""Native MCP Events transport prototype for a future ordinary HTTPS backend.
Not used by Cloudflare Worker, which lacks pinned raw TCP in this project. No callbacks are registered or contacted in tests.
"""
import base64, hashlib, hmac, http.client, ipaddress, json, socket, ssl, time
from urllib.parse import urlsplit

def public_ip(ip):
    a=ipaddress.ip_address(ip)
    if getattr(a,"ipv4_mapped",None): a=a.ipv4_mapped
    return a.is_global and not any([a.is_private,a.is_loopback,a.is_link_local,a.is_multicast,a.is_reserved,a.is_unspecified])

def destination(url, resolve=socket.getaddrinfo):
    u=urlsplit(url)
    if u.scheme!='https' or not u.hostname or u.username is not None or u.password is not None or u.fragment or u.port not in (None,443):
        raise ValueError("HTTPS callback without userinfo, fragment or nonstandard port required")
    host=u.hostname.encode('idna').decode('ascii')
    # Resolve public addresses on every delivery and pin one of those exact addresses for TLS.
    addrs=list(dict.fromkeys(r[4][0] for r in resolve(host,443,type=socket.SOCK_STREAM)))
    if not addrs or not all(public_ip(a) for a in addrs):raise ValueError("callback must resolve exclusively to public addresses")
    return host,addrs,(u.path or '/')+('?' + u.query if u.query else '')

def decode_secret(secret):
    if not isinstance(secret,str) or not secret.startswith('whsec_'):raise ValueError('invalid webhook secret')
    key=base64.b64decode(secret[6:],validate=True)
    if not 24<=len(key)<=64:raise ValueError('invalid webhook signing key length')
    return key

def sign(subscription_id,secret,message_id,payload,now=None):
    if not subscription_id or not message_id or any(c in subscription_id+message_id for c in '\r\n'):raise ValueError("invalid IDs")
    body=json.dumps(payload,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
    if len(body)>256*1024:raise ValueError("event too large")
    ts=str(int(time.time() if now is None else now))
    sig=base64.b64encode(hmac.digest(decode_secret(secret),f"{message_id}.{ts}.".encode()+body,hashlib.sha256)).decode()
    return body,{"Content-Type":"application/json","webhook-id":message_id,"webhook-timestamp":ts,"webhook-signature":"v1,"+sig,"X-MCP-Subscription-Id":subscription_id}

class PinnedHTTPS(http.client.HTTPSConnection):
    def __init__(self,host,ip):super().__init__(host,port=443,timeout=10,context=ssl.create_default_context());self.ip=ip
    def connect(self):
        sock=socket.create_connection((self.ip,443),timeout=self.timeout)
        try:self.sock=self._context.wrap_socket(sock,server_hostname=self.host)
        except Exception:sock.close();raise

def post(url,body,headers):
    host,addrs,path=destination(url)
    # No redirect following; TLS validates original host with pinned public IP.
    last=None
    for ip in addrs:
        c=PinnedHTTPS(host,ip)
        try:
            c.request('POST',path,body=body,headers=headers)
            r=c.getresponse()
            if not 200<=r.status<300:raise RuntimeError('callback rejected')
            response=r.read(65537)
            if len(response)>65536:raise RuntimeError('callback response too large')
            return response
        except (OSError,ssl.SSLError) as e:last=e
        finally:c.close()
    raise RuntimeError('public callback unreachable') from last

def verify_callback(subscription_id,secret,url,challenge,verification_message_id,transport=post):
    if not isinstance(challenge,str) or not challenge:raise ValueError('challenge required')
    body,headers=sign(subscription_id,secret,verification_message_id,{"type":"verification","challenge":challenge})
    response=transport(url,body,headers)
    echo=json.loads(response)
    return isinstance(echo,dict) and isinstance(echo.get("challenge"),str) and hmac.compare_digest(echo["challenge"],challenge)

def subscription_id(principal,name,url,args):
    data=json.dumps([principal,name,url,args],sort_keys=True,separators=(',',':'),allow_nan=False)
    return 'sub_'+hashlib.sha256(data.encode()).hexdigest()
