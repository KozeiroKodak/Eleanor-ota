import os, pathlib, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SHA="a"*40
class SourceGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bin=pathlib.Path(self.tmp.name)
        self.env=dict(os.environ,PATH=str(self.bin)+os.pathsep+os.environ["PATH"],GH_TOKEN="fake-token")
        self.mock("git",'printf "%s\\trefs/heads/main\\n" "'+SHA+'"')
        self.mock("curl",'''out=""; auth=0
while [ "$#" -gt 0 ]; do
 case "$1" in
 --output) out="$2"; shift 2;;
 --header) case "$2" in Authorization:*) auth=1;; esac; shift 2;;
 *) shift;;
 esac
done
if [ "${FAIL_ALL:-0}" = 1 ] || { [ "${FAIL_AUTH:-0}" = 1 ] && [ "$auth" = 1 ]; }; then exit 22; fi
printf '%s' "${MOCK_BODY}" > "$out"'''.replace("\\$","$"))
        import json
        self.env["MOCK_BODY"]=json.dumps({"workflow_runs":[{"name":"Update","head_sha":SHA,"event":"push","head_branch":"main","conclusion":"success"}]})
    def mock(self,name,body):
        p=self.bin/name;p.write_text("#!/bin/sh\n"+body+"\n");p.chmod(0o755)
    def run_gate(self,*args):
        return subprocess.run(["bash",str(ROOT/"scripts/source-gate.sh"),*args],env=self.env,capture_output=True,text=True)
    def test_head_and_mismatch(self):
        self.assertEqual(self.run_gate("head").stdout.strip(),SHA)
        self.assertNotEqual(self.run_gate("verify","b"*40).returncode,0)
    def test_authenticated(self):
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"success")
    def test_public_fallback(self):
        self.env["FAIL_AUTH"]="1"
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"success")
    def test_failed_api_blocks(self):
        self.env["FAIL_ALL"]="1"
        r=self.run_gate("ci",SHA)
        self.assertNotEqual(r.returncode,0);self.assertEqual(r.stdout,"")
    def test_wrong_commit_pending(self):
        self.assertEqual(self.run_gate("ci","b"*40).stdout.strip(),"pending")
