import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from apk_cert import verify_certificate_output

class CertificateTests(unittest.TestCase):
    def setUp(self): self.cert="ab"*32
    def line(self, digest, signer=1):
        return f"Signer #{signer} certificate SHA-256 digest: {digest}\n"
    def test_valid(self):
        self.assertEqual(verify_certificate_output("Signer #1 certificate DN: CN=Eleanor\n"+self.line(self.cert),self.cert),self.cert)
    def test_case(self):
        self.assertEqual(verify_certificate_output(self.line(self.cert.upper()),self.cert),self.cert)
    def test_mismatch(self):
        with self.assertRaisesRegex(ValueError,"certificate mismatch"):
            verify_certificate_output(self.line("cd"*32),self.cert)
    def test_multiple_signers(self):
        with self.assertRaisesRegex(ValueError,"unexpected apksigner"):
            verify_certificate_output(self.line(self.cert)+self.line(self.cert,2),self.cert)
    def test_unknown_format(self):
        with self.assertRaisesRegex(ValueError,"unexpected apksigner"):
            verify_certificate_output("V2 Signer: certificate SHA-256 digest: "+self.cert,self.cert)
    def test_source_stamp_is_not_signer(self):
        with self.assertRaises(ValueError):
            verify_certificate_output("Source Stamp Signer certificate SHA-256 digest: "+self.cert,self.cert)
    def test_truncated_hash(self):
        with self.assertRaises(ValueError):
            verify_certificate_output(self.line(self.cert[:-1]),self.cert)
