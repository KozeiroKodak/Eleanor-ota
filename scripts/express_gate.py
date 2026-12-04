"""Fail-closed verification of the exact draft PR and its existing required gates."""
import argparse,json,os,urllib.request
API="https://api.github.com/repos/KozeiroKodak/Eleanor"
def require(ok,msg):
    if not ok:raise ValueError(msg)
def evaluate(pr,runs,jobs,sha,number,require_android):
    require(number==32 and pr["number"]==number and pr["state"]=="open" and pr["draft"] is True,"source PR is not an open draft");require(pr["head"]["sha"]==sha and pr["base"]["ref"]=="main" and pr["head"]["repo"]["full_name"]=="KozeiroKodak/Eleanor" and pr["head"]["ref"]=="develop/0.1.34-final-core36","source PR identity mismatch")
    selected={}
    for name in ("Update","Brain evaluation (no APK)"):
        found=[r for r in runs if r["name"]==name and r["head_sha"]==sha and r["event"]=="pull_request"]
        found.sort(key=lambda r:(r.get("run_number",0),r.get("run_attempt",0),r["id"]),reverse=True);require(found and found[0]["status"]=="completed" and found[0]["conclusion"]=="success","required PR gate missing: "+name);selected[name]=found[0]
    update=jobs[selected["Update"]["id"]];brain=jobs[selected["Brain evaluation (no APK)"]["id"]]
    require(any(j["name"]=="foundation" and j["conclusion"]=="success" for j in update),"foundation gate missing")
    if require_android:
        android=[j for j in update if j["name"]=="android-pr"];require(len(android)==1 and android[0]["conclusion"]=="success","Android gate missing");require(any(s["name"]=="Compile and test changed Android core" and s["conclusion"]=="success" for s in android[0].get("steps",[])),"Android compile/JUnit/lint missing")
    compare=[j for j in brain if j["name"]=="compare"];require(len(compare)==1 and compare[0]["conclusion"]=="success","Brain compare missing");require(any(s["name"]=="Verify model bytes and compare policies" and s["conclusion"]=="success" for s in compare[0].get("steps",[])),"Brain inference comparison missing");return True
def get(path):
    req=urllib.request.Request(API+path,headers={"Accept":"application/vnd.github+json","Authorization":"Bearer "+os.environ["GH_TOKEN"],"X-GitHub-Api-Version":"2022-11-28"});return json.load(urllib.request.urlopen(req,timeout=30))
def main():
    p=argparse.ArgumentParser();p.add_argument("sha");p.add_argument("pr",type=int);p.add_argument("--require-android",action="store_true");a=p.parse_args();pr=get("/pulls/"+str(a.pr));runs=get("/actions/runs?head_sha="+a.sha+"&event=pull_request&per_page=30")["workflow_runs"];ids=[r["id"] for r in runs if r["name"] in ("Update","Brain evaluation (no APK)")];jobs={i:get("/actions/runs/"+str(i)+"/jobs?per_page=100")["jobs"] for i in ids};evaluate(pr,runs,jobs,a.sha,a.pr,a.require_android);print("Express source gates OK")
if __name__=="__main__":main()
