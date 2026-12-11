"use strict";
const $ = (id) => document.getElementById(id);
const metrics = [
  ["assertions","Assertions"],["lifecycle_events","Lifecycle events"],["peers","Pinned peers"],
  ["federations","Federations"],["agreements","Agreements"],["memberships","Memberships"],
  ["authority_grants","Authority grants"],["governance_events","Governance events"],
  ["sync_receipts","Accepted bundles"],["conflicts","Conflicts"]
];
function cell(row, value) {
  const td = document.createElement("td");
  td.textContent = value === null || value === undefined ? "—" : String(value);
  row.appendChild(td);
}
function rowFor(tbody, values) {
  const tr = document.createElement("tr");
  values.forEach((v) => cell(tr, v));
  tbody.appendChild(tr);
}
function empty(tbody, columns, message="No records yet") {
  const tr = document.createElement("tr");
  const td = document.createElement("td");
  td.colSpan = columns; td.className = "empty"; td.textContent = message;
  tr.appendChild(td); tbody.appendChild(tr);
}
function fillTable(id, items, columns, mapper) {
  const tbody = $(id); tbody.replaceChildren();
  if (!items || !items.length) return empty(tbody, columns);
  items.forEach((item) => rowFor(tbody, mapper(item)));
}
async function refresh() {
  $("connection").textContent = "Refreshing…";
  try {
    const response = await fetch("/v1/status", {cache:"no-store", headers:{"Accept":"application/json"}});
    if (!response.ok) throw new Error("Status HTTP " + response.status);
    const data = await response.json();
    $("connection").textContent = "Local · read-only";
    $("local-peer").textContent = data.local_identity?.peer_id || "Not initialized";
    $("local-key").textContent = data.local_identity?.key_id || "—";
    $("generated").textContent = data.generated_at || "—";
    const counts = $("counts"); counts.replaceChildren();
    metrics.forEach(([key,label]) => {
      const card = document.createElement("article"); card.className = "metric";
      const number = document.createElement("strong"); number.textContent = String(data.counts?.[key] ?? 0);
      const caption = document.createElement("span"); caption.textContent = label;
      card.append(number, caption); counts.appendChild(card);
    });
    fillTable("peers", data.peers, 5, p => [
      p.peer_id, p.key_id, p.revoked ? "Revoked" : "Pinned / trusted",
      (p.namespaces || []).join(", "), (p.revoke_namespaces || []).join(", ") || "None"
    ]);
    fillTable("agreements", data.agreements, 5, a => [
      a.federation_id, a.remote_peer_id, a.status,
      (data.memberships || []).filter(m => m.federation_id === a.federation_id).map(m => m.peer_id + ": " + m.status).join("; "),
      (a.namespaces || []).join(", ")
    ]);
    fillTable("sync", data.sync_status, 5, s => [
      s.peer_id, s.last_success_at ? new Date(s.last_success_at * 1000).toISOString() : "Never",
      s.age_seconds === null ? "—" : s.age_seconds + "s",
      !s.known ? "Never synced" : (s.fresh ? "Fresh (<5m)" : "Stale"), s.protocol_version || "—"
    ]);
    fillTable("grants", data.authority_grants, 5, g => [
      g.principal_id, g.action, g.resource_type + ": " + g.resource_id, g.status, g.expires_at
    ]);
    fillTable("conflicts", data.conflicts, 4, c => [
      c.peer_id, c.assertion_id, c.local_digest, c.remote_digest
    ]);
    fillTable("events", data.recent_events, 5, e => [
      e.recorded_at, e.event_type, e.subject?.kind + ": " + e.subject?.id,
      e.actor?.principal, e.authority?.basis + " · " + (e.authority?.grant_id || "no grant")
    ]);
    const notes = $("notes"); notes.replaceChildren();
    (data.notes || []).forEach(note => { const p=document.createElement("p"); p.textContent=note; notes.appendChild(p); });
  } catch (error) {
    $("connection").textContent = "Status unavailable";
    $("connection").classList.add("bad");
  }
}
$("refresh").addEventListener("click", refresh);
refresh();
setInterval(refresh, 15000);
