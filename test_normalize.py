from normalize import normalize
import unittest
TS="2026-12-25T15:00:00Z"
class NormalizeTests(unittest.TestCase):
 def test_openai(self):
  x=normalize("openai","example",{"input_tokens":5000,"output_tokens":900,"input_tokens_details":{"cached_tokens":3000,"cache_write_tokens":500},"output_tokens_details":{"reasoning_tokens":200},"total_tokens":5900},TS)
  self.assertEqual(x["uncached_input"],1500);self.assertEqual(x["output_total"],900);self.assertIsNone(x["billed_usd"])
 def test_grok(self):
  x=normalize("grok","example",{"input_tokens":131,"output_tokens":624,"input_tokens_details":{"cached_tokens":128},"output_tokens_details":{"reasoning_tokens":246},"total_tokens":755,"cost_in_usd_ticks":37756000},TS)
  self.assertEqual(x["billed_usd"],"0.0037756");self.assertEqual(x["uncached_input"],3)
 def test_anthropic(self):
  x=normalize("anthropic","example",{"input_tokens":500,"output_tokens":200,"cache_read_input_tokens":3000,"cache_creation_input_tokens":1000},TS)
  self.assertEqual(x["input_total"],4500);self.assertEqual(x["uncached_input"],500)
 def test_gemini(self):
  x=normalize("gemini","example",{"promptTokenCount":1000,"cachedContentTokenCount":400,"candidatesTokenCount":100,"thoughtsTokenCount":300,"totalTokenCount":1400},TS)
  self.assertEqual(x["uncached_input"],600);self.assertEqual(x["output_total"],400);self.assertEqual(x["reported_total"],1400)
 def test_missing(self):
  x=normalize("openai","example",{"input_tokens":500,"output_tokens":200},TS);self.assertIsNone(x["cached_input"]);self.assertIsNone(x["uncached_input"])
  with self.assertRaises(ValueError):normalize("grok","example",{"input_tokens":5,"output_tokens":3,"input_tokens_details":{"cached_tokens":6}},TS)
if __name__=="__main__":unittest.main()
