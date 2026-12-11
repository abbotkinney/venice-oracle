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
function fillList(id, items) {
  const list=$(id); list.replaceChildren();
  (items||[]).forEach(item=>{const li=document.createElement("li");li.textContent=typeof item==="string"?item:item.name+": "+item.role;list.appendChild(li);});
}
function fillArchitecture(items) {
  const container=$("architecture");container.replaceChildren();
  (items||[]).forEach(item=>{
    const card=document.createElement("article");
    const title=document.createElement("strong");title.textContent=item.name;
    const role=document.createElement("p");role.textContent=item.role;
    card.append(title,role);container.appendChild(card);
  });
}
function fillLinks(items) {
  const container=$("workstream"); container.replaceChildren();
  (items||[]).forEach(item=>{
    const row=document.createElement("div");row.className="work-item";
    const link=document.createElement("a");link.href=item.url;link.textContent=item.name;link.target="_blank";link.rel="noopener noreferrer";
    const state=document.createElement("span");state.textContent=item.state;
    row.append(link,state);container.appendChild(row);
  });
}
function renderProject(project) {
  if(!project)return;
  $("project-status").textContent=project.status||"Status unavailable";
  $("project-updated").textContent="Updated "+(project.updated_at||"—");
  $("project-milestone").textContent=project.milestone||"—";
  $("project-summary-text").textContent=project.summary||"";
  if(project.primary_pr){$("project-pr").href=project.primary_pr.url;$("project-pr").textContent="PR #"+project.primary_pr.number+" · "+project.primary_pr.state;$("project-branch").textContent=project.primary_pr.branch;}
  fillList("implemented",project.implemented);
  fillList("gates",project.gates);
  fillArchitecture(project.architecture);
  fillLinks(project.workstream);
}
async function fetchProject() {
  try {
    const response=await fetch("./project-status.json",{cache:"no-store"});
    if(response.ok)return await response.json();
  } catch (_) {}
  return null;
}
async function fetchRuntime() {
  try {
    const response=await fetch("/v1/status",{cache:"no-store",headers:{"Accept":"application/json"}});
    if(response.ok)return await response.json();
  } catch (_) {}
  return null;
}
async function refresh() {
  $("connection").textContent="Refreshing…";
  try {
    const project=await fetchProject();
    renderProject(project);
    const runtime=await fetchRuntime();
    if(!runtime){
      $("connection").textContent="Static project index";
      $("runtime-data").hidden=true;
      return;
    }
    $("connection").textContent="Local · read-only";
    $("runtime-data").hidden=false;
    $("local-peer").textContent=runtime.local_identity?.peer_id||"Not initialized";
    $("local-key").textContent=runtime.local_identity?.key_id||"—";
    $("generated").textContent=runtime.generated_at||"—";
    const counts=$("counts");counts.replaceChildren();
    metrics.forEach(([key,label])=>{
      const card=document.createElement("article");card.className="metric";
      const number=document.createElement("strong");number.textContent=String(runtime.counts?.[key]??0);
      const caption=document.createElement("span");caption.textContent=label;
      card.append(number,caption);counts.appendChild(card);
    });
    fillTable("peers",runtime.peers,5,p=>[
      p.peer_id,p.key_id,p.revoked?"Revoked":"Pinned / trusted",
      (p.namespaces||[]).join(", "),(p.revoke_namespaces||[]).join(", ")||"None"
    ]);
    fillTable("agreements",runtime.agreements,5,a=>[
      a.federation_id,a.remote_peer_id,a.status,
      (runtime.memberships||[]).filter(m=>m.federation_id===a.federation_id).map(m=>m.peer_id+": "+m.status).join("; "),
      (a.namespaces||[]).join(", ")
    ]);
    fillTable("sync",runtime.sync_status,5,s=>[
      s.peer_id,s.last_success_at?new Date(s.last_success_at*1000).toISOString():"Never",
      s.age_seconds===null?"—":s.age_seconds+"s",
      !s.known?"Never synced":(s.fresh?"Fresh (<5m)":"Stale"),s.protocol_version||"—"
    ]);
    fillTable("grants",runtime.authority_grants,5,g=>[
      g.principal_id,g.action,g.resource_type+": "+g.resource_id,g.status,g.expires_at
    ]);
    fillTable("conflicts",runtime.conflicts,4,c=>[
      c.peer_id,c.assertion_id,c.local_digest,c.remote_digest
    ]);
    fillTable("events",runtime.recent_events,5,e=>[
      e.recorded_at,e.event_type,e.subject?.kind+": "+e.subject?.id,
      e.actor?.principal,e.authority?.basis+" · "+(e.authority?.grant_id||"no grant")
    ]);
    const notes=$("notes");notes.replaceChildren();
    (runtime.notes||[]).forEach(note=>{const p=document.createElement("p");p.textContent=note;notes.appendChild(p);});
  } catch (error) {
    $("connection").textContent="Index unavailable";
  }
}
$("refresh").addEventListener("click",refresh);
refresh();
setInterval(refresh,15000);
