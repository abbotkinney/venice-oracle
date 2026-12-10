#!/usr/bin/env python3
"""Fleet status for the Venice stack.

Reads fleet.json, queries GitHub through the `gh` CLI, and reports per-repo
health plus ranked blockers. Standard library only. Read-only: it never
mutates a repository.

Usage:
    python3 tools/fleet_status.py                 # markdown to stdout
    python3 tools/fleet_status.py --json          # machine-readable
    python3 tools/fleet_status.py --repo RP13     # one repo
    python3 tools/fleet_status.py --out audit/FLEET_STATUS.md
Exit code is 0 when every repo is green, 1 when any blocker is found.
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULTS = {
    "max_open_prs": 3,
    "stale_days": 3,
    "fail_lookback_hours": 48,
    "ai_fix_daily_cap": 3,
}
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}


def gh(args: list[str]) -> object | None:
    """Run gh and parse JSON. Returns None on any failure."""
    if not shutil.which("gh"):
        raise SystemExit("gh CLI not found on PATH")
    proc = subprocess.run(
        ["gh", *args], capture_output=True, text=True, timeout=120
    )
    if proc.returncode != 0:
        return None
    out = proc.stdout.strip()
    if not out:
        return None
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return None


INFRA_MARKERS = (
    "job was not started",
    "spending limit",
    "payments have failed",
    "billing",
)


def classify_failure(owner: str, repo: str, run_id: int | None) -> str:
    """Return "infra" when the job never started, else "code".

    A job blocked by account billing is not a code defect: no commit can fix it
    and dispatching a repair agent at it only spends credits.
    """
    if run_id is None:
        return "code"
    jobs = gh(["api", f"repos/{owner}/{repo}/actions/runs/{run_id}/jobs",
               "--jq", "[.jobs[].id]"]) or []
    if isinstance(jobs, str):
        jobs = [int(x) for x in jobs.split() if x.strip().isdigit()]
    for job in jobs if isinstance(jobs, list) else []:
        ann = gh(["api", f"repos/{owner}/{repo}/check-runs/{job}/annotations",
                  "--jq", "[.[]|.message]"]) or []
        text = ann if isinstance(ann, str) else "\n".join(map(str, ann))
        if any(m in text.lower() for m in INFRA_MARKERS):
            return "infra"
    return "code"


def parse_ts(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


def inspect(repo: dict, owner: str, now: datetime, cfg: dict) -> dict:
    full = f"{owner}/{repo['name']}"
    runs = gh([
        "run", "list", "--repo", full, "--limit", "20", "--json",
        "conclusion,workflowName,createdAt,headBranch,databaseId,url",
    ]) or []
    prs = gh([
        "pr", "list", "--repo", full, "--state", "open", "--limit", "50",
        "--json", "number,title,createdAt,isDraft,headRefName,url,mergeable",
    ]) or []

    lookback = now - timedelta(hours=cfg["fail_lookback_hours"])
    recent = [r for r in runs if (parse_ts(r.get("createdAt")) or now) >= lookback]
    failures = [r for r in recent if r.get("conclusion") == "failure"]

    failing_checks: dict[str, dict] = {}
    for run in failures:
        key = run.get("workflowName") or "unknown"
        failing_checks.setdefault(key, run)

    infra_runs = [r for r in failures
                  if classify_failure(owner, repo["name"], r.get("databaseId")) == "infra"]
    code_runs = [r for r in failures if r not in infra_runs]

    pr_titles: dict[str, int] = {}
    for pr in prs:
        pr_titles[pr["title"].strip().lower()] = pr_titles.get(pr["title"].strip().lower(), 0) + 1
    duplicate_titles = {t: n for t, n in pr_titles.items() if n > 1}

    prs_with_conflicts = [p for p in prs if p.get("mergeable") == "CONFLICTING"]

    blockers: list[dict] = []
    if infra_runs and not code_runs:
        blockers.append({
            "repo": repo["name"],
            "severity": "high",
            "kind": "infra-blocked",
            "detail": "jobs never start: Actions billing/spending limit "
                      f"({len(infra_runs)} runs). No code change can fix this.",
            "evidence": infra_runs[0].get("url"),
        })
    for name, run in failing_checks.items():
        if run in infra_runs:
            continue
        blockers.append({
            "repo": repo["name"],
            "severity": "critical" if repo["role"] in {"protocol-reference", "product", "governance"} else "high",
            "kind": "ci-red",
            "detail": f"{name} failing on {run.get('headBranch')}",
            "evidence": run.get("url"),
        })
    if len(prs) > cfg["max_open_prs"]:
        blockers.append({
            "repo": repo["name"],
            "severity": "high" if len(prs) > 2 * cfg["max_open_prs"] else "medium",
            "kind": "pr-backlog",
            "detail": f"{len(prs)} open PRs (limit {cfg['max_open_prs']})",
            "evidence": None,
        })
    if duplicate_titles:
        blockers.append({
            "repo": repo["name"],
            "severity": "medium",
            "kind": "duplicate-pr",
            "detail": "; ".join(f"{n}x '{t[:48]}'" for t, n in duplicate_titles.items()),
            "evidence": None,
        })
    if prs_with_conflicts:
        blockers.append({
            "repo": repo["name"],
            "severity": "medium",
            "kind": "pr-conflict",
            "detail": ", ".join(f"#{p['number']}" for p in prs_with_conflicts),
            "evidence": None,
        })
    if not runs and repo["role"] not in {"unclear", "spec"}:
        blockers.append({
            "repo": repo["name"],
            "severity": "low",
            "kind": "no-ci",
            "detail": "no workflow runs recorded",
            "evidence": None,
        })

    last_push = max((parse_ts(p.get("createdAt")) for p in prs), default=None)
    return {
        "repo": repo["name"],
        "role": repo["role"],
        "visibility": repo["visibility"],
        "gate": repo["gate"],
        "open_prs": len(prs),
        "failed_runs_48h": len(failures),
        "infra_blocked_runs": len(infra_runs),
        "code_failure_runs": len(code_runs),
        "failing_checks": sorted(failing_checks),
        "last_activity": last_push.isoformat() if last_push else None,
        "blockers": blockers,
    }


def render(report: dict) -> str:
    lines: list[str] = []
    stamp = report["generated_at"]
    lines.append("# Venice fleet status")
    lines.append("")
    lines.append(f"Generated {stamp} by `tools/fleet_status.py` (read-only).")
    lines.append("")
    lines.append("| Repo | Role | Gate | PRs | Failed 48h | Infra-blocked | Code | Failing checks |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for r in report["repos"]:
        checks = ", ".join(r["failing_checks"]) or "-"
        lines.append(
            f"| {r['repo']} | {r['role']} | {r['gate']} | {r['open_prs']} | "
            f"{r['failed_runs_48h']} | {r['infra_blocked_runs']} | "
            f"{r['code_failure_runs']} | {checks} |"
        )
    lines.append("")
    blockers = report["blockers"]
    lines.append(f"## Blockers ({len(blockers)})")
    lines.append("")
    if not blockers:
        lines.append("None. Every configured repo is green and within PR limits.")
    else:
        for b in blockers:
            ev = f" ([run]({b['evidence']}))" if b["evidence"] else ""
            lines.append(f"- **{b['severity']}** `{b['repo']}` {b['kind']}: {b['detail']}{ev}")
    lines.append("")
    totals = report["totals"]
    lines.append("## Totals")
    lines.append("")
    lines.append(
        f"- {totals['repos']} repos, {totals['red_repos']} red, "
        f"{totals['open_prs']} open PRs, {totals['failed_runs']} failed runs in 48h."
    )
    lines.append(
        f"- {totals['infra_blocked_repos']} repos blocked by Actions billing "
        f"({totals['infra_blocked_runs']} runs that never executed); "
        f"{totals['code_failure_runs']} runs failed on code."
    )
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=str(ROOT / "fleet.json"))
    ap.add_argument("--repo", action="append", default=None)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--out")
    args = ap.parse_args()

    cfg_file = json.loads(Path(args.config).read_text())
    cfg = {**DEFAULTS, **cfg_file.get("defaults", {})}
    owner = cfg_file["owner"]
    now = datetime.now(timezone.utc)

    repos = cfg_file["repos"]
    if args.repo:
        wanted = {r.lower() for r in args.repo}
        repos = [r for r in repos if r["name"].lower() in wanted]
        if not repos:
            raise SystemExit(f"no configured repo matched {args.repo}")

    results = [inspect(r, owner, now, cfg) for r in repos]
    blockers = [b for r in results for b in r["blockers"]]
    blockers.sort(key=lambda b: SEVERITY_ORDER.get(b["severity"], 9))

    report = {
        "generated_at": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "owner": owner,
        "repos": results,
        "blockers": blockers,
        "totals": {
            "repos": len(results),
            "red_repos": sum(1 for r in results if r["failed_runs_48h"]),
            "open_prs": sum(r["open_prs"] for r in results),
            "failed_runs": sum(r["failed_runs_48h"] for r in results),
            "infra_blocked_runs": sum(r["infra_blocked_runs"] for r in results),
            "code_failure_runs": sum(r["code_failure_runs"] for r in results),
            "infra_blocked_repos": sum(1 for r in results if r["infra_blocked_runs"]),
        },
    }

    text = json.dumps(report, indent=2) if args.json else render(report)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text)
        print(f"wrote {out}", file=sys.stderr)
    else:
        print(text)

    return 1 if blockers else 0


if __name__ == "__main__":
    sys.exit(main())
