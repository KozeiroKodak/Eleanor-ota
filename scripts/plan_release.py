"""Plan core vs signed content release from exact main checkout."""
import base64, json, os, re, runpy, subprocess
from pathlib import Path
from manifest import validate, require
def core_path(p):
    if p in ("modules/content.json","scripts/validate-modules.py") or p.startswith(("docs/","tests/",".github/","android/app/src/test/")) or p.endswith(".md"): return False
    # Server source is deployed independently; Android build has no dependency on it.
    if p.startswith("supabase/functions/") or p == "supabase/config.toml": return False
    return True
def plan(old,version,code,changed,content,previous,validator):
    validate(old);validator["validate"](content)
    current=old["latest"]
    require(current is not None,"initial core must be published via existing bootstrap")
    require(code>=current["version_code"],"core downgrade")
    core=code>current["version_code"]
    require(core or version==current["version_name"],"version name changed without code bump")
    require(core or not any(core_path(p) for p in changed),"core files changed without versionCode bump")
    require(not core or version!=current["version_name"],"new code requires new version name")
    require(content["min_core"]<=code,"content needs newer core")
    modules=previous!=content
    if previous is not None and modules:validator["upgrade"](previous,content)
    return core,modules
def main():
    source=Path("source");old=json.loads(Path("manifest.json").read_text())
    g=(source/"android/app/build.gradle").read_text()
    code=int(re.search(r"(?m)^\s*versionCode\s+(\d+)",g).group(1))
    version=re.search(r"""(?m)^\s*versionName\s+['"]([^'"]+)""",g).group(1)
    requested=os.environ.get("REQUEST_VERSION","")
    require(not requested or requested==version,"release request version does not match source")
    old_sha=old["latest"]["source_sha"]
    subprocess.run(["git","-C",str(source),"merge-base","--is-ancestor",old_sha,"HEAD"],check=True)
    changed=subprocess.check_output(["git","-C",str(source),"diff","--name-only",old_sha,"HEAD"],text=True).splitlines()
    data=json.loads((source/"modules/content.json").read_text())
    signed=Path("modules/signed.json");prev=json.loads(base64.b64decode(json.loads(signed.read_text())["payload"],validate=True)) if signed.exists() else None
    validator=runpy.run_path(str(source/"scripts/validate-modules.py"))
    core,modules=plan(old,version,code,changed,data,prev,validator)
    print(f"Core build={core}; content={modules}; version={version}; revision={data['revision']}")
    with open(os.environ["GITHUB_OUTPUT"],"a") as f:
        f.write(f"core={str(core).lower()}\nmodules={str(modules).lower()}\nversion={version}\n")
if __name__=="__main__":main()
