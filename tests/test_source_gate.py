import os, pathlib, subprocess, tempfile, unittest
ROOT=pathlib.Path(__file__).resolve().parents[1]
SHA="a"*40
class SourceGateTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.bin=pathlib.Path(self.tmp.name)
        self.env=dict(os.environ,PATH=str(self.bin)+os.pathsep+os.environ["PATH"],GH_TOKEN="fake-token")
        self.env["MAIN_SHA"]=SHA
        self.mock("git",'printf "%s\\trefs/heads/main\\n" "${MAIN_SHA}"')
        self.mock("curl",'''out=""; auth=0; url=""
while [ "$#" -gt 0 ]; do
 case "$1" in
 --output) out="$2"; shift 2;;
 --header) case "$2" in Authorization:*) auth=1;; esac; shift 2;;
 https://*) url="$1"; shift;;
 *) shift;;
 esac
done
if [ "${FAIL_ALL:-0}" = 1 ] || { [ "${FAIL_AUTH:-0}" = 1 ] && [ "$auth" = 1 ]; }; then exit 22; fi
case "$url" in */jobs?*) printf '%s' "$JOBS_BODY" > "$out";; *head_sha=*) printf '%s' "${FILTERED_BODY:-$MOCK_BODY}" > "$out";; */compare/*) printf '%s' "$COMPARE_BODY" > "$out";; *) printf '%s' "$MOCK_BODY" > "$out";; esac'''.replace("\\$","$"))
        import json
        self.env["COMPARE_BODY"]=json.dumps({"status":"identical","files":[]})
        self.env["JOBS_BODY"]=json.dumps({"jobs":[{"name":"compare","status":"completed","conclusion":"success","steps":[{"name":"Verify model bytes and compare policies","status":"completed","conclusion":"success"}]}]})
        self.env["MOCK_BODY"]=json.dumps({"workflow_runs":[
            {"name":"Update","head_sha":SHA,"event":"push","head_branch":"main","conclusion":"success","status":"completed","path":".github/workflows/update.yml","id":123,"run_number":1,"run_attempt":1},
            {"name":"Brain evaluation (no APK)","head_sha":SHA,"event":"push","head_branch":"main","conclusion":"success","status":"completed","path":".github/workflows/brain-eval.yml","id":124,"run_number":1,"run_attempt":1}
        ]})
    def mock(self,name,body):
        p=self.bin/name;p.write_text("#!/bin/sh\n"+body+"\n");p.chmod(0o755)
    def run_gate(self,*args):
        return subprocess.run(["bash",str(ROOT/"scripts/source-gate.sh"),*args],env=self.env,capture_output=True,text=True)
    def test_head_and_mismatch(self):
        self.assertEqual(self.run_gate("head").stdout.strip(),SHA)
        self.assertNotEqual(self.run_gate("verify","b"*40).returncode,0)
    def test_documentation_only_advance_keeps_runtime_source_frozen(self):
        import json
        self.env["MAIN_SHA"]="b"*40
        self.env["COMPARE_BODY"]=json.dumps({"status":"ahead","files":[{"filename":"docs/PROJECT_STATUS.txt"}]})
        self.assertEqual(self.run_gate("verify",SHA).returncode,0)

    def test_runtime_advance_still_blocks_frozen_source(self):
        import json
        self.env["MAIN_SHA"]="b"*40
        self.env["COMPARE_BODY"]=json.dumps({"status":"ahead","files":[{"filename":"docs/PROJECT_STATUS.txt"},{"filename":"android/app/build.gradle"}]})
        self.assertNotEqual(self.run_gate("verify",SHA).returncode,0)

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

    def test_missing_brain_gate_is_pending(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"]=[r for r in data["workflow_runs"] if r["name"]=="Update"]
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"pending")

    def test_failed_brain_gate_blocks(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"][1]["conclusion"]="failure"
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"failure")

    def test_empty_filtered_list_recovers_exact_run(self):
        self.env["FILTERED_BODY"]='{"workflow_runs":[]}'
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"success")
    def test_fallback_does_not_accept_wrong_commit(self):
        self.env["FILTERED_BODY"]='{"workflow_runs":[]}'
        self.assertEqual(self.run_gate("ci","b"*40).stdout.strip(),"pending")
    def test_rejects_wrong_workflow(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"][0]["path"]=".github/workflows/other.yml"
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"pending")
    def test_rejects_non_push(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"][0]["event"]="pull_request"
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"pending")
    def test_rejects_non_main(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"][0]["head_branch"]="feature"
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"pending")
    def test_latest_failed_attempt_blocks(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"].append(dict(data["workflow_runs"][0],run_attempt=2,conclusion="failure"))
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"failure")
    def test_in_progress_not_approved(self):
        import json
        data=json.loads(self.env["MOCK_BODY"])
        data["workflow_runs"][0]["status"]="in_progress"
        self.env["MOCK_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"pending")

    def test_brain_workflow_green_but_comparison_skipped_blocks(self):
        import json
        self.env["JOBS_BODY"]=json.dumps({"jobs":[{"name":"compare","status":"completed","conclusion":"skipped","steps":[]}]})
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"failure")
    def test_brain_comparison_missing_actual_inference_blocks(self):
        import json
        self.env["JOBS_BODY"]=json.dumps({"jobs":[{"name":"compare","status":"completed","conclusion":"success","steps":[]}]})
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"failure")

    def test_inconsistent_step_status_is_pending(self):
        import json
        data=json.loads(self.env["JOBS_BODY"])
        data["jobs"][0]["steps"][0].update(status="in_progress",conclusion=None)
        self.env["JOBS_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"pending")
    def test_completed_failed_inference_blocks(self):
        import json
        data=json.loads(self.env["JOBS_BODY"])
        data["jobs"][0]["steps"][0]["conclusion"]="failure"
        self.env["JOBS_BODY"]=json.dumps(data)
        self.assertEqual(self.run_gate("ci",SHA).stdout.strip(),"failure")
