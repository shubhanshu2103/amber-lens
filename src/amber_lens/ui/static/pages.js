// The Site PRs, Checks, Deliveries, Rooms and Ledger pages. Every number is counted from the loaded data.
import { actor, chip, esc, statusChip, table, when, words } from "./util.js";

export function itemOf(bundle) {
  if (!bundle) return "";
  const check = bundle.verdict.checks.find((c) => c.name.startsWith("model"));
  const field = bundle.perception.fields.find((f) => f.name === "model_number" && f.value);
  return (check && (check.found || check.expected)) || (field && field.value) || "";
}

export function whereOf(bundle) {
  if (!bundle) return "";
  const ticket = bundle.perception.fields.find((f) => f.name === "delivery_ticket_id" && f.value);
  return bundle.observation.room_tag ? `Room ${bundle.observation.room_tag}` : ticket ? `Ticket ${ticket.value}` : "";
}

const planted = (b) => (b && b.planted ? `<br><span class="planted">${esc(b.planted)}</span>` : "");
const reviewButton = (id) => `<button type="button" class="btn" data-review="${esc(id)}">Review</button>`;

export function sitePrsPage(s) {
  const rows = s.prs.map((p) => `<tr><td>${statusChip(p.status)}</td><td class="mono nowrap">${esc(p.site_pr_id)}</td>
    <td>${esc(p.finding)}</td><td class="mono nowrap">${esc(itemOf(s.bundles.get(p.verdict_id)))}</td>
    <td>${reviewButton(p.site_pr_id)}</td></tr>`);
  return table(["Status", "Site PR", "Finding", "Item", '<span class="sr">Action</span>'], rows, "No Site PRs yet.");
}

export function checksPage(s) {
  const rows = s.checks.map((b) => {
    const v = b.verdict;
    return `<tr><td>${chip(v.verdict)}</td><td>${words(v.check_type)}</td><td class="mono nowrap">${esc(itemOf(b))}</td>
      <td class="nowrap">${esc(whereOf(b))}</td><td class="mono">${Math.round(v.confidence * 100)}%</td>
      <td>${v.needs_human ? "Yes" : "No"}</td><td>${esc(v.explanation)}${planted(b)}</td></tr>`;
  });
  return table(["Verdict", "Check", "Item", "Where", "Confidence", "To a person", "Why"], rows, "No checks in this range.");
}

export function deliveriesPage(s) {
  const po = new Map(s.records.po_lines.map((l) => [`${l.po_number}:${l.line}`, l]));
  const rows = s.records.deliveries.map((d) => {
    const line = po.get(`${d.po_number}:${d.line}`) || {};
    return `<tr><td class="mono nowrap">${esc(d.delivery_id)}</td><td class="mono nowrap">${esc(d.po_number)}:${esc(d.line)}</td>
      <td class="mono nowrap">${esc(line.model_number)}</td><td class="mono">${esc(line.qty)}</td>
      <td class="mono">${esc(d.qty_received || "none yet")}</td><td>${words(d.status)}</td></tr>`;
  });
  const gate = s.checks.filter((b) => b.verdict.check_type === "gate").map((b) => `<tr><td>${chip(b.verdict.verdict)}</td>
    <td class="nowrap">${esc(whereOf(b))}</td><td>${esc(b.verdict.explanation)}${planted(b)}</td></tr>`);
  return `<h3>Delivery records</h3>${table(["Delivery", "PO line", "Model", "Ordered", "Received", "Status"], rows, "No deliveries recorded.")}
    <h3>Gate checks on delivery tickets</h3>${table(["Verdict", "Ticket", "Result"], gate, "No delivery tickets checked in this range.")}`;
}

export function roomsPage(s) {
  const rows = s.records.rooms.map((r) => {
    const scheduled = s.records.schedule.filter((x) => x.room_tag === r.room_tag).length;
    const here = s.checks.filter((b) => b.observation.room_tag === r.room_tag);
    const tally = [...new Set(here.map((b) => b.verdict.verdict))]
      .map((v) => `${chip(v)} <span class="mono">${here.filter((b) => b.verdict.verdict === v).length}</span>`).join(" ");
    return `<tr><td class="mono nowrap">${esc(r.room_tag)}</td><td>${esc(r.room_name)}</td><td>${esc(r.floor)}</td>
      <td>${esc(r.zone)}</td><td class="mono">${scheduled}</td><td class="mono">${here.length}</td>
      <td>${tally || "none"}</td></tr>`;
  });
  return table(["Room", "Name", "Floor", "Zone", "Equipment scheduled", "Checks here", "Verdicts here"], rows, "No rooms recorded.");
}

export function activityRows(events, limit) {
  const recent = [...events].sort((a, b) => b.at.localeCompare(a.at)).slice(0, limit);
  return recent.map((e) => {
    const note = e.payload.note || e.payload.reason || "";
    return `<tr><td class="mono nowrap">${esc(when(e.at))}</td><td>${actor(e.actor)}</td><td>${words(e.type)}</td>
      <td><span class="mono">${esc(e.site_pr_id)}</span>${note ? ` · ${esc(note)}` : ""}</td></tr>`;
  });
}

export function ledgerPage(s) {
  return table(["Time", "Role", "Action", "Details"], activityRows(s.events, s.events.length), "The ledger is empty.");
}
