import unittest
from make_release import VERSION,FILES,archive,verify
from quickstart import VERSION as QUICKSTART_VERSION
class ReleaseTests(unittest.TestCase):
    def test_cli_version_consistency(self):self.assertEqual(QUICKSTART_VERSION,VERSION)
    def synthetic_files(self):return {k:(VERSION+"\n").encode() if k=="VERSION" else ("test "+k).encode() for k in FILES}
    def test_determinism(self):
        a=archive(self.synthetic_files());b=archive(self.synthetic_files());self.assertEqual(a,b);self.assertTrue(verify(a))
    def test_reject_extra(self):
        f=self.synthetic_files();f["auth.json"]=b"synthetic invalid file"
        with self.assertRaises(ValueError):archive(f)
    def test_bad_version(self):
        f=self.synthetic_files();f["VERSION"]=b"0.0.0"
        with self.assertRaises(ValueError):archive(f)
    def test_nonbytes(self):
        f=self.synthetic_files();f["README.md"]="text"
        with self.assertRaises(ValueError):archive(f)
