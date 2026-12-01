import json
import re
import sys
from pathlib import Path

PACKAGE = "io.github.kozeirokodak.eleanor"
BASE = "https://github.com/KozeiroKodak/Eleanor-ota/releases/download/"
HEX = re.compile(r"[a-f0-9]{64}")
SHA = re.compile(r"[a-f0-9]{40}")
VERSION = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+(?:-[a-zA-Z0-9][a-zA-Z0-9.-]*)?")

def require(condition, message):
    if not condition:
        raise ValueError(message)

def validate(m):
    require(type(m) is dict, "manifest must be an object")
    require(set(m) == {"schema_version", "channel", "status", "latest"}, "invalid manifest keys")
    require(type(m["schema_version"]) is int and m["schema_version"] == 1, "invalid schema")
    require(m["channel"] == "alpha", "invalid channel")
    if m["status"] == "unreleased":
        require(m["latest"] is None, "unreleased must have no latest")
        return m
    require(m["status"] == "available", "invalid status")
    x = m["latest"]
    require(type(x) is dict and set(x) == {"version_name", "version_code", "source_sha", "package_id", "sha256", "size_bytes", "certificate_sha256", "url"}, "invalid release keys")
    require(type(x["version_code"]) is int and 0 < x["version_code"] <= 2100000000, "invalid version_code")
    require(type(x["size_bytes"]) is int and x["size_bytes"] > 0, "invalid size")
    require(type(x["version_name"]) is str and VERSION.fullmatch(x["version_name"]), "invalid version_name")
    require(x["package_id"] == PACKAGE, "invalid package")
    for key, pattern in (("sha256", HEX), ("certificate_sha256", HEX), ("source_sha", SHA)):
        require(type(x[key]) is str and pattern.fullmatch(x[key]), "invalid " + key)
    require(x["url"] == BASE + "v" + x["version_name"] + "/eleanor.apk", "invalid download URL")
    return m

def promote(old, release):
    validate(old)
    new = validate({"schema_version": 1, "channel": "alpha", "status": "available", "latest": release})
    if old["latest"]:
        require(release["version_code"] > old["latest"]["version_code"], "version_code must increase")
        require(release["version_name"] != old["latest"]["version_name"], "version_name must change")
        require(release["certificate_sha256"] == old["latest"]["certificate_sha256"], "certificate changed")
    return new

if __name__ == "__main__":
    validate(json.loads(Path(sys.argv[1]).read_text()))
    print("Manifest OK")
