import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "express-preview-dispatch.yml"
REQUEST = ROOT / "ops" / "preview-retain-request.json"
RETAIN = ROOT / ".github" / "workflows" / "express-preview-retain.yml"


class PreviewDispatchTests(unittest.TestCase):
    def test_dispatch_is_main_push_of_one_request_file(self):
        text = WORKFLOW.read_text()
        self.assertIn("branches: [main]", text)
        self.assertIn("- ops/preview-retain-request.json", text)
        self.assertNotIn("pull_request:", text)
        self.assertNotIn("schedule:", text)
        self.assertNotIn("workflow_dispatch:", text)
        self.assertNotIn("secrets.", text)
        self.assertNotIn("environment:", text)
        self.assertNotIn("gh release", text)
        self.assertNotIn("git push", text)
        self.assertNotIn("official", text)
        self.assertIn("actions: write", text)
        self.assertIn("contents: read", text)
        self.assertIn("persist-credentials: false", text)
        self.assertIn('req.get("channel") != "preview"', text)
        self.assertIn('req.get("publish") is not False', text)
        self.assertIn('gh workflow run "OTA Express preview retain" --ref main', text)
        self.assertNotIn("build-release.yml", text)
        retain = RETAIN.read_text()
        self.assertNotIn("\n  push:", retain)
        self.assertNotIn("express-preview-dispatch", retain)

    def test_request_is_the_frozen_preview(self):
        req = json.loads(REQUEST.read_text())
        self.assertEqual(req["schema"], 1)
        self.assertEqual(req["action"], "retain-preview")
        self.assertEqual(req["channel"], "preview")
        self.assertIs(req["publish"], False)
        self.assertEqual(req["source_sha"], "1c09bde97cb5af35ebf9ba5155500e0aee3349fa")
        self.assertEqual(req["source_pr"], 32)
        self.assertEqual(req["version_name"], "0.1.34-alpha")
        self.assertEqual(req["version_code"], 36)
        self.assertEqual(req["modules_revision"], 22)
        self.assertEqual(req["dispatch_attempt"], 3)


if __name__ == "__main__":
    unittest.main()
