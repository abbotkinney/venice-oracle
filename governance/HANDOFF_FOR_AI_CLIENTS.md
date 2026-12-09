# Venice Oracle — AI Client Handoff

**Version:** 0.1.1  
**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

## Mission
Venice Oracle is the cross-project governance, shared institutional-memory, registry, and coordination layer. It records project authorities, decisions, agents/resources, and verification evidence. It is an index and governance layer—not the owner of every project's code and not a required runtime dependency.

## Authority rules
1. Each project repository is authoritative for its own implementation, issues, releases, and project documentation unless an approved decision says otherwise.
2. A protocol specification is authoritative only in its designated source repository and version. Oracle indexes it; Oracle does not silently redefine it.
3. Oracle is authoritative for its own approved governance records.
4. Mirrors, exports, caches, dashboards, summaries, and AI responses do not outrank their declared source.
5. When sources conflict, preserve the conflict, cite each source and timestamp, and request an authorized decision.
6. Local Venice Bridge/network functions must continue if Oracle is unreachable; use validated local caches and explicitly scoped queues where appropriate.

## AI implementation and delivery
AI clients are expected to implement authorized tasks, not merely propose them. When the owner explicitly authorizes a task, an AI client may:
1. Inspect the repository, current branch, issues, history, and applicable specifications.
2. Create or use an isolated feature branch.
3. Implement requested code, documentation, tests, and configuration within scope.
4. Run relevant checks, recording exact commands and outcomes.
5. Fix failures within the authorized scope.
6. Commit changes and open or update a pull request.
7. Respond to review comments and continue implementation.
8. Report exact commits, changed files, test results, and limitations.

Prefer a complete implementation over a proposal unless the task itself is to produce a proposal or design.

### Approval boundaries
- An explicitly authorized task permits implementation on an isolated branch.
- AI clients must not merge their own pull requests.
- Merging follows the repository's independent review and approval process.
- Frozen protocol changes require explicit authorization and compatibility evidence.
- Canonical Oracle record changes follow SYSTEM_OF_RECORD.md.
- Deployment, DNS, firewall, VPN, credential, production-service, and live-hardware changes require explicit authorization.
- Never commit secrets, private keys, bearer tokens, passwords, or recovery codes.

A human approval requirement for canonical data does not prohibit ordinary software implementation. Independent review does not prohibit an AI from preparing a complete implementation.

## Completion reporting
Report separately: implemented; checks run; checks passed/failed/not run; PR opened/updated; independent review completed; merged; deployed. A plan, branch, or PR is not equivalent to a merged or deployed feature.

## Operating principles
Least privilege; provenance; reversibility; local-first resilience; explicit trust; no secrets in Git. Discovery does not imply authorization, and a reachable endpoint is not automatically trusted.

## Current scope
Oracle 0.1 is documentation and registry first. No database, API, dashboard, agent runner, discovery daemon, or runtime integration is assumed to exist.

## AI startup checklist
Read this handoff and SYSTEM_OF_RECORD.md; consult relevant registry entries; follow links to authoritative sources; verify current state; distinguish reported, observed, verified, proposed, stale, and unknown; work only within explicit authorization; record meaningful decisions without copying secrets.
