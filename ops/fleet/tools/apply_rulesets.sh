#!/usr/bin/env bash
# Apply the main-protection ruleset to repositories that support it.
#
# Rulesets on private repositories require GitHub Pro/Team; on the free plan
# the API returns 403 "Upgrade to GitHub Pro". Public repositories are covered.
#
# Usage:
#   tools/apply_rulesets.sh                 # print the plan only (default)
#   tools/apply_rulesets.sh --apply         # create/update rulesets
#   tools/apply_rulesets.sh --apply --repo RP13
#   tools/apply_rulesets.sh --apply --checks "RP13 tests"
#
# Required status checks must match job names that actually report on a PR.
# When fleet.json lists none, the script probes the latest successful run and
# uses its job names, then still asks you to confirm by printing the plan.

set -euo pipefail
cd "$(dirname "$0")/.."

APPLY=0
ONLY=""
OVERRIDE_CHECKS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --apply) APPLY=1; shift ;;
    --repo) ONLY="$2"; shift 2 ;;
    --checks) OVERRIDE_CHECKS="$2"; shift 2 ;;
    *) echo "unknown argument: $1" >&2; exit 2 ;;
  esac
done

OWNER=$(python3 -c 'import json;print(json.load(open("fleet.json"))["owner"])')
RULE_FILE=governance/rulesets/main-protection.json

repos=$(python3 - <<'PY'
import json
cfg = json.load(open("fleet.json"))
for r in cfg["repos"]:
    print(f'{r["name"]}\t{r["visibility"]}\t{r["gate"]}\t{",".join(r["checks"])}')
PY
)

probe_checks() {
  local repo="$1"
  gh api "repos/$OWNER/$repo/actions/runs?status=success&per_page=1" \
    --jq '.workflow_runs[0].id' 2>/dev/null |
    while read -r run; do
      [ -n "$run" ] && gh api "repos/$OWNER/$repo/actions/runs/$run/jobs" \
        --jq '[.jobs[].name]|join(",")' 2>/dev/null
    done
}

while IFS=$'\t' read -r name vis gate checks; do
  [ -n "$ONLY" ] && [ "$name" != "$ONLY" ] && continue
  if [ "$gate" != "ruleset" ]; then
    printf '%-22s skip  (gate=%s)\n' "$name" "$gate"
    continue
  fi
  if [ "$vis" != "public" ]; then
    printf '%-22s skip  (private: rulesets need GitHub Pro)\n' "$name"
    continue
  fi

  if [ -n "$OVERRIDE_CHECKS" ]; then
    checks="$OVERRIDE_CHECKS"
  elif [ -z "$checks" ]; then
    checks=$(probe_checks "$name" || true)
  fi
  if [ -z "$checks" ]; then
    printf '%-22s skip  (no status checks resolved; pass --checks)\n' "$name"
    continue
  fi

  body=$(python3 - <<PY
import json
base = json.load(open("$RULE_FILE"))
names = [c.strip() for c in """$checks""".split(",") if c.strip()]
for rule in base["rules"]:
    if rule["type"] == "required_status_checks":
        rule["parameters"]["required_status_checks"] = [
            {"context": n, "integration_id": None} for n in names
        ]
print(json.dumps(base))
PY
)

  printf '%-22s %s  checks=%s\n' "$name" "$([ $APPLY -eq 1 ] && echo apply || echo plan)" "$checks"
  if [ $APPLY -eq 1 ]; then
    existing=$(gh api "repos/$OWNER/$name/rulesets" --jq '[.[]|select(.name=="main-protection")|.id][0]' 2>/dev/null || true)
    if [ -n "$existing" ] && [ "$existing" != "null" ]; then
      gh api -X PUT "repos/$OWNER/$name/rulesets/$existing" --input - <<< "$body" --jq '.id' >/dev/null
      echo "                       updated ruleset $existing"
    else
      gh api -X POST "repos/$OWNER/$name/rulesets" --input - <<< "$body" --jq '.id' >/dev/null
      echo "                       created ruleset"
    fi
  fi
done <<< "$repos"

[ $APPLY -eq 1 ] || echo; [ $APPLY -eq 1 ] || echo "Plan only. Re-run with --apply to write."
