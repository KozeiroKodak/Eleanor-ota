import sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import modular_publish
class ModularMaintenanceTests(unittest.TestCase):
    def test_content_is_a_knowledge_only_increment(self):
        self.assertIn(modular_publish.assert_maintenance(*modular_publish.load()), ("pending", "unchanged"))
    def test_public_apk_identity_stays(self):
        latest = modular_publish.manifest()["latest"]
        self.assertEqual(latest["version_name"], "0.1.34-alpha")
        self.assertEqual(latest["version_code"], 36)
        self.assertEqual(latest["source_sha"], "1c09bde97cb5af35ebf9ba5155500e0aee3349fa")
    def test_workflow_does_not_rebuild_or_promote(self):
        text = (ROOT / ".github/workflows/modular-maintenance.yml").read_text()
        self.assertNotIn("gh release", text)
        self.assertNotIn("gradle", text)
        self.assertNotIn("channels/official", text)
        self.assertIn("modules/signed.json", text)
        self.assertIn("manifest.json publication-state.json release-request.json", text)
if __name__ == "__main__":
    unittest.main()
