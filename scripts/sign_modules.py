"""Sign exact UTF-8 bytes; verify both prior and new envelope using APK cert."""
import base64,json,runpy,subprocess,sys,tempfile
from pathlib import Path
def run(*args):subprocess.run(args,check=True)
def verify(raw,key,tmp):
    e=json.loads(raw);assert set(e)=={"payload","signature"}
    p=base64.b64decode(e["payload"],validate=True);s=base64.b64decode(e["signature"],validate=True)
    (tmp/"payload").write_bytes(p);(tmp/"sig").write_bytes(s)
    run("openssl","dgst","-sha256","-verify",str(key),"-signature",str(tmp/"sig"),str(tmp/"payload"))
    return json.loads(p)
def sign(source,private,public,dest):
    validator=runpy.run_path(str(source/"scripts/validate-modules.py"))
    data=validator["validate"](json.loads((source/"modules/content.json").read_text()))
    with tempfile.TemporaryDirectory() as d:
        tmp=Path(d)
        if dest.exists():
            previous=verify(dest.read_text(),public,tmp)
            validator["upgrade"](previous,data)
        p=json.dumps(data,ensure_ascii=False,separators=(",",":"),sort_keys=True).encode()
        (tmp/"payload").write_bytes(p)
        run("openssl","dgst","-sha256","-sign",str(private),"-out",str(tmp/"sig"),str(tmp/"payload"))
        envelope=json.dumps({"payload":base64.b64encode(p).decode(),"signature":base64.b64encode((tmp/"sig").read_bytes()).decode()},separators=(",",":"))+"\n"
        if len(envelope.encode())>131072:raise ValueError("Envelope too large")
        assert verify(envelope,public,tmp)==data
        dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(envelope)
        print("Signed modules:",data["revision"],len(envelope.encode()),"bytes")
if __name__=="__main__":sign(*map(Path,sys.argv[1:]))
