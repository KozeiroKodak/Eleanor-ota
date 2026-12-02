import copy,sys,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from plan_release import plan,core_path
from manifest import PACKAGE,BASE
class PlanTests(unittest.TestCase):
    def setUp(self):
        self.old={"schema_version":1,"channel":"alpha","status":"available","latest":{"version_name":"0.1.5-alpha","version_code":6,"source_sha":"a"*40,"package_id":PACKAGE,"sha256":"b"*64,"size_bytes":10,"certificate_sha256":"c"*64,"url":BASE+"v0.1.5-alpha/eleanor.apk"}}
        self.content={"min_core":6,"revision":2}
        self.previous={"min_core":6,"revision":1}
        self.v={"validate":lambda d:d,"upgrade":lambda a,b:None}
    def test_content_no_build(self):self.assertEqual(plan(self.old,"0.1.5-alpha",6,["modules/content.json"],self.content,self.previous,self.v),(False,True))
    def test_unchanged(self):self.assertEqual(plan(self.old,"0.1.5-alpha",6,[],self.content,self.content,self.v),(False,False))
    def test_core_requires_bump(self):
        with self.assertRaises(ValueError):plan(self.old,"0.1.5-alpha",6,["android/app/src/main/java/Change.java"],self.content,self.previous,self.v)
    def test_core_build(self):self.assertEqual(plan(self.old,"0.1.6-alpha",7,["brain/native/engine.cpp"],self.content,self.previous,self.v),(True,True))
    def test_doc_only(self):self.assertFalse(core_path("docs/modular-ota.md"))
    def test_min_core(self):
        with self.assertRaises(ValueError):plan(self.old,"0.1.5-alpha",6,[],{"min_core":7},None,self.v)

    def test_ui_runtime_only_no_build(self):
        a={"min_core":6,"revision":5,"modules":{"ui":{"version":1},"runtime":{"version":1}}}
        b=copy.deepcopy(a);b["revision"]=6;b["modules"]["ui"]["version"]=2;b["modules"]["runtime"]["version"]=2
        self.assertEqual(plan(self.old,"0.1.5-alpha",6,["modules/content.json"],b,a,self.v),(False,True))
    def test_validation_only_no_build(self):
        self.assertEqual(plan(self.old,"0.1.5-alpha",6,["scripts/validate-modules.py","tests/test_modular_content.py"],self.content,self.content,self.v),(False,False))
    def test_mixed_change_cannot_skip_core(self):
        with self.assertRaises(ValueError):plan(self.old,"0.1.5-alpha",6,["modules/content.json","android/app/src/main/java/UiRenderer.java"],self.content,self.previous,self.v)

    def test_backend_does_not_force_apk(self):
        self.assertEqual(plan(self.old,"0.1.5-alpha",6,["supabase/functions/gemini-chat/index.ts","supabase/config.toml"],self.content,self.content,self.v),(False,False))
        self.assertEqual(plan(self.old,"0.1.5-alpha",6,["supabase/functions/gemini-chat/routing.ts","modules/content.json"],self.content,self.previous,self.v),(False,True))
    def test_backend_cannot_mask_native_change(self):
        with self.assertRaises(ValueError):plan(self.old,"0.1.5-alpha",6,["supabase/functions/gemini-chat/index.ts","android/app/src/main/java/Core.java"],self.content,self.content,self.v)
