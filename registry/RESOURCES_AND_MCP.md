# Resource and MCP Registry

**Version:** 0.1  
**Status:** PROPOSED — NOT RATIFIED  
**Updated:** 2026-12-09

## Purpose
Index candidate MCP servers, APIs, tools, and machine resources that may be useful to the Venice ecosystem. This inventory is not an authorization list.

## Entry fields
- Stable resource ID and name/provider
- Type: MCP, API, agent, executable, service, hardware
- Official documentation URL and approved non-secret endpoint reference
- Observed version and timestamp
- Declared versus demonstrated capabilities
- Requested and separately approved permission scopes
- Data handling, retention, and privacy notes
- Availability/health evidence
- Capability assessment link
- Responsible owner and lifecycle status

## Initial state
No external MCP endpoint or third-party resource is approved by this initial registry. Add candidates only after discovery and assessment. Never store API keys, bearer tokens, passwords, private keys, or other secrets here.

## Rules
A discoverable URL is not automatically trustworthy or authorized. Prefer official documentation and provider-controlled endpoints. Record versions and test dates; re-test after material changes. Use least-privilege scopes and revocation paths. Do not actively test third-party systems without authorization.
