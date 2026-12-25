import base64, hashlib, hmac, json, unittest
from events_transport import destination,sign,verify_callback,subscription_id,public_ip
S="whsec_"+base64.b64encode(b"x"*32).decode()
def resolution(*a,**k):return [(None,None,None,None,("8.8.8.8",443))]
class Tests(unittest.TestCase):
 def test_destination(self):
  self.assertEqual(destination("https://example.com/test?q=1",resolution),("example.com",["8.8.8.8"],"/test?q=1"))
  for url in ["http://example.com","https://a:b@example.com","https://example.com:81","https://example.com/#x"]:
   with self.assertRaises(ValueError):destination(url,resolution)
  with self.assertRaises(ValueError):destination("https://example.com",lambda *a,**k:[(None,None,None,None,("127.0.0.1",443))])
  self.assertFalse(public_ip("::ffff:127.0.0.1"))
 def test_sign(self):
  b,h=sign("sub_id",S,"evt_1",{"eventId":"evt_1","data":{"risk":True}},now=1234)
  self.assertEqual(h["webhook-signature"],"v1,"+base64.b64encode(hmac.digest(b"x"*32,b"evt_1.1234."+b,hashlib.sha256)).decode())
  with self.assertRaises(ValueError):sign("id","wrong","event",{})
 def test_verification(self):
  def good(url,b,h):return json.dumps({"challenge":json.loads(b)["challenge"]}).encode()
  self.assertTrue(verify_callback("id",S,"https://example.com","abc","msg",good))
  self.assertFalse(verify_callback("id",S,"https://example.com","abc","msg",lambda *_:b'{"challenge":"wrong"}'))
  self.assertEqual(subscription_id("u","event","url",{"a":1,"b":2}),subscription_id("u","event","url",{"b":2,"a":1}))
if __name__=="__main__":unittest.main()
