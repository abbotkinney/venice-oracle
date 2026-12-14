# Venice Ops

Fleet-level operations for the Venice stack: what is red, what is stuck, and
what gets woken up to fix it.

This repository layer is separate from the protocol and product repositories on
purpose. It reads them; it does not own their code.

## Contents

| Path | Purpose |
|---|---|
| `fleet.json` | Inventory: every repo, its role, visibility, merge gate, watched checks. |
| `tools/fleet_status.py` | Read-only status report across the fleet. Standard library only. |
| `tools/apply_rulesets.sh` | Applies `main-protection` to repositories that support rulesets. |
| `.github/workflows/ai-fix-dispatch.yml` | Per-repo: turns a red check into one deduplicated repair request. |
| `.github/workflows/fleet-status.yml` | Daily fleet report committed to `audit/`. |
| `governance/AUTOMATION_AND_REPAIR.md` | Authority, wake conditions, budget caps, escalation. |
| `governance/rulesets/main-protection.json` | Default-branch ruleset template. |

## Quick start

```sh
python3 ops/fleet/tools/fleet_status.py            # whole fleet
python3 ops/fleet/tools/fleet_status.py --repo RP13 --json
tools/apply_rulesets.sh                            # plan
tools/apply_rulesets.sh --apply --repo RP13        # write
```

`fleet_status.py` is read-only and needs only `gh` authentication. Exit code is
1 when any blocker exists, so it can gate a scheduled job.

## Installing repair dispatch in a repository

1. Copy `.github/workflows/ai-fix-dispatch.yml` to `.github/workflows/`.
2. Edit `WATCHED_WORKFLOWS` and the `workflows:` list to that repository's
   workflow display names.
3. Set repository variables `AI_AUTOFIX=on` and `AI_FIX_DAILY_CAP=3`.
4. Optionally add the `PPLX_FIX_WEBHOOK` secret. Without it the workflow still
   opens a triage issue and stops there.

The workflow never pushes. It records the failure, deduplicates, and hands one
bounded request to the repair agent, which opens a PR.

## Design constraints

- Private repositories on the free plan cannot use rulesets (403). Their gate is
  `advisory` until the plan changes.
- The daily cap is enforced by counting issues, so the issue tracker is the
  budget ledger. Deleting issues raises the cap; that is deliberate.
- Nothing here polls. Every run has a triggering event and a ledger entry.
