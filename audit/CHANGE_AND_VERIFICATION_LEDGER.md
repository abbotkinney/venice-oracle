# Change and Verification Ledger

**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

Use this ledger for consequential governance changes and verification milestones. Git commits and PRs remain the detailed implementation record.

## Entry template
### YYYY-MM-DD — Short description
- **Record / project:**
- **Change type:** proposed | implemented | reviewed | merged | deployed | verified
- **Source / commit / PR:**
- **Changed paths:**
- **Checks performed:**
- **Results:** passed | failed | not run
- **Independent review:**
- **Approval:**
- **Limitations / follow-up:**

## 2026-12-09 — Oracle 0.1.1 foundation prepared
- **Record / project:** Venice Oracle
- **Change type:** Implemented on feature branch; draft PR opened.
- **Branch:** governance/oracle-0.1.1
- **PR:** https://github.com/abbotkinney/venice-oracle/pull/1
- **Head commit at foundation entry:** 32a5fad066e3d239c645fa8d34bcb779d6207ef2
- **Changed paths:** README; AI handoff; system-of-record policy; project registry; decision log; agent capability assessment; resource/MCP registry; this verification ledger.
- **Checks performed:** Repository visibility and base branch inspected; PR changed-file list fetched and confirmed eight paths; PR metadata fetched.
- **Results:** PR was open, draft, unmerged, and reported mergeable at the time of inspection. Automated Markdown lint/schema tests were not run.
- **Independent review:** Not completed at foundation entry.
- **Approval:** Owner ratification pending.
- **Limitations:** No API, database, dashboard, live service, or external MCP resource implemented or approved.

## 2026-12-09 — Assertion and governance decision contracts added
- **Record / project:** Venice Oracle governance contracts
- **Change type:** Implemented as proposed documentation on the existing feature branch.
- **Branch:** governance/oracle-0.1.1
- **PR:** https://github.com/abbotkinney/venice-oracle/pull/1
- **Changed paths:**
  - governance/ASSERTION_ENVELOPE.md
  - governance/GOVERNANCE_DECISION_RECORD.md
  - README.md
  - audit/CHANGE_AND_VERIFICATION_LEDGER.md
- **Contract commit SHAs:** 1e39c8ac9ce2d86d0d7b8bd8c807f7a80e87eeb7; 9d2a47a75e095099427a1d5e5478fbedae4e7d1d
- **Checks performed:** Confirmed both new files were created on the feature branch; fetched current README and ledger before sequential updates. Final PR changed-file list and CI have not yet been rechecked.
- **Results:** Documentation changes committed; automated Markdown/schema tests not run.
- **Independent review:** Pending.
- **Approval:** Owner ratification pending; contracts remain proposed and do not authorize production privileges or protocol changes.
- **Limitations / follow-up:** Review canonical JSON profile, issuer/key model, policy versioning, offline revocation semantics, and schema fixtures before implementation. No runtime service, cryptographic verifier, or token issuer implemented.
