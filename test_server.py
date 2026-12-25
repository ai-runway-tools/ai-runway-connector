import io,json,unittest
from server import query,stamp,serve
from pathlib import Path
M=json.loads(Path(__file__).with_name('fixture.json').read_text()); AT=stamp('2026-12-25T00:00:00Z'); ARGS={'provider':'example','window':'weekly','proposed_units':10}
class Tests(unittest.TestCase):
    def test_forecast(self):
        o=query(M,ARGS,AT); self.assertEqual((o['base_at_reset'],o['high_at_reset'],o['status'],o['hours_to_reset']),(74,90,'MONITOR',48));self.assertEqual(query(M,{**ARGS,'proposed_units':30},AT)['status'],'REVIEW');self.assertEqual(query(M,ARGS,stamp('2026-12-27T00:00:00Z'))['status'],'REVIEW');self.assertEqual(query(M,{'provider':'unknown','window':'weekly'},AT)['status'],'REVIEW')
    def test_protocol(self):
        req=[{'jsonrpc':'2.0','id':1,'method':'initialize','params':{'protocolVersion':'2025-11-25'}},{'jsonrpc':'2.0','method':'notifications/initialized'},{'jsonrpc':'2.0','id':2,'method':'tools/list'},{'jsonrpc':'2.0','id':3,'method':'tools/call','params':{'name':'forecast','arguments':ARGS}},{'jsonrpc':'2.0','id':4,'method':'nope'}]
        inp=io.StringIO('\n'.join(json.dumps(r) for r in req)+'\nnot json\n');out=io.StringIO();serve(lambda:M,inp,out,AT);r=[json.loads(l) for l in out.getvalue().splitlines()];self.assertEqual(len(r),5);self.assertEqual(len(r[1]['result']['tools']),3);self.assertEqual(json.loads(r[2]['result']['content'][0]['text'])['base_at_reset'],74);self.assertEqual(r[3]['error']['code'],-32601);self.assertEqual(r[4]['error']['code'],-32700)
if __name__=='__main__':unittest.main()
