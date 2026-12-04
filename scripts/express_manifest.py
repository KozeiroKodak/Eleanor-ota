"""Strict data contract shared by Express planning; signing remains release-only."""
import base64,copy,re
PACKAGE="io.github.kozeirokodak.eleanor";BASE="https://github.com/KozeiroKodak/Eleanor-ota/releases/download/"
HEX=re.compile(r"[a-f0-9]{64}");SHA=re.compile(r"[a-f0-9]{40}");VERSION=re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[A-Za-z0-9][A-Za-z0-9.-]*)?")
ROOT={"schema_version","channel","sequence","issued_at_epoch","expires_at_epoch","status","latest","signature"}
LATEST=("version_code","version_name","size_bytes","package_id","sha256","certificate_sha256","source_sha","url","modules_revision","core_schema","runtime_schema","dependencies_sha256")
def require(ok,msg):
    if not ok:raise ValueError(msg)
def identity(m):
    parts=["eleonor-ota-express-v1",m["channel"],str(m["sequence"]),str(m["issued_at_epoch"]),str(m["expires_at_epoch"]),m["status"]]
    if m["latest"] is not None:parts.extend(str(m["latest"][k]) for k in LATEST)
    return "\n".join(parts)
def validate(m,now=None):
    require(type(m) is dict and set(m)==ROOT,"invalid Express root");require(m["schema_version"]==2 and m["channel"] in ("preview","official"),"invalid Express identity")
    require(type(m["sequence"]) is int and m["sequence"]>0,"invalid Express sequence");issued=m["issued_at_epoch"];expires=m["expires_at_epoch"]
    require(type(issued) is int and type(expires) is int and issued>0 and issued<expires and expires-issued<=7*86400000,"invalid Express window")
    if now is not None:require(issued<=now+300000 and expires>now,"stale Express manifest")
    require(m["status"] in ("available","unreleased"),"invalid Express status")
    if m["status"]=="unreleased":require(m["latest"] is None,"unreleased has artifact")
    else:
        x=m["latest"];require(type(x) is dict and set(x)==set(LATEST),"invalid Express artifact fields")
        require(type(x["version_code"]) is int and x["version_code"]>0 and type(x["size_bytes"]) is int and x["size_bytes"]>0,"invalid Express APK values")
        require(type(x["version_name"]) is str and VERSION.fullmatch(x["version_name"]) and x["package_id"]==PACKAGE,"invalid Express package")
        for k,p in (("sha256",HEX),("certificate_sha256",HEX),("dependencies_sha256",HEX),("source_sha",SHA)):require(type(x[k]) is str and p.fullmatch(x[k]),"invalid "+k)
        require(x["url"]==BASE+"v"+x["version_name"]+"/eleanor.apk","invalid Express URL")
        require(all(type(x[k]) is int and x[k]>=0 for k in ("modules_revision","core_schema","runtime_schema")) and x["core_schema"]>0 and x["runtime_schema"]>0,"invalid compatibility set")
    try:sig=base64.b64decode(m["signature"],validate=True)
    except Exception as e:raise ValueError("invalid Express signature encoding") from e
    require(64<=len(sig)<=512,"invalid Express signature size");return m
def promote(preview,sequence,issued,expires,signature):
    validate(preview);require(preview["channel"]=="preview" and preview["status"]=="available","Preview artifact unavailable")
    out=copy.deepcopy(preview);out.update(channel="official",sequence=sequence,issued_at_epoch=issued,expires_at_epoch=expires,signature=signature);validate(out);require(out["latest"]==preview["latest"],"Official rebuilt");return out
