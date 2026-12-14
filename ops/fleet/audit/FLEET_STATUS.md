# Venice fleet status

Generated 2026-12-10T07:17:06Z by `tools/fleet_status.py` (read-only).

| Repo | Role | Gate | PRs | Failed 48h | Infra-blocked | Code | Failing checks |
|---|---|---|---|---|---|---|---|
| rp13e | protocol-profile | ruleset | 12 | 5 | 0 | 5 | L-Web Supabase Realtime adapter |
| RP13 | protocol-reference | ruleset | 4 | 9 | 0 | 9 | RP-13 Conformance & Firmware CI, RP13 tests |
| oscar-resolve | resolver | ruleset | 1 | 3 | 0 | 3 | Oscar-resolve checks |
| canoe-browser | client | ruleset | 3 | 14 | 0 | 14 | Canoe Android UDP demo |
| lweb | client | advisory | 2 | 17 | 0 | 17 | Independent review gate, LWeb Python CI |
| venice-oracle | governance | advisory | 6 | 17 | 17 | 0 | Oracle foundation checks |
| Phonecian-bridge | mesh | advisory | 4 | 20 | 20 | 0 | Phonecian Supervisor, Rust CI |
| Phonecian-mirror-lab | mesh-lab | advisory | 7 | 7 | 0 | 7 | Rust CI |
| chirp-bridge | mesh | advisory | 5 | 3 | 1 | 2 | Chirp Foreign Forge Mirrors, Genesis Android |
| Ftw | product | advisory | 0 | 3 | 3 | 0 | FTW checks |
| venice-bridge | product | advisory | 15 | 0 | 0 | 0 | - |
| FTW-ring | spec | advisory | 0 | 0 | 0 | 0 | - |
| kernal | experimental-kernel | advisory | 2 | 20 | 20 | 0 | Rust CI |

## Blockers (26)

- **critical** `RP13` ci-red: RP13 tests failing on integration/kernel-reference-adapter-v0.1 ([run](https://github.com/abbotkinney/RP13/actions/runs/48471271535))
- **critical** `RP13` ci-red: RP-13 Conformance & Firmware CI failing on lweb13-v1-open-join ([run](https://github.com/abbotkinney/RP13/actions/runs/48199382440))
- **high** `rp13e` ci-red: L-Web Supabase Realtime adapter failing on runtime/lweb-supabase-realtime-v0.1 ([run](https://github.com/abbotkinney/rp13e/actions/runs/48492943971))
- **high** `rp13e` pr-backlog: 12 open PRs (limit 3)
- **high** `oscar-resolve` ci-red: Oscar-resolve checks failing on main ([run](https://github.com/abbotkinney/oscar-resolve/actions/runs/48108971028))
- **high** `canoe-browser` ci-red: Canoe Android UDP demo failing on feature/vcf-udp-offline-transport ([run](https://github.com/abbotkinney/canoe-browser/actions/runs/48402599533))
- **high** `lweb` ci-red: LWeb Python CI failing on integration/local-resolver-v0.1 ([run](https://github.com/abbotkinney/lweb/actions/runs/48471900233))
- **high** `lweb` ci-red: Independent review gate failing on foundation/three-agent-governance-v0.1 ([run](https://github.com/abbotkinney/lweb/actions/runs/48395561256))
- **high** `venice-oracle` infra-blocked: jobs never start: Actions billing/spending limit (17 runs). No code change can fix this. ([run](https://github.com/abbotkinney/venice-oracle/actions/runs/48492164284))
- **high** `Phonecian-bridge` infra-blocked: jobs never start: Actions billing/spending limit (20 runs). No code change can fix this. ([run](https://github.com/abbotkinney/Phonecian-bridge/actions/runs/48473454834))
- **high** `Phonecian-mirror-lab` ci-red: Rust CI failing on feat/oscar-resource-supervisor ([run](https://github.com/abbotkinney/Phonecian-mirror-lab/actions/runs/48113684969))
- **high** `Phonecian-mirror-lab` pr-backlog: 7 open PRs (limit 3)
- **high** `chirp-bridge` ci-red: Genesis Android failing on feat/phonecian-oscar-genesis-recovery-v01 ([run](https://github.com/abbotkinney/chirp-bridge/actions/runs/48081791850))
- **high** `Ftw` infra-blocked: jobs never start: Actions billing/spending limit (3 runs). No code change can fix this. ([run](https://github.com/abbotkinney/Ftw/actions/runs/48486713200))
- **high** `venice-bridge` pr-backlog: 15 open PRs (limit 3)
- **high** `kernal` infra-blocked: jobs never start: Actions billing/spending limit (20 runs). No code change can fix this. ([run](https://github.com/abbotkinney/kernal/actions/runs/48473679674))
- **medium** `rp13e` pr-conflict: #3
- **medium** `RP13` pr-backlog: 4 open PRs (limit 3)
- **medium** `RP13` pr-conflict: #2, #1
- **medium** `venice-oracle` pr-backlog: 6 open PRs (limit 3)
- **medium** `venice-oracle` pr-conflict: #2
- **medium** `Phonecian-bridge` pr-backlog: 4 open PRs (limit 3)
- **medium** `Phonecian-mirror-lab` pr-conflict: #1
- **medium** `chirp-bridge` pr-backlog: 5 open PRs (limit 3)
- **medium** `venice-bridge` duplicate-pr: 2x 'additive adapter contract v1 and conformance tes'
- **medium** `venice-bridge` pr-conflict: #3, #2, #1

## Totals

- 13 repos, 11 red, 61 open PRs, 118 failed runs in 48h.
- 5 repos blocked by Actions billing (61 runs that never executed); 57 runs failed on code.
