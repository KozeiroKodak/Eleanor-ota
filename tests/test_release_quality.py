"""Check release gate ordering and stale request handling (workflow contract)."""
import unittest
from pathlib import Path

class ReleaseQualityTests(unittest.TestCase):
    def test_mandatory_tests_before_build_and_publication(self):
        s=Path(".github/workflows/build-release.yml").read_text()
        gate=s.index("name: Mandatory pre-publication research regression")
        build=s.index("name: Test lint and build unsigned APK once")
        publish=s.index("name: Publish to OTA channel")
        self.assertLess(gate,build)
        self.assertLess(build,publish)
        self.assertIn("deno test supabase/functions/gemini-chat/*_test.ts",s[gate:build])
        self.assertNotIn("continue-on-error: true",s[gate:build])
    def test_source_and_publication_guards(self):
        s=Path(".github/workflows/build-release.yml").read_text()
        self.assertIn("Stale release request",s)
        self.assertIn("Recheck frozen source before signing",s)
        self.assertLess(s.index("name: Recheck frozen source before signing"),s.index("name: Sign with persistent release key"))
        self.assertLess(s.index("name: Publish to OTA channel"),s.index("name: Verify published manifest and release metadata"))
        self.assertIn('bash scripts/source-gate.sh verify "$SOURCE_SHA"',s[s.index("name: Publish to OTA channel"):])
        self.assertIn("assert set(r)=={'source_sha','version','attempt'}",s)
        self.assertIn('REQUEST_VERSION=',s)
