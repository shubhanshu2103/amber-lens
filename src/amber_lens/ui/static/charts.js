// Inline SVG charts and the lifecycle timeline. Every label is written out next to its colour.
import { esc, words, when } from "./util.js";

export const VERDICT_COLOURS = {
  GO: "#0E7A4F", HOLD: "#B93C0B", DEVIATES: "#6D28D9", SHORT: "#9A5B00", OVER: "#9A5B00", CANT_MATCH: "#4B5563",
};
export const TRUST_COLOURS = { read: "#0E7A4F", disputed: "#9A5B00", unreadable: "#4B5563" };

export function donut(segments, emptyText) {
  const total = segments.reduce((n, s) => n + s.value, 0);
  if (!total) return `<p class="empty">${esc(emptyText)}</p>`;
  const r = 52, c = 2 * Math.PI * r;
  let offset = 0;
  const arcs = segments.filter((s) => s.value).map((s) => {
    const len = (s.value / total) * c;
    const arc = `<circle r="${r}" cx="70" cy="70" fill="none" stroke="${s.colour}" stroke-width="22"
      stroke-dasharray="${len} ${c - len}" stroke-dashoffset="${-offset}" transform="rotate(-90 70 70)"></circle>`;
    offset += len;
    return arc;
  }).join("");
  const legend = segments.map((s) => `<li><span class="swatch" style="background:${s.colour}"></span>
    <span>${words(s.label)}</span><span class="mono">${s.value} · ${Math.round((100 * s.value) / total)}%</span></li>`).join("");
  return `<div class="donut"><svg viewBox="0 0 140 140" role="img" aria-label="${total} in total">${arcs}
    <text x="70" y="68" text-anchor="middle" class="d-total">${total}</text>
    <text x="70" y="88" text-anchor="middle" class="d-label">total</text></svg><ul class="legend">${legend}</ul></div>`;
}

const STEPS = [
  ["drafted", "Drafted"], ["self_checked", "Self-check"], ["approved", "Review"],
  ["written", "Written once"], ["verified", "Verified by read-back"],
];

export function timeline(pr, events) {
  if (!pr) return `<p class="empty">No Site PRs yet.</p>`;
  const seen = new Map(events.map((e) => [e.type, e]));
  const stopped = seen.get("withdrawn") || seen.get("rejected");
  const current = stopped ? -1 : STEPS.findIndex(([type]) => !seen.has(type));
  const steps = STEPS.map(([type, label], i) => {
    const ev = seen.get(type) || (type === "approved" && seen.get("rejected"));
    const cls = ev ? "done" : i === current ? "current" : "todo";
    return `<li class="step ${cls}"><span class="ring" aria-hidden="true"></span><span class="s-label">${label}</span>
      <span class="s-when">${ev ? esc(when(ev.at)) : i === current ? "Now" : ""}</span></li>`;
  }).join("");
  const note = seen.get("withdrawn") ? `Withdrawn at the self-check: ${esc(seen.get("withdrawn").payload.reason || "")}`
    : seen.get("rejected") ? "Rejected at review." : "";
  const reopened = pr.recurrence_count ? ` · Reopened ${pr.recurrence_count} time(s) after recurrence` : "";
  return `<ol class="timeline" aria-label="Lifecycle of ${esc(pr.site_pr_id)}">${steps}</ol>
    ${note || reopened ? `<p class="status">${note}${reopened}</p>` : ""}`;
}
