import copy, sys, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import modular_publish
class ModularMaintenanceTests(unittest.TestCase):
    def test_content_is_a_safe_increment(self):
        self.assertIn(modular_publish.assert_maintenance(*modular_publish.load()), ("pending", "unchanged"))
    def test_cognitive_maintenance_preserves_unrelated_fields(self):
        _, previous = modular_publish.load()
        candidate = copy.deepcopy(previous)
        candidate["revision"] += 1
        candidate["modules"]["brain"]["version"] += 1
        candidate["modules"]["brain"]["prompt"] += " Test."
        self.assertEqual(modular_publish.assert_maintenance(candidate, previous), "pending")
        for module, key, value in (("brain", "retry", 9), ("voice", "pitch", 9),
                                   ("knowledge", "entries", [])):
            bad = copy.deepcopy(candidate)
            bad["modules"][module][key] = value
            with self.assertRaises(ValueError):
                modular_publish.assert_maintenance(bad, previous)
        candidate["modules"]["brain"]["version"] -= 1
        with self.assertRaises(ValueError):
            modular_publish.assert_maintenance(candidate, previous)
    def test_plain_gemma_maintenance(self):
        _, previous = modular_publish.load()
        candidate = copy.deepcopy(previous)
        candidate["revision"] += 1
        candidate["modules"]["brain"]["version"] += 1
        candidate["modules"]["brain"]["plain_gemma"] = 1 - previous["modules"]["brain"]["plain_gemma"]
        self.assertEqual(modular_publish.assert_maintenance(candidate, previous), "pending")
        candidate["modules"]["brain"]["plain_gemma"] = 2
        with self.assertRaises(ValueError):
            modular_publish.assert_maintenance(candidate, previous)
    def test_rollback_is_forward_revision(self):
        _, previous = modular_publish.load()
        candidate = copy.deepcopy(previous)
        candidate["revision"] += 1
        candidate["modules"]["brain"]["version"] += 1
        candidate["modules"]["brain"]["prompt"] = "Previous verified prompt."
        self.assertEqual(modular_publish.assert_maintenance(candidate, previous), "pending")
        candidate["revision"] -= 2
        with self.assertRaises(ValueError):
            modular_publish.assert_maintenance(candidate, previous)
    def test_public_apk_identity_stays(self):
        # Compare against the actual manifest at invocation, not a retired release.
        # This runs both before and after the core release plan updates its manifest.
        paths = [ROOT / name for name in ("manifest.json", "publication-state.json", "release-request.json")]
        before = [path.read_bytes() for path in paths]
        _, previous = modular_publish.load()
        candidate = copy.deepcopy(previous)
        candidate["revision"] += 1
        candidate["modules"]["brain"]["version"] += 1
        candidate["modules"]["brain"]["prompt"] += " Test."
        self.assertEqual(modular_publish.assert_maintenance(candidate, previous), "pending")
        self.assertEqual([path.read_bytes() for path in paths], before)
    def test_workflow_does_not_rebuild_or_promote(self):
        text = (ROOT / ".github/workflows/modular-maintenance.yml").read_text()
        self.assertNotIn("gh release", text)
        self.assertNotIn("gradle", text)
        self.assertNotIn("channels/official", text)
        self.assertIn("modules/signed.json", text)
        self.assertIn("manifest.json publication-state.json release-request.json", text)
if __name__ == "__main__":
    unittest.main()
