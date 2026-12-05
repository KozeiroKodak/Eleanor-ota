import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "express-preview-retain.yml"


class PreviewRetainTests(unittest.TestCase):
    def test_preview_retain_cannot_publish(self):
        text = WORKFLOW.read_text()
        self.assertIn("workflow_dispatch:", text)
        self.assertNotIn("\n  push:", text)
        self.assertNotIn("schedule:", text)
        self.assertNotIn("draft=false", text)
        self.assertNotIn("release edit", text)
        self.assertNotIn("git push", text)
        self.assertNotIn("manifest.py", text)
        self.assertNotIn("promote.py", text)
        self.assertNotIn("upload-artifact", text)
        self.assertNotIn("source-gate.sh", text)
        self.assertIn("--draft", text)
        self.assertIn("environment: eleanor-ota", text)
        self.assertIn("contents: write", text)
        self.assertLess(text.index("Prove draft retention before any build"), text.index("Sign with persistent release key"))
        self.assertLess(text.index("express_gate.py"), text.index("Sign with persistent release key"))
        self.assertIn("0.1.34-alpha", text)
        self.assertIn('plan["version_code"]==36', text)
        self.assertIn('plan["modules_revision"]==22', text)
        self.assertIn('releases/tags/', text)
        self.assertIn('[[ "$code" == "404" ]]', text)
        self.assertIn('echo "existing=false"', text)
        self.assertNotIn("release not found", text)
        self.assertIn('r["draft"] is True', text)


if __name__ == "__main__":
    unittest.main()
