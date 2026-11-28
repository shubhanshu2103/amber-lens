import { URLS, getJSON, postJSON } from "./api.js";

const REVIEWER = "project manager";
const state = { prs: [], bundles: new Map(), events: new Map(), open: null };

// Read text is data: every value from a record or a photo is escaped before it reaches the page.
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const chip = (code) => `<span class="chip v-${esc(code)}">${esc(code.replace("_", " "))}</span>`;
const words = (s) => esc(String(s).replaceAll("_", " "));
const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });

function drafted(pr) {
  const first = (state.events.get(pr.site_pr_id) || [])[0];
  return first ? new Date(first.at) : null;
}

function inRange(pr) {
  const days = document.getElementById("range").value;
  if (days === "all") return true;
  const at = drafted(pr);
  return at !== null && Date.now() - at.getTime() <= Number(days) * 86400000;
}

function describe(pr) {
  const bundle = state.bundles.get(pr.verdict_id);
  const checks = bundle ? bundle.verdict.checks : [];
  const model = checks.find((c) => c.name.startsWith("model"));
  const ticket = bundle && bundle.perception.fields.find((f) => f.name === "delivery_ticket_id" && f.value);
  return {
    bundle,
    item: model ? model.found || model.expected : "",
    where: bundle && bundle.observation.room_tag ? `Room ${bundle.observation.room_tag}`
      : ticket ? `Ticket ${ticket.value}` : "",
    role: bundle ? bundle.observation.role : "",
  };
}

function changeText(pr) {
  return pr.changes.map((c) =>
    `${words(c.field)} on <span class="mono">${esc(c.record_id)}</span>: ${esc(c.old_value ?? "none")} to <strong>${esc(c.new_value)}</strong>`,
  ).join("<br>");
}

function row(pr, muted) {
  const d = describe(pr);
  const code = d.bundle ? d.bundle.verdict.verdict : "";
  return `<tr class="${muted ? "muted" : ""}">
    <td>${code ? chip(code) : ""}</td>
    <td class="mono nowrap">${esc(d.item)}</td>
    <td class="nowrap">${esc(d.where)}</td>
    <td>${changeText(pr)}${muted ? `<br><span class="note">Withdrawn by the self-check</span>` : ""}</td>
    <td>${words(d.role)}</td>
    <td><button type="button" class="btn" data-review="${esc(pr.site_pr_id)}">Review</button></td>
  </tr>`;
}

function renderTable() {
  const prs = state.prs.filter(inRange);
  const waiting = prs.filter((p) => p.status === "pending_review");
  const withdrawn = prs.filter((p) => p.status === "withdrawn");
  document.getElementById("kpi-waiting").textContent = waiting.length;
  const el = document.getElementById("table");
  if (!waiting.length && !withdrawn.length) {
    el.innerHTML = `<p class="empty">Nothing is waiting for you. New Site PRs appear here after their self-check.</p>`;
    return;
  }
  el.innerHTML = `<table><thead><tr><th scope="col">Verdict</th><th scope="col">Item</th><th scope="col">Where</th>
    <th scope="col">Proposed change</th><th scope="col">Raised by</th><th scope="col"><span class="sr">Action</span></th></tr></thead>
    <tbody>${waiting.map((p) => row(p, false)).join("")}${withdrawn.map((p) => row(p, true)).join("")}</tbody></table>
    ${waiting.length ? "" : `<p class="empty">Nothing is waiting for you.</p>`}`;
}

function cropCanvas(source, observationId) {
  const b = source.bbox;
  const canvas = document.createElement("canvas");
  const pad = Math.max(8, Math.round(b.h / 2));
  const img = new Image();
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

function history(events) {
  return `<ol class="history">${events.map((e) => {
    const note = e.payload.note || e.payload.reason || "";
    return `<li><span class="mono">${esc(when(e.at))}</span> <strong>${words(e.type)}</strong> by ${words(e.actor)}${note ? ` · ${esc(note)}` : ""}</li>`;
  }).join("")}</ol>`;
}

function decision(pr) {
  if (pr.status === "approved") return `<p class="status">Approved, waiting to be written.</p>`;
  if (pr.status !== "pending_review") return `<p class="status">Status: ${words(pr.status)}. No decision needed.</p>`;
  return `<label for="note">Note for the record</label>
    <textarea id="note" rows="3"></textarea>
    <div class="actions">
      <button type="button" class="btn primary" id="approve">Approve and write</button>
      <button type="button" class="btn" id="reject">Reject</button>
    </div>
    <p class="status" id="decision-status" role="status"></p>`;
}

function renderPanel() {
  const pr = state.prs.find((p) => p.site_pr_id === state.open);
  if (!pr) return;
  const { bundle } = describe(pr);
  const body = document.getElementById("panel-body");
  body.innerHTML = `
    <p>${bundle ? chip(bundle.verdict.verdict) : ""} <span class="mono">${esc(pr.site_pr_id)}</span></p>
    <h2 id="panel-title">${esc(pr.finding)}</h2>
    ${bundle && bundle.planted ? `<p class="planted">${esc(bundle.planted)}</p>` : ""}
    <h3>Evidence</h3><div class="evidence">${evidence(pr, bundle)}</div>
    <h3>What will change</h3>
    <table><thead><tr><th scope="col">Record</th><th scope="col">Field</th><th scope="col">Before</th><th scope="col">After</th></tr></thead>
      <tbody>${pr.changes.map((c) => `<tr><td class="mono">${esc(c.record_kind)} ${esc(c.record_id)}</td><td>${words(c.field)}</td>
        <td>${esc(c.old_value ?? "none")}</td><td><strong>${esc(c.new_value)}</strong></td></tr>`).join("")}</tbody></table>
    <h3>Checked before it reached you</h3><p>${esc(pr.self_check_note || "No self-check recorded.")}</p>
    <h3>Your decision</h3><div class="decision">${decision(pr)}</div>
    <h3>History from the ledger</h3>${history(state.events.get(pr.site_pr_id) || [])}`;
  body.querySelectorAll("[data-crop]").forEach((el) => {
    const source = pr.evidence[Number(el.dataset.crop)];
    el.append(cropCanvas(source, bundle ? bundle.observation.observation_id : source.ref_id));
  });
  const approve = document.getElementById("approve");
  if (approve) {
    approve.onclick = () => decide(pr, "approve");
    document.getElementById("reject").onclick = () => decide(pr, "reject");
  }
}

async function decide(pr, action) {
  const status = document.getElementById("decision-status");
  const note = document.getElementById("note").value;
  try {
    await postJSON(URLS[action](pr.site_pr_id), { reviewer_role: REVIEWER, note });
    if (action === "approve" && URLS.write) await postJSON(URLS.write(pr.site_pr_id), {});
    await load();
  } catch (err) {
    status.textContent = err.message;
  }
}

function openPanel(id) {
  state.open = id;
  document.getElementById("panel").hidden = false;
  document.getElementById("backdrop").hidden = false;
  renderPanel();
  document.getElementById("close").focus();
}

function closePanel() {
  const id = state.open;
  state.open = null;
  document.getElementById("panel").hidden = true;
  document.getElementById("backdrop").hidden = true;
  const back = document.querySelector(`[data-review="${CSS.escape(id || "")}"]`);
  if (back) back.focus();
}

async function load() {
  const [prs, bundles] = await Promise.all([getJSON(URLS.sitePrs()), getJSON(URLS.verdicts())]);
  state.prs = prs;
  state.bundles = new Map(bundles.map((b) => [b.verdict.verdict_id, b]));
  const events = await Promise.all(prs.map((p) => getJSON(URLS.events(p.site_pr_id))));
  state.events = new Map(prs.map((p, i) => [p.site_pr_id, events[i]]));
  renderTable();
  renderPanel();
}

document.getElementById("table").addEventListener("click", (e) => {
  const id = e.target.closest("[data-review]")?.dataset.review;
  if (id) openPanel(id);
});
document.getElementById("range").addEventListener("change", renderTable);
document.getElementById("close").addEventListener("click", closePanel);
document.getElementById("backdrop").addEventListener("click", closePanel);
document.addEventListener("keydown", (e) => { if (e.key === "Escape" && state.open) closePanel(); });
load().then(() => {
  const linked = decodeURIComponent(location.hash.slice(1));  // /ui#sitepr-0001 opens that Site PR
  if (state.prs.some((p) => p.site_pr_id === linked)) openPanel(linked);
}).catch((err) => {
  document.getElementById("table").innerHTML = `<p class="empty">Could not load Site PRs: ${esc(err.message)}</p>`;
});
