#!/usr/bin/env bash
# Fail closed; git refs need no REST quota. Authenticate CI queries first.
set -euo pipefail
head_sha() {
  local ref
  ref="$(git ls-remote --exit-code https://github.com/KozeiroKodak/Eleanor.git refs/heads/main)"
  local sha
  sha="$(printf '%s\n' "$ref" | awk '$2=="refs/heads/main" {print $1}')"
  [[ "$sha" =~ ^[a-f0-9]{40}$ ]] || { echo 'Cannot determine exact source main' >&2; return 1; }
  printf '%s\n' "$sha"
}
case "${1:-}" in
  head) head_sha ;;
  verify)
    [[ "$2" =~ ^[a-f0-9]{40}$ ]]
    actual="$(head_sha)"
    if [[ "$actual" != "$2" ]]; then
      tmp="$(mktemp)"
      trap 'rm -f "$tmp"' EXIT
      url="https://api.github.com/repos/KozeiroKodak/Eleanor/compare/$2...$actual"
      args=(--fail --silent --show-error --connect-timeout 10 --max-time 30 --retry 2 --retry-delay 2 --header 'Accept: application/vnd.github+json' --header 'X-GitHub-Api-Version: 2022-11-28' --output "$tmp")
      if [[ -n "${GH_TOKEN:-}" ]]; then args+=(--header "Authorization: Bearer $GH_TOKEN"); fi
      curl "${args[@]}" "$url" || { echo "Cannot compare source main; refusing publication" >&2; exit 1; }
      python3 - "$tmp" <<'PY' || { echo "Source main changed outside documentation: expected $2, actual $actual" >&2; exit 1; }
import json,sys
data=json.load(open(sys.argv[1]))
files=data.get("files",[])
assert data.get("status") in ("ahead","identical")
assert files and all(f.get("filename")=="docs/PROJECT_STATUS.txt" for f in files)
PY
      echo "Source main advanced only in docs/PROJECT_STATUS.txt; runtime source remains frozen at $2" >&2
    fi
    ;;
  ci)
    sha="$2"
    [[ "$sha" =~ ^[a-f0-9]{40}$ ]]
    url="https://api.github.com/repos/KozeiroKodak/Eleanor/actions/runs?head_sha=$sha&event=push&per_page=30"
    tmp="$(mktemp)"
    trap 'rm -f "$tmp"' EXIT
    args=(--fail --silent --show-error --connect-timeout 10 --max-time 30 --retry 2 --retry-delay 2 --header 'Accept: application/vnd.github+json' --header 'X-GitHub-Api-Version: 2022-11-28' --output "$tmp")
    query_ci() {
      if [[ -n "${GH_TOKEN:-}" ]] && curl "${args[@]}" --header "Authorization: Bearer $GH_TOKEN" "$1"; then
        :
      else
        echo 'Authenticated CI query unavailable; trying public endpoint' >&2
        curl "${args[@]}" "$1" || { echo 'Cannot verify source CI; refusing publication' >&2; return 1; }
      fi
    }
    select_ci() {
      python3 - "$tmp" "$sha" <<'PY'
import json,sys
with open(sys.argv[1]) as f:
    data=json.load(f)
required={"Update":".github/workflows/update.yml","Brain evaluation (no APK)":".github/workflows/brain-eval.yml"}
results=[]
for name,path in required.items():
    runs=[r for r in data["workflow_runs"] if r["name"]==name and r.get("path","").split("@",1)[0]==path and r["head_sha"]==sys.argv[2] and r["event"]=="push" and r["head_branch"]=="main"]
    runs.sort(key=lambda r:(r.get("run_number",0),r.get("run_attempt",0),r.get("id",0)),reverse=True)
    results.append((runs[0]["conclusion"] or "pending") if runs and runs[0]["status"]=="completed" else ("pending" if runs else "not_found"))
if "failure" in results or "cancelled" in results or "timed_out" in results: print("failure")
elif "not_found" in results: print("not_found")
elif all(x=="success" for x in results): print("success")
else: print("pending")
PY
    }
    query_ci "$url"
    result="$(select_ci)"
    # The filtered GitHub endpoint can return an empty list even when the
    # exact push run exists. Fall back to recent runs, retaining all checks.
    if [[ "$result" == not_found ]]; then
      query_ci 'https://api.github.com/repos/KozeiroKodak/Eleanor/actions/runs?per_page=100'
      result="$(select_ci)"
    fi
    [[ "$result" != not_found ]] || result=pending
    if [[ "$result" == success ]]; then
      brain_run="$(python3 - "$tmp" "$sha" <<'PY'
import json,sys
runs=[r for r in json.load(open(sys.argv[1]))["workflow_runs"] if r["name"]=="Brain evaluation (no APK)" and r.get("path","").split("@",1)[0]==".github/workflows/brain-eval.yml" and r["head_sha"]==sys.argv[2] and r["event"]=="push" and r["head_branch"]=="main"]
runs.sort(key=lambda r:(r.get("run_number",0),r.get("run_attempt",0),r.get("id",0)),reverse=True)
print(str(runs[0]["id"])+"/attempts/"+str(runs[0].get("run_attempt",1)))
PY
)"
      query_ci "https://api.github.com/repos/KozeiroKodak/Eleanor/actions/runs/$brain_run/jobs?per_page=100"
      result="$(python3 - "$tmp" <<'PY'
import json,sys
jobs=json.load(open(sys.argv[1]))["jobs"]
matches=[j for j in jobs if j["name"]=="compare"]
if len(matches)!=1 or matches[0]["status"]!="completed":print("pending")
elif matches[0]["conclusion"]!="success":print("failure")
else:
    steps=matches[0].get("steps",[])
    required=[s for s in steps if s["name"]=="Verify model bytes and compare policies"]
    if len(required)!=1: print("failure")
    elif required[0]["status"]!="completed": print("pending")
    else: print("success" if required[0]["conclusion"]=="success" else "failure")
PY
)"
    fi
    printf '%s\n' "$result"
    ;;
  *) echo 'Usage: source-gate.sh head|verify SHA|ci SHA' >&2; exit 2 ;;
esac
