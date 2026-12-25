from setup_connector import command
import unittest
class Tests(unittest.TestCase):
 def test_all(self):
  for client in ('codex','claude','gemini'):
   c=command(client,client,'python','/folder/server.py','/folder/user import.json',False);self.assertIn('/folder/user import.json',c);self.assertNotIn('--trust',c);self.assertNotIn('--as-of',c)
   d=command(client,client,'python','/folder/server.py','/folder/fixture.json',True);self.assertIn('--as-of',d)
if __name__=='__main__':unittest.main()
