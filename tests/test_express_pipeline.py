import base64,copy,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/"scripts"))
from express_manifest import validate,promote,identity,PACKAGE,BASE
from express_plan import build_plan,classify
from express_gate import evaluate
H="a"*64;CERT="c"*64;SOURCE="f"*40
def manifest(channel="preview",sequence=1):
    latest={"version_code":36,"version_name":"0.1.34-alpha","size_bytes":100,"package_id":PACKAGE,"sha256":H,"certificate_sha256":CERT,"source_sha":SOURCE,"url":BASE+"v0.1.34-alpha/eleanor.apk","modules_revision":22,"core_schema":1,"runtime_schema":1,"dependencies_sha256":"d"*64}
    return {"schema_version":2,"channel":channel,"sequence":sequence,"issued_at_epoch":1700000000000,"expires_at_epoch":1700000060000,"status":"available","latest":latest,"signature":base64.b64encode(b"s"*64).decode()}
class ExpressPipelineTests(unittest.TestCase):
    def legacy(self):return {"latest":{"version_code":35,"version_name":"0.1.34-preview"}}
    def test_manifest_identity_and_official_reuses_exact_artifact(self):
        p=validate(manifest());o=promote(p,1,1700000001000,1700000061000,base64.b64encode(b"o"*64).decode());self.assertEqual(p["latest"],o["latest"]);self.assertEqual("official",o["channel"]);self.assertNotEqual(identity(p),identity(o))
    def test_manifest_rejects_unknown_fields_and_stale_window(self):
        m=manifest();m["latest"]["dex"]="payload"
        with self.assertRaises(ValueError):validate(m)
        m=manifest()
        with self.assertRaises(ValueError):validate(m,1700000060001)
    def test_classifier_and_module_only_preserve_apk_identity(self):
        changed=["modules/content.json","docs/x.md","supabase/functions/x.ts"];plan=build_plan("preview",SOURCE,"0.1.34-preview",35,23,changed,self.legacy());self.assertFalse(plan["apk_required"]);self.assertTrue(plan["modules_only"]);self.assertFalse(plan["publish"])
        with self.assertRaises(AssertionError):build_plan("preview",SOURCE,"0.1.34-preview",35,23,["android/app/src/main/java/Core.java"],self.legacy())
        plan=build_plan("preview",SOURCE,"0.1.35-alpha",36,23,["android/app/src/main/java/Core.java"],self.legacy());self.assertTrue(plan["apk_required"])
        with self.assertRaises(AssertionError):build_plan("preview",SOURCE,"0.1.35-alpha",36,23,["docs/x.md"],self.legacy(),global_code=37)
    def gate_fixture(self):
        pr={"number":32,"state":"open","draft":True,"head":{"sha":SOURCE,"repo":{"full_name":"KozeiroKodak/Eleanor"},"ref":"develop/0.1.34-final-core36"},"base":{"ref":"main"}}
        runs=[{"id":1,"name":"Update","head_sha":SOURCE,"event":"pull_request","status":"completed","conclusion":"success","run_number":1,"run_attempt":1},{"id":2,"name":"Brain evaluation (no APK)","head_sha":SOURCE,"event":"pull_request","status":"completed","conclusion":"success","run_number":1,"run_attempt":1}]
        jobs={1:[{"name":"foundation","conclusion":"success"},{"name":"android-pr","conclusion":"success","steps":[{"name":"Compile and test changed Android core","conclusion":"success"}]}],2:[{"name":"compare","conclusion":"success","steps":[{"name":"Verify model bytes and compare policies","conclusion":"success"}]}]};return pr,runs,jobs
    def test_exact_draft_gate_is_fail_closed(self):
        pr,runs,jobs=self.gate_fixture();self.assertTrue(evaluate(pr,runs,jobs,SOURCE,32,True));jobs[1][1]["steps"]=[]
        with self.assertRaises(ValueError):evaluate(pr,runs,jobs,SOURCE,32,True)
    def test_new_pending_gate_blocks_old_success(self):
        pr,runs,jobs=self.gate_fixture()
        runs.append(dict(runs[0],id=3,run_number=2,status="in_progress",conclusion=None))
        with self.assertRaises(ValueError):evaluate(pr,runs,jobs,SOURCE,32,True)
    def test_unapproved_source_blocks(self):
        pr,runs,jobs=self.gate_fixture()
        pr["number"]=99
        with self.assertRaises(ValueError):evaluate(pr,runs,jobs,SOURCE,99,True)
        pr["number"]=32;pr["head"]["repo"]["full_name"]="other/Eleanor"
        with self.assertRaises(ValueError):evaluate(pr,runs,jobs,SOURCE,32,True)
    def test_workflow_has_no_signing_or_publication_authority(self):
        w=(ROOT/".github/workflows/express-dry-run.yml").read_text();self.assertIn("contents: read",w);self.assertNotIn("secrets.",w);self.assertNotIn("environment:",w);self.assertNotIn("gh release",w);self.assertNotIn("git push",w);self.assertIn("persist-credentials: false",w)
        self.assertFalse((ROOT/"channels/preview/manifest.json").exists());self.assertFalse((ROOT/"channels/official/manifest.json").exists())
if __name__=="__main__":unittest.main()
