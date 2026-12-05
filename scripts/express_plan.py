"""Create a read-only Express publication plan from one exact Eleanor commit."""
import argparse,hashlib,json,os,re,subprocess
from pathlib import Path
from express_manifest import validate
def classify(paths):
    out={"modular":[],"native":[],"backend":[],"documentation":[]}
    for p in paths:
        if p=="modules/content.json":kind="modular"
        elif p.startswith("supabase/functions/") or p=="supabase/config.toml":kind="backend"
        elif p.startswith(("docs/","tests/","android/app/src/test/",".github/")) or p.endswith(".md") or p=="scripts/validate-modules.py":kind="documentation"
        else:kind="native"
        out[kind].append(p)
    return out
def build_plan(channel,source_sha,version,code,module_revision,changed,legacy,existing=None,global_code=None):
    groups=classify(changed);current=legacy["latest"];apk=bool(groups["native"]) or code>current["version_code"]
    floor=current["version_code"] if global_code is None else max(current["version_code"],global_code);assert code>=floor,"global versionCode downgrade"
    if groups["native"]:assert code>current["version_code"],"native change requires versionCode bump"
    if not apk:assert code==current["version_code"] and version==current["version_name"],"maintenance changed APK identity"
    high=0
    if existing is not None:validate(existing);assert existing["channel"]==channel;high=existing["sequence"]
    dependency={"source_sha":source_sha,"modules_revision":module_revision,"core_schema":1,"runtime_schema":1,"classification":groups}
    dependency_sha=hashlib.sha256(json.dumps(dependency,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    return {"schema":1,"dry_run":True,"channel":channel,"sequence":high+1,"source_sha":source_sha,"version_name":version,"version_code":code,"modules_revision":module_revision,"core_schema":1,"runtime_schema":1,"dependencies_sha256":dependency_sha,"classification":groups,"apk_required":apk,"modules_only":bool(groups["modular"]) and not apk,"requires_signing":True,"publish":False}
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--sha",required=True);p.add_argument("--channel",choices=("preview","official"),required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();assert re.fullmatch(r"[a-f0-9]{40}",a.sha)
    assert subprocess.check_output(["git","-C",str(a.source),"rev-parse","HEAD"],text=True).strip()==a.sha
    legacy=json.loads(Path("manifest.json").read_text());old=legacy["latest"]["source_sha"];subprocess.run(["git","-C",str(a.source),"merge-base","--is-ancestor",old,"HEAD"],check=True)
    changed=subprocess.check_output(["git","-C",str(a.source),"diff","--name-only",old,"HEAD"],text=True).splitlines();gradle=(a.source/"android/app/build.gradle").read_text();code=int(re.search(r"(?m)^\s*versionCode\s+(\d+)",gradle).group(1));version=re.search(r"(?m)^\s*versionName\s+['\"]([^'\"]+)",gradle).group(1);modules=json.loads((a.source/"modules/content.json").read_text())
    existing_path=Path("channels")/a.channel/"manifest.json";existing=json.loads(existing_path.read_text()) if existing_path.exists() else None;global_code=legacy["latest"]["version_code"]
    for channel in ("preview","official"):
        path=Path("channels")/channel/"manifest.json"
        if path.exists():item=json.loads(path.read_text());validate(item);global_code=max(global_code,item["latest"]["version_code"] if item["latest"] else 0)
    if a.channel=="official":
        preview_path=Path("channels/preview/manifest.json");assert preview_path.exists(),"Official requires a signed Preview manifest";preview=json.loads(preview_path.read_text());validate(preview);assert preview["latest"]["source_sha"]==a.sha,"Official source differs from Preview"
    plan=build_plan(a.channel,a.sha,version,code,modules["revision"],changed,legacy,existing,global_code)
    if a.channel=="official":plan["promote_exact_artifact"]=preview["latest"];plan["rebuild"]=False
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(plan,indent=2,ensure_ascii=False)+"\n")
    if "GITHUB_OUTPUT" in os.environ:
        with open(os.environ["GITHUB_OUTPUT"],"a") as f:f.write("apk_required="+str(plan["apk_required"]).lower()+"\n")
    print(json.dumps({"channel":a.channel,"sequence":plan["sequence"],"apk_required":plan["apk_required"],"modules_only":plan["modules_only"]}))
if __name__=="__main__":main()
