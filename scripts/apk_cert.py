"""Strict single-certificate verification for the pinned Android build tools."""
import re
from manifest import require

def verify_certificate_output(output, expected):
    require(re.fullmatch(r"[a-fA-F0-9]{64}", expected), "invalid expected certificate")
    # Build tools 35 use numbered signers. Newer releases may report per-scheme
    # signers; do not silently accept an unsupported format or rotated keys.
    matches = re.findall(r"^Signer #([0-9]+) certificate SHA-256 digest:\s*([a-fA-F0-9]{64})\s*$", output, re.M)
    require(len(matches)==1 and matches[0][0]=="1",
            "unexpected apksigner signer output (expected one numbered signer): "+repr(output[:4000]))
    actual=matches[0][1].lower()
    require(actual==expected.lower(), "APK certificate mismatch: expected "+expected.lower()+", actual "+actual)
    return actual
