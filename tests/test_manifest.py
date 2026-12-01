import copy
import json
import sys
import unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from manifest import validate, promote, BASE, PACKAGE

EMPTY = {"schema_version": 1, "channel": "alpha", "status": "unreleased", "latest": None}
RELEASE = {"version_name":"0.1.0-alpha", "version_code":1, "source_sha":"a"*40,
           "package_id":PACKAGE, "sha256":"b"*64, "size_bytes":123,
           "certificate_sha256":"c"*64, "url":BASE+"v0.1.0-alpha/eleanor.apk"}

class ManifestTests(unittest.TestCase):
    def test_live(self):
        validate(json.loads((ROOT / "manifest.json").read_text()))

    def test_empty(self):
        validate(EMPTY)

    def test_promote(self):
        self.assertEqual(promote(EMPTY, RELEASE)["status"], "available")

    def test_bad_hash(self):
        with self.assertRaises(ValueError):
            promote(EMPTY, dict(RELEASE, sha256="wrong"))

    def test_bad_url(self):
        with self.assertRaises(ValueError):
            promote(EMPTY, dict(RELEASE, url="https://example.org/eleanor.apk"))

    def test_bad_package(self):
        with self.assertRaises(ValueError):
            promote(EMPTY, dict(RELEASE, package_id="other.app"))

    def test_no_downgrade(self):
        with self.assertRaises(ValueError):
            promote(promote(EMPTY, RELEASE), RELEASE)

    def test_new_version(self):
        new = dict(RELEASE, version_code=2, version_name="0.1.1-alpha", url=BASE+"v0.1.1-alpha/eleanor.apk")
        self.assertEqual(promote(promote(EMPTY, RELEASE), new)["latest"]["version_code"], 2)

    def test_wrong_certificate(self):
        new = dict(RELEASE, version_code=2, version_name="0.1.1-alpha", url=BASE+"v0.1.1-alpha/eleanor.apk", certificate_sha256="d"*64)
        with self.assertRaises(ValueError):
            promote(promote(EMPTY, RELEASE), new)

    def test_unreleased_no_fake_apk(self):
        with self.assertRaises(ValueError):
            validate(dict(EMPTY, latest=RELEASE))
