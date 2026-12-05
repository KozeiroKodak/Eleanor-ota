import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "express-preview-retain.yml"


def run_scripts(text):
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if lines[i].strip() == "run: |":
            base = None
            body = []
            j = i + 1
            while j < len(lines):
                line = lines[j]
                if line.strip() == "":
                    body.append("")
                    j += 1
                    continue
                indent = len(line) - len(line.lstrip(" "))
                if base is None:
                    base = indent
                if indent < base:
                    break
                body.append(line[base:])
                j += 1
            yield "\n".join(body) + "\n"
            i = j
        else:
            i += 1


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
        self.assertNotIn("<<'PY'", text.split("name: Reuse the single retained draft", 1)[1].split("name: Set up Deno", 1)[0])

    def test_every_run_script_parses(self):
        for script in run_scripts(WORKFLOW.read_text()):
            result = subprocess.run(["bash", "-n"], input=script, text=True, capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
