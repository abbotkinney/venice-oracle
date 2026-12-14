# Regional Node Capacity, Role Demand, and Response Economics

**Version:** 0.1  
**Status:** PROPOSED — planning model, not a deployment authorization  
**Scope:** A dense 30–40-block local core inside an initial 30 × 30 mile regional mesh; scalable to larger regions  
**Compatibility:** No RP13 13-byte frame changes. No LWeb wire contract is frozen here.

## 1. Design objective

Turn a geographic service objective into measurable node demand, qualified-role targets, resource budgets, and a monthly growth plan.

The system must distinguish:
1. observed nodes;
2. active nodes;
3. two-way reachable nodes;
4. identity-verified/enrolled nodes;
5. capability-qualified nodes;
6. currently available capacity;
7. nodes with an explicitly authorized role/lease.

These are different populations. A radio heard once is not a worker, a relay, an enrolled peer, or a controlled device.

The initial 300–500 figure is a planning hypothesis for the desired population of participating nodes in the dense 30–40-block local core, not the entire 30 × 30 mile regional map. The core's actual area must be measured from its configured boundary; do not infer square miles from a block count. This is not a claim about currently present nodes or permission to control third-party equipment.

## 2. Responsibility boundaries

| Component | Responsibility | Must not do |
|---|---|---|
| RP13 | Frozen compact 13-byte legacy frame and its existing codec semantics | Grow its frame to carry a new universal header |
| RP13E / R-LINK | Versioned envelopes, adapters, authenticated peer/session semantics, routing and evidence transport | Treat an advertisement or node ID as identity/authority |
| LWeb | A protocol/API surface for richer web/control-plane exchanges | Be reduced to a dashboard or own the policy decision |
| LWeb operator client | Human-facing view, enrollment inbox, regional map, metrics, lead queue | Grant itself authority or turn a sighting into an approved worker |
| HR — Hardware & Resource Relations | Discover approved candidates, interview, test, score, recommend capability roles | Issue credentials or silently grant execution permission |
| Oscar resolver | Resolve bounded references; return OK / DEFER / REFUSE; model cannot APPROVE | Treat a budget as authority or execute arbitrary model output |
| Phonecian Supervisor | Canonical worker/resource registry, exact-scope grants, expiring leases, quotas and revocation | Become a second grant ledger or claim OS-level enforcement |
| Venice Oracle | Cross-project policy, evidence, decisions, audit and role definitions | Become a mandatory radio runtime dependency |

HR's qualification result is evidence. Oscar's RESOLVE result is a bounded reference decision. The Phonecian Supervisor is the canonical authority for worker leases and resource grants. A human/operator approval is still required where policy says so.

## 3. Geographic unit: R13 Tile (RTile)

Use a project-defined **R13 Tile** as the basic local geographic unit. This is not an existing LoRaWAN or LoRa standard.

Initial profile:
- Region: a configured 30 × 30 mile square.
- Cell: 1 km × 1 km.
- Local projected origin and projection are configured per region; exact GPS coordinates are not broadcast.
- Tile coordinates: x = 0..48 and y = 0..48 for a 48.28 km side.
- Encoding: 6 bits x + 6 bits y = 12 bits (1.5 bytes); reserve 2 bytes in metadata for simple alignment.
- Region identifier and grid-profile version are provisioned outside the 12-bit tile index. For dense local-core analysis, an optional 100 m child grid can subdivide a 1 km parent into 10 × 10 child cells (7-bit child index); keep this finer location internal/opt-in and do not publish it by default.
- Unknown region/profile means the tile cannot be interpreted; never guess.

A 30-mile side is approximately 48.28 km. It therefore spans 49 cells per axis, or 2,401 tile positions. A 12-bit local index can represent up to 4,096 positions.

Why this unit:
- simple x/y arithmetic;
- useful for geocaching-style regional discovery and coverage statistics;
- compact enough for an optional metadata extension;
- avoids transmitting precise coordinates;
- can be aggregated to 5 km or 10 km cells for public maps.

For amateur-radio interoperability, export a Maidenhead/QTH locator as a separate derived field where appropriate. Do not overload the compact RTile identifier with the full Maidenhead string.

**Wire rule:** RTile is an optional discovery/control metadata field in a versioned R-LINK/LWeb record. It is not inserted into or taken from RP13's fixed 13-byte frame. A node that does not understand RTile ignores the optional extension and continues existing RP13 behavior.

## 4. Node classes and evidence states

A node may have more than one capability class. Keep physical identity separate from roles.

Suggested classes:
- endpoint / user device;
- fixed sensor or status beacon;
- mobile/vehicle beacon (owner opt-in, read-only);
- relay / store-and-forward;
- gateway / backhaul;
- compute or storage worker;
- emergency / public-service endpoint, only when operated by an authorized organization.

Capability evidence labels:
- declared: advertisement or documentation only;
- observed: valid packet heard;
- reachable: authenticated, permitted two-way exchange succeeded;
- identified: cryptographic identity proof completed;
- demonstrated: bounded test passed;
- verified: independent repeat or specified conformance test passed;
- qualified: HR role threshold and hard gates passed;
- authorized: an operator/policy issued a scoped grant;
- available: capacity is currently free and leaseable;
- suspended / revoked / expired: no new work may be assigned.

A vehicle beacon is counted only when owner-installed or owner-authorized. Public discovery is passive and protocol-compliant. No scanning private vehicle networks, bypassing access controls, exploiting firmware, or issuing commands to third-party vehicles. Firmware-derived support information is usable only where the device owner and applicable license/authorization permit it.

## 5. Regional baseline metrics

For region R and time window W:

- A_R = mapped region area in km².
- N_obs = distinct valid node identities observed in W.
- N_active = distinct nodes with at least one valid, non-duplicate beacon in W.
- N_reachable = nodes with a permitted authenticated two-way response in W.
- N_enrolled = nodes with verified identity and an approved enrollment record.
- N_qualified,c = enrolled nodes passing HR hard gates for class/role c.
- N_authorized,c = qualified nodes with an active scoped grant for c.
- N_available,c = authorized nodes with unexpired capacity not currently reserved.

Basic densities:
- observed density = N_obs / A_R;
- active density = N_active / A_R;
- qualified density(c) = N_qualified,c / A_R.

Conversion ratios:
- activity = N_active / max(1, N_obs);
- reachability = N_reachable / max(1, N_active);
- enrollment = N_enrolled / max(1, N_reachable);
- qualification(c) = N_qualified,c / max(1, N_enrolled);
- availability(c) = N_available,c / max(1, N_authorized,c).

Publish counts with the time window, source, deduplication method, and confidence. Do not infer the whole Southern California market from one 30-mile region or from a biased receiver sample.

Suggested windows:
- 24 hours for operational heartbeat;
- 7 days for activity;
- 30 days for regional baseline and growth;
- 90 days for seasonal/retention trend.

A node is not considered inactive merely because it is silent outside its declared beacon schedule. Use class-specific expected check-in intervals and a grace multiplier.

## 6. Demand and capacity equations

Use two independent constraints: coverage and workload. The required node count is the larger of the two.

### 6.1 Coverage requirement

For each tile t and role c, measure actual link success from authorized, known test peers. Let:
- L(t,c) = observed number of independently operated qualified nodes of class c that meet the target link threshold for tile t;
- k_c = desired independent redundancy for that role (normally 1 for basic service; 2 for a critical relay path only after evidence supports it).

Then:
- coverage gap(t,c) = max(0, k_c - L(t,c));
- N_cover,c = sum over tiles of coverage_gap(t,c), after deduplicating nodes that cover multiple tiles.

Do not calculate coverage from a marketing range or theoretical circle alone. Use measured link budget, terrain, antenna height, duty cycle, congestion and observed packet delivery. A relay counts toward two tiles only if measured link evidence supports both.

### 6.2 Workload requirement

For role c:
- lambda_peak,c = measured peak offered work per hour (messages, requests or tasks);
- mu_safe,c = sustainable per-node service rate measured under the same payload and RF profile;
- u_target,c = target utilization ceiling, initially 0.5 as a conservative planning assumption;
- a_c = observed availability fraction of qualified nodes.

Then:
- N_load,c = ceil(lambda_peak,c / (mu_safe,c × u_target,c × max(a_c, epsilon))).

Use measured p95 service rate and p95 load, not a single best-case throughput test. If no reliable measurement exists, label N_load as unknown and do not fabricate a number.

### 6.3 Role target

N_target,c = max(N_cover,c, N_load,c) + N_reserve,c.

N_reserve,c is the explicit failover allowance for the role, based on observed failure/maintenance rates. Do not add arbitrary global multipliers.

For a role that can be shared by the same physical node, record role slots separately from unique device count. A gateway that is also a relay is one physical node and two qualified roles, not two discovered devices.

### 6.4 Regional population envelope

The 300–500 node idea applies to the dense 30–40-block local core:
- 300 = initial local-core participation milestone;
- 500 = local-core planning ceiling for the first capacity model;
- local-core density = unique participating nodes / measured local-core area in km²;
- the 30 × 30 mile regional map is a larger discovery and growth envelope, with its own observed population and role deficits;
- the actual need is determined by measured coverage and workload, not by forcing every role to a fixed percentage.

Do not compare the 300–500 local-core target directly with the whole regional population. Report core and regional counts separately.

Track separately:
- observed ecosystem population;
- opt-in participating population;
- qualified/authorized network workforce.

Never count an unaffiliated observed node toward the 300–500 managed-participant objective.

## 7. Role mix and workforce planning

Do not hard-code arbitrary percentages such as 20% relays or 10% gateways before measuring the region.

For each class c, calculate:
- deficit_c = max(0, N_target,c - N_available,c);
- hire_priority_c = deficit_c × criticality_c × confidence_c.

criticality and confidence are policy parameters with documented ranges. A role's score cannot bypass HR's identity, security, safety or permission hard gates.

HR produces a qualification report with:
- candidate and public-key fingerprint;
- observed region/tile at a privacy-approved precision;
- declared, demonstrated and independently verified capabilities;
- test cases, evidence digests, limitations and expiry;
- recommended roles and disallowed roles;
- resource estimates and confidence.

Oscar/Phonecian Supervisor then evaluates task budgets, existing leases and exact scopes. HR qualification does not itself issue a grant.

## 8. Monthly growth and market comparison

Use comparable, dated, independently sourced market measurements. Do not compare local observed radio identities to a vendor revenue forecast or an unrelated worldwide device shipment number.

Let:
- Q_t = active qualified participating nodes at month end;
- r_t = observed monthly attrition fraction;
- g_m = measured growth rate of the comparable market cohort;
- delta = owner-selected growth advantage over that cohort.

Then:
- retained_t = floor(Q_t × (1 - r_t));
- target_t+1 = ceil(Q_t × (1 + g_m + delta));
- gross additions needed = max(0, target_t+1 - retained_t).

If g_m is unavailable or not comparable, report it as unknown and use an absolute owner-approved growth target. Do not invent a market rate.

Monthly report:
- net new enrolled nodes;
- net new HR-qualified nodes by role;
- new authorized/available role slots;
- active and reachable retention;
- tile coverage gap change;
- packet delivery and response rates;
- capacity utilization and lease denials;
- cost/energy credits per useful delivered task;
- comparison cohort, source, date and confidence.

Growth is not successful if raw node count rises while reachable, qualified, authorized or available capacity falls.

## 9. Beacon-to-response-to-opportunity funnel

A beacon is a discovery/advertisement event, not a sale and not proof of identity.

Track this funnel with unique campaign and response IDs:
1. campaign_created — owner-approved message, scope, region, channel, expiry and rate limit;
2. beacon_sent — actual transmission receipt, if the transport provides one;
3. response_heard — valid response frame observed;
4. response_authenticated — responder proves an authorized identity;
5. contact_opted_in — responder explicitly requests follow-up;
6. opportunity_qualified — a human or approved workflow establishes a real need;
7. offer_sent — proposal delivered through an appropriate channel;
8. converted / declined / expired — outcome recorded.

Key metrics:
- response rate = unique valid responses / actual beacon transmissions;
- authenticated response rate = authenticated responses / valid responses;
- opt-in rate = opt-ins / authenticated responses;
- qualification rate = qualified opportunities / opt-ins;
- conversion rate = accepted offers / qualified opportunities;
- missed-response rate = responses not acknowledged within the published service window / valid responses.

A response must create a durable inbox event. LWeb clients should show owner, campaign, received time, expiry, status and next action. Oscar may prioritize and route the event under a bounded policy, but cannot impersonate the operator or promise an offer. Missed responses escalate to another authorized handler and remain auditable.

Use short non-sensitive advertisements with a reply reference or callback path. Do not put personal information, credentials, vehicle identifiers or customer records in open LoRa broadcasts. Enforce per-region/channel rate limits, deduplication, expiry and opt-out.

**Radio service separation is mandatory.** Amateur-radio Part 97 channels must not be used as a commercial advertising or sales lead channel; 47 CFR 97.113 restricts pecuniary-interest communications and broadcasting. Commercial lead campaigns must use a separately authorized commercial/unlicensed or licensed service, with its own device, band, power, airtime, identification and interference rules. The applicable FCC rules depend on the band and equipment; this document does not authorize a transmission.

## 10. LWeb: protocol versus operator experience

LWeb is treated as its own protocol/API surface, not synonymous with a dashboard. A dashboard is one LWeb client.

LWeb should carry richer, authenticated control-plane records over an appropriate IP transport:
- region and tile summaries;
- node discovery and identity status;
- HR interview jobs and evidence references;
- qualification and role recommendations;
- enrollment inbox and operator decisions;
- Oscar decisions and Supervisor lease state;
- campaign/response events and acknowledgement status;
- revocation, expiry and audit references.

RP13 remains the compact radio-side frame. R-LINK adapters translate between radio-compatible messages and richer LWeb records. The LWeb repository currently has only a minimal README on main, so its protocol/API contract and implementation remain to be specified; do not claim a dashboard or service already exists.

## 11. Implementation sequence

1. Ratify the RTile profile and geographic privacy precision.
2. Add optional RTile to versioned discovery metadata, not RP13 v1 bytes.
3. Build a passive/authorized regional observation ledger with time-window deduplication.
4. Add role-class counts, tile coverage and confidence reporting.
5. Port the existing MCP Machine Capability Interview from rp13e's experiment/machine-semantic-registry-v0.1 branch into HR as an evidence-producing job.
6. Connect HR qualification reports to the canonical Phonecian Supervisor without a second grant ledger.
7. Add LWeb protocol records and an operator inbox as a client of those records.
8. Add campaign response acknowledgements and escalation.
9. Calibrate coverage, throughput, availability and market cohort from measured data before setting permanent monthly targets.

## 12. Explicit non-goals and safety boundaries

- No RP13 v1 frame changes.
- No automatic enrollment from advertisements.
- No automatic role grant from a score alone.
- No arbitrary RF scanning, network probing or firmware exploitation.
- No remote commands to third-party vehicles or devices.
- No commercial advertising over amateur-radio Part 97 channels.
- No assumption that a heard node consents to contact, tracking or coordination.
- No paid deployment, live enrollment or production policy activation implied by this proposal.
