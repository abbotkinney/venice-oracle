# Automation and Repair Policy

**Status:** PROPOSED — NOT RATIFIED
**Version:** 0.1.0
**Applies to:** every repository listed in `ops/fleet/fleet.json`

## 1. Authority boundary

An automated repair agent may `RESOLVE` and `PROPOSE`. It may never `APPROVE`,
merge, or push to a default branch.

This mirrors the Oscar resolver rule: budgets bound work, they do not grant
authority. A passing check is evidence, not consent.

| Action | Agent | Human |
|---|---|---|
| Open a triage issue on a red check | yes | — |
| Push a branch under `ai/` | yes | — |
| Open or update a repair PR | yes | — |
| Merge to default branch | no | yes |
| Change a workflow, ruleset, or this policy | no | yes |
| Touching `governance/`, `registry/`, `audit/` in venice-oracle | propose only | yes |

## 2. Wake conditions

The agent is woken by exactly three events:

1. A watched workflow completes with `conclusion: failure`.
2. A `ai-fix` issue is opened or commented on by a human.
3. A PR carries the `ai-repair` label and a human requests a fix in a comment.

Nothing else starts a run. No polling, no "check periodically and fix what looks
wrong" behavior: unattended discovery has no bound and no ledger entry.

## 3. Budget rules

Credits are the binding constraint, and no component can read a remaining
balance before spending. The cap therefore lives on the calling side.

- **Per-day cap.** `AI_FIX_DAILY_CAP`, default 3 dispatches per repository per
  UTC day. Enforced by counting `ai-fix` issues created today before dispatch.
- **Per-failure cap.** One dispatch per `(workflow, commit sha)`. A repeat
  failure at the same SHA comments on the existing issue instead of starting a
  new run.
- **Per-branch cap.** One `ai/<slug>` branch per failing SHA. If a branch
  already exists and its PR is open, the new run is suppressed.
- **Cycle guard.** A commit authored by the repair bot never triggers a repair.
  Two consecutive failed repair attempts on the same SHA escalate to a human and
  stop.
- **Kill switch.** `AI_AUTOFIX=off` as a repository variable halts dispatch
  without editing code or pausing anything platform-side.

Monthly ceiling is a human decision recorded in `fleet.json`; when spend reaches
it, set `AI_AUTOFIX=off` in every repository. No automated component may raise
its own ceiling.

## 4. Escalation ladder

| Attempt | Behavior |
|---|---|
| 1 | Patch, run the same check, open a PR with diagnosis. |
| 2 | Patch with a narrower scope; state the earlier attempt and why it failed. |
| 3 | Stop. Comment the diagnosis on the issue and label `needs-human`. |

Escalate immediately, without a third attempt, if the failure is in a
transport, crypto, or wire-format path, or if the fix would change a frozen
format. Those are specification decisions, not repairs.

## 5. Evidence required in every repair PR

1. The failing run URL and the exact check name.
2. Root cause in one or two sentences, or an explicit "not established".
3. The command that was run locally and its result.
4. What was not verified.
5. A diff limited to the failure. Opportunistic refactors are grounds for
   rejection.

## 6. Platform constraints this policy depends on

- Scheduled workflows run on the default branch, minimum interval 5 minutes,
  UTC by default; public repositories disable schedules after 60 days without
  activity.
- Rulesets on private repositories require GitHub Pro or Team; the free plan
  returns 403. On private repos this policy is enforced by review convention and
  the `main-protection` status widget, not by GitHub.
- Webhook payloads are capped at 256 KiB, and an accepted POST means stored, not
  scheduled. Log excerpts are truncated by the sender.
- The native GitHub connector trigger must be installed on the repository before
  per-check filters apply; otherwise use the webhook relay.

## 7. Open decisions

- Whether `Ftw` and `venice-bridge` merge into one workspace or stay separate
  product/spec pairs (their PR backlogs now overlap).
- Whether `kernal` is a real project or an archive candidate. It has CI failures
  and two open PRs but no README.
- Whether `lweb` becomes a client module inside `canoe-browser` or stays a
  standalone protocol surface.
- Whether private repositories move to GitHub Pro, which would make sections 1
  and 6 enforceable rather than conventional.
