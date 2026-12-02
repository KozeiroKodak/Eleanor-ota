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
    [[ "$actual" == "$2" ]] || { echo "Source main changed: expected $2, actual $actual" >&2; exit 1; }
    ;;
  ci)
    sha="$2"
    [[ "$sha" =~ ^[a-f0-9]{40}$ ]]
    url="https://api.github.com/repos/KozeiroKodak/Eleanor/actions/runs?head_sha=$sha&event=push&per_page=30"
    tmp="$(mktemp)"
    trap 'rm -f "$tmp"' EXIT
    args=(--fail --silent --show-error --connect-timeout 10 --max-time 30 --retry 2 --retry-delay 2 --header 'Accept: application/vnd.github+json' --header 'X-GitHub-Api-Version: 2022-11-28' --output "$tmp")
    # The OTA repository token may have cross-repository restrictions.
    # Only fall back to the public API if the authenticated request fails.
    if [[ -n "${GH_TOKEN:-}" ]] && curl "${args[@]}" --header "Authorization: Bearer $GH_TOKEN" "$url"; then
      :
    else
      echo 'Authenticated CI query unavailable; trying public endpoint' >&2
      curl "${args[@]}" "$url" || { echo 'Cannot verify source CI; refusing publication' >&2; exit 1; }
    fi
    python3 - "$tmp" "$sha" <<'PY'
import json,sys
with open(sys.argv[1]) as f:
    data=json.load(f)
runs=[r for r in data["workflow_runs"] if r["name"]=="Update" and r["head_sha"]==sys.argv[2] and r["event"]=="push" and r["head_branch"]=="main"]
print((runs[0]["conclusion"] or "pending") if runs else "pending")
PY
    ;;
  *) echo 'Usage: source-gate.sh head|verify SHA|ci SHA' >&2; exit 2 ;;
esac
