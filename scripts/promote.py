import hashlib
import json
import os
import re
import subprocess
from pathlib import Path
from manifest import BASE, PACKAGE, HEX, SHA, VERSION, promote, require

tag = os.environ["RELEASE_TAG"]
source = os.environ["SOURCE_SHA"]
cert = os.environ["APK_CERT_SHA256"].lower()
require(tag.startswith("v") and VERSION.fullmatch(tag[1:]), "invalid tag")
require(SHA.fullmatch(source), "invalid source SHA")
require(HEX.fullmatch(cert), "configure APK_CERT_SHA256 before publishing")
apk = Path("dist/eleanor.apk")
require(apk.is_file(), "APK missing")
tools = Path(os.environ["ANDROID_HOME"]) / "build-tools"
candidates = [p for p in tools.iterdir() if (p / "apksigner").is_file() and (p / "aapt").is_file() and (p / "zipalign").is_file()]
require(bool(candidates), "Android build tools unavailable")
bt = max(candidates, key=lambda p: tuple(int(n) for n in re.findall(r"\d+", p.name)))
def run(*args):
    return subprocess.check_output(args, text=True, stderr=subprocess.STDOUT)
run(str(bt / "zipalign"), "-c", "-P", "16", "4", str(apk))
signed = run(str(bt / "apksigner"), "verify", "--print-certs", str(apk))
certs = re.findall(r"Signer #\d+ certificate SHA-256 digest: ([a-fA-F0-9]+)", signed)
require(len(certs) == 1 and certs[0].lower() == cert, "wrong APK signing certificate")
badging = run(str(bt / "aapt"), "dump", "badging", str(apk))
match = re.search(r"^package: name='([^']+)' versionCode='(\d+)' versionName='([^']+)'", badging, re.M)
require(match is not None, "cannot read APK metadata")
package, code, version = match.groups()
require(package == PACKAGE and "v" + version == tag, "APK package or version mismatch")
require("sdkVersion:'29'" in badging, "APK minSdk must be Android 10 (29)")
require(all("'"+abi+"'" in badging for abi in ("arm64-v8a","armeabi-v7a","x86_64","x86")), "missing supported ABI")
with apk.open("rb") as f:
    digest = hashlib.file_digest(f, "sha256").hexdigest()
release = {"version_name": version, "version_code": int(code), "source_sha": source,
           "package_id": package, "sha256": digest, "size_bytes": apk.stat().st_size,
           "certificate_sha256": cert, "url": BASE + tag + "/eleanor.apk"}
path = Path("manifest.json")
old = json.loads(path.read_text())
new = promote(old, release)
path.write_text(json.dumps(new, indent=2) + "\n")
print("APK verified; manifest ready")
