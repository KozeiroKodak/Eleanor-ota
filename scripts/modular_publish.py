"""Sign a module revision without rebuilding or republishing the APK."""
import base64, json, runpy, sys, tempfile, urllib.request
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
QUESTION = "Qual versao do aplicativo esta instalada"
ANSWER = "A versao publicada no canal alpha e 0.1.34-alpha, core 36. Este modulo foi assinado sem reinstalar o aplicativo."
def canonical(data):
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
def load():
    content = json.loads((ROOT / "modules/content.json").read_text())
    envelope = json.loads((ROOT / "modules/signed.json").read_text())
    previous = json.loads(base64.b64decode(envelope["payload"], validate=True))
    return content, previous
def manifest():
    return json.loads((ROOT / "manifest.json").read_text())
def assert_maintenance(content, previous):
    if canonical(content) == canonical(previous):
        return "unchanged"
    if content["revision"] != previous["revision"] + 1:
        raise ValueError("revision must advance by one")
    if content["schema"] != 1 or previous["schema"] != 1:
        raise ValueError("schema changed")
    if content["min_core"] != previous["min_core"]:
        raise ValueError("core floor changed")
    if content["min_core"] > manifest()["latest"]["version_code"]:
        raise ValueError("content needs a newer APK")
    current, prior = content["modules"], previous["modules"]
    if set(current) != set(prior):
        raise ValueError("module set changed")
    changed = {name for name in current if current[name] != prior[name]}
    if changed == {"knowledge"}:
        if current["knowledge"]["version"] != prior["knowledge"]["version"] + 1:
            raise ValueError("knowledge version was not incremented")
        if current["knowledge"]["entries"][:-1] != prior["knowledge"]["entries"]:
            raise ValueError("existing knowledge changed")
        added = current["knowledge"]["entries"][-1]
        if added != {"question": QUESTION, "answer": ANSWER}:
            raise ValueError("unexpected knowledge entry")
    elif changed and changed <= {"brain", "integrations"}:
        allowed = {"brain": {"prompt", "plain_gemma"}, "integrations": {"auxiliary_prompt", "live_phrases"}}
        for name in changed:
            a, b = prior[name], current[name]
            if set(a) != set(b) or b["version"] != a["version"] + 1:
                raise ValueError("invalid maintenance version or keys: " + name)
            fields = {key for key in a if a[key] != b[key]} - {"version"}
            if name == "brain" and "plain_gemma" in fields and (type(b["plain_gemma"]) is not int or b["plain_gemma"] not in (0, 1)):
                raise ValueError("invalid plain_gemma flag")
            if not fields or not fields <= allowed[name]:
                raise ValueError("unexpected maintenance fields: " + name)
    else:
        raise ValueError("unexpected module changes")
    return "pending"
def source_sha():
    sha = manifest()["latest"]["source_sha"]
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise ValueError("invalid published source")
    return sha
def fetch_validator(sha):
    url = "https://raw.githubusercontent.com/KozeiroKodak/Eleanor/" + sha + "/scripts/validate-modules.py"
    request = urllib.request.Request(url, headers={"User-Agent": "eleanor-modular"})
    with urllib.request.urlopen(request, timeout=30) as response:
        if response.status != 200:
            raise ValueError("validator unavailable")
        text = response.read().decode()
    if "def upgrade" not in text or "def validate" not in text:
        raise ValueError("validator contract missing")
    return text
def check():
    content, previous = load()
    state = assert_maintenance(content, previous)
    if state == "unchanged":
        return state
    validator = runpy.run_path(str(write_validator()))
    validator["upgrade"](validator["validate"](previous), validator["validate"](content))
    return state
def write_validator():
    path = Path(tempfile.gettempdir()) / "eleanor-validate-modules.py"
    path.write_text(fetch_validator(source_sha()))
    return path
def sign(private, public):
    if check() == "unchanged":
        print("unchanged")
        return
    signer = runpy.run_path(str(ROOT / "scripts/sign_modules.py"))
    with tempfile.TemporaryDirectory() as directory:
        source = Path(directory)
        (source / "scripts").mkdir()
        (source / "modules").mkdir()
        (source / "scripts/validate-modules.py").write_text(fetch_validator(source_sha()))
        (source / "modules/content.json").write_text((ROOT / "modules/content.json").read_text())
        signer["sign"](source, Path(private), Path(public), ROOT / "modules/signed.json")
if __name__ == "__main__":
    command = sys.argv[1]
    if command == "status":
        print(assert_maintenance(*load()))
    elif command == "check":
        print(check())
    elif command == "sign":
        sign(sys.argv[2], sys.argv[3])
    else:
        raise SystemExit("usage: modular_publish.py status|check|sign")
