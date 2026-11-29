import { URLS, getJSON, postJSON } from "./api.js";
import { TRUST_COLOURS, VERDICT_COLOURS, donut, timeline } from "./charts.js";
import {
  activityRows, checksPage, deliveriesPage, itemOf, ledgerPage, roomsPage, sitePrsPage, whereOf,
} from "./pages.js";
import { actor, chip, esc, table, when, words } from "./util.js";

const REVIEWER = "project manager";
const PAGES = ["overview", "site-prs", "checks", "deliveries", "rooms", "ledger"];
const TABLES = ["rooms", "schedule", "po_lines", "deliveries"];
const all = { prs: [], bundles: [], events: [], records: {} };
const state = { prs: [], bundles: new Map(), checks: [], events: [], byPr: new Map(), records: {}, open: null };

const $ = (id) => document.getElementById(id);

function inRange(iso) {
  const days = $("range").value;
  return days === "all" || (iso && Date.now() - new Date(iso).getTime() <= Number(days) * 86400000);
}

function applyRange() {
  const byPr = new Map();
  all.events.forEach((e) => byPr.set(e.site_pr_id, [...(byPr.get(e.site_pr_id) || []), e]));
  state.byPr = byPr;
  state.bundles = new Map(all.bundles.map((b) => [b.verdict.verdict_id, b]));
  state.prs = all.prs.filter((p) => inRange(((byPr.get(p.site_pr_id) || [])[0] || {}).at));
  state.checks = all.bundles.filter((b) => inRange(b.observation.captured_at));
  state.events = all.events.filter((e) => inRange(e.at));
  state.records = all.records;
}

function changeText(pr) {
  return pr.changes.map((c) => `${words(c.field)} on <span class="mono">${esc(c.record_id)}</span>: ${esc(c.old_value ?? "none")} to <strong>${esc(c.new_value)}</strong>`).join("<br>");
}

function waitingRow(pr, muted) {
  const b = state.bundles.get(pr.verdict_id);
  return `<tr class="${muted ? "muted" : ""}"><td>${b ? chip(b.verdict.verdict) : ""}</td>
    <td class="mono nowrap">${esc(itemOf(b))}</td><td class="nowrap">${esc(whereOf(b))}</td>
    <td>${changeText(pr)}${muted ? `<br><span class="note">Withdrawn by the self-check</span>` : ""}</td>
    <td>${words(b ? b.observation.role : "")}</td>
    <td><button type="button" class="btn" data-review="${esc(pr.site_pr_id)}">Review</button></td></tr>`;
}

function renderOverview() {
  const waiting = state.prs.filter((p) => p.status === "pending_review");
  const withdrawn = state.prs.filter((p) => p.status === "withdrawn");
  $("kpi-waiting").textContent = waiting.length;
  $("kpi-checks").textContent = state.checks.length;
  $("kpi-verified").textContent = state.prs.filter((p) => p.status === "verified").length;
  $("kpi-person").textContent = state.checks.filter((b) => b.verdict.verdict === "CANT_MATCH").length;

  $("table").innerHTML = table(["Verdict", "Item", "Where", "Proposed change", "Raised by", '<span class="sr">Action</span>'],
    [...waiting.map((p) => waitingRow(p, false)), ...withdrawn.map((p) => waitingRow(p, true))],
    "Nothing is waiting for you. New Site PRs appear here after their self-check.");
  if (!waiting.length && withdrawn.length) $("table").insertAdjacentHTML("beforeend", `<p class="empty">Nothing is waiting for you.</p>`);

  const pick = $("life-pick"), keep = pick.value;
  pick.innerHTML = state.prs.map((p) => `<option value="${esc(p.site_pr_id)}">${esc(p.site_pr_id)} · ${words(p.status)}</option>`).join("");
  if (state.prs.some((p) => p.site_pr_id === keep)) pick.value = keep;
  pick.parentElement.hidden = !state.prs.length;
  const picked = state.prs.find((p) => p.site_pr_id === pick.value);
  $("timeline").innerHTML = timeline(picked, picked ? state.byPr.get(picked.site_pr_id) || [] : []);

  const counts = (key, values) => values.map((v) => ({ label: v.toUpperCase(), value: key(v), colour: VERDICT_COLOURS[v] || TRUST_COLOURS[v] }));
  $("donut-verdicts").innerHTML = donut(counts((v) => state.checks.filter((b) => b.verdict.verdict === v).length,
    Object.keys(VERDICT_COLOURS)), "No checks in this range.");
  const fields = [...new Map(state.checks.map((b) => [b.observation.observation_id, b])).values()].flatMap((b) => b.perception.fields);
  $("donut-trust").innerHTML = donut(counts((v) => fields.filter((f) => f.status === v).length, Object.keys(TRUST_COLOURS)),
    "No fields read in this range.");
  $("activity").innerHTML = table(["Time", "Role", "Action", "Details"], activityRows(state.events, 8), "No activity in this range.");
}

function renderPages() {
  renderOverview();
  $("page-site-prs").innerHTML = sitePrsPage(state);
  $("page-checks").innerHTML = checksPage(state);
  $("page-deliveries").innerHTML = deliveriesPage(state);
  $("page-rooms").innerHTML = roomsPage(state);
  $("page-ledger").innerHTML = ledgerPage(state);
}

function cropCanvas(source, observationId) {
  const b = source.bbox, canvas = document.createElement("canvas"), pad = Math.max(8, Math.round(b.h / 2)), img = new Image();
  img.onload = () => {
    const x = Math.max(0, b.x - pad), y = Math.max(0, b.y - pad);
    const w = Math.min(img.width - x, b.w + 2 * pad), h = Math.min(img.height - y, b.h + 2 * pad);
    canvas.width = w; canvas.height = h;
    canvas.getContext("2d").drawImage(img, x, y, w, h, 0, 0, w, h);
  };
  img.src = URLS.photo(observationId);
  return canvas;
}

function evidence(pr, bundle) {
  const checks = bundle ? bundle.verdict.checks : [];
  return pr.evidence.map((s, i) => {
    if (s.kind === "photo_crop" && s.bbox) {
      const field = (/field=([^;]+)/.exec(s.detail || "") || [, s.ref_id])[1];
      return `<figure class="ev"><div class="crop" data-crop="${i}"></div><figcaption>Photo crop · ${words(field.replace(/[[\].]/g, " "))}</figcaption></figure>`;
    }
    const lines = checks.filter((c) => c.sources.some((x) => x.ref_id === s.ref_id && x.kind === s.kind))
      .map((c) => `<p>${words(c.name)}: expected ${esc(c.expected ?? "none")}, found ${esc(c.found ?? "none")}</p>`);
    return `<div class="ev"><p class="ev-kind">${words(s.kind)}</p><p class="mono">${esc(s.ref_id)}</p>${lines.join("")}</div>`;
  }).join("");
}

function decision(pr) {
  if (pr.status === "approved") return `<p class="status">Approved, waiting to be written.</p>`;
  if (pr.status !== "pending_review") return `<p class="status">Status: ${words(pr.status)}. No decision needed.</p>`;
  return `<label for="note">Note for the record</label><textarea id="note" rows="3"></textarea>
    <div class="actions"><button type="button" class="btn primary" id="approve">Approve and write</button>
    <button type="button" class="btn" id="reject">Reject</button></div><p class="status" id="decision-status" role="status"></p>`;
}

function renderPanel() {
  const pr = all.prs.find((p) => p.site_pr_id === state.open);
  if (!pr) return;
  const bundle = state.bundles.get(pr.verdict_id), events = state.byPr.get(pr.site_pr_id) || [];
  $("panel-body").innerHTML = `
    <p>${bundle ? chip(bundle.verdict.verdict) : ""} <span class="mono">${esc(pr.site_pr_id)}</span></p>
    <h2 id="panel-title">${esc(pr.finding)}</h2>
    ${bundle && bundle.planted ? `<p class="planted">${esc(bundle.planted)}</p>` : ""}
    ${pr.impact ? `<p class="impact"><strong>Schedule impact.</strong> ${esc(pr.impact)}</p>` : ""}
    ${timeline(pr, events)}
    <h3>Evidence</h3><div class="evidence">${evidence(pr, bundle)}</div>
    <h3>What will change</h3>
    ${table(["Record", "Field", "Before", "After"], pr.changes.map((c) => `<tr><td class="mono">${esc(c.record_kind)} ${esc(c.record_id)}</td>
      <td>${words(c.field)}</td><td>${esc(c.old_value ?? "none")}</td><td><strong>${esc(c.new_value)}</strong></td></tr>`), "No change proposed.")}
    <h3>Checked before it reached you</h3><p>${esc(pr.self_check_note || "No self-check recorded.")}</p>
    <h3>Your decision</h3><div class="decision">${decision(pr)}</div>
    <h3>History from the ledger</h3><ol class="history">${events.map((e) => `<li><span class="mono">${esc(when(e.at))}</span>
      <strong>${words(e.type)}</strong> by ${actor(e.actor)}${e.payload.note || e.payload.reason ? ` · ${esc(e.payload.note || e.payload.reason)}` : ""}</li>`).join("")}</ol>`;
  $("panel-body").querySelectorAll("[data-crop]").forEach((el) => {
    const source = pr.evidence[Number(el.dataset.crop)];
    el.append(cropCanvas(source, bundle ? bundle.observation.observation_id : source.ref_id));
  });
  if ($("approve")) {
    $("approve").onclick = () => decide(pr, "approve");
    $("reject").onclick = () => decide(pr, "reject");
  }
}

async function decide(pr, action) {
  try {
    await postJSON(URLS[action](pr.site_pr_id), { reviewer_role: REVIEWER, note: $("note").value });
    if (action === "approve" && URLS.write) await postJSON(URLS.write(pr.site_pr_id), {});
    await load();
  } catch (err) {
    $("decision-status").textContent = err.message;
  }
}

function openPanel(id) {
  state.open = id;
  $("panel").hidden = $("backdrop").hidden = false;
  renderPanel();
  $("close").focus();
}

function closePanel() {
  const back = document.querySelector(`[data-review="${CSS.escape(state.open || "")}"]`);
  state.open = null;
  $("panel").hidden = $("backdrop").hidden = true;
  if (back) back.focus();
}

function route() {
  const hash = decodeURIComponent(location.hash.slice(1)) || "overview";
  if (all.prs.some((p) => p.site_pr_id === hash)) return openPanel(hash);  // /ui#sitepr-0001 opens that Site PR
  const page = PAGES.includes(hash) ? hash : "overview";
  document.querySelectorAll(".page").forEach((el) => { el.hidden = el.dataset.page !== page; });
  document.querySelectorAll(".sidebar a").forEach((a) => (a.hash === `#${page}`
    ? a.setAttribute("aria-current", "page") : a.removeAttribute("aria-current")));
}

async function load() {
  const [prs, bundles, events, ...records] = await Promise.all([getJSON(URLS.sitePrs()), getJSON(URLS.verdicts()),
    getJSON(URLS.events()), ...TABLES.map((t) => getJSON(URLS.records(t)))]);
  Object.assign(all, { prs, bundles, events, records: Object.fromEntries(TABLES.map((t, i) => [t, records[i]])) });
  applyRange();
  renderPages();
  renderPanel();
}

document.querySelector("main").addEventListener("click", (e) => {
  const id = e.target.closest("[data-review]")?.dataset.review;
  if (id) openPanel(id);
});
$("range").addEventListener("change", () => { applyRange(); renderPages(); });
$("life-pick").addEventListener("change", renderOverview);
$("close").addEventListener("click", closePanel);
$("backdrop").addEventListener("click", closePanel);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && state.open) closePanel(); });
window.addEventListener("hashchange", route);
load().then(route).catch((err) => {
  $("table").innerHTML = `<p class="empty">Could not load Site PRs: ${esc(err.message)}</p>`;
});
