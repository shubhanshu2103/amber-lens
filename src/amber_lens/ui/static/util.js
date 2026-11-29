// Read text is data: every value from a record or a photo is escaped before it reaches the page.
export const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
export const words = (s) => esc(String(s ?? "").replaceAll("_", " "));
export const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
export const actor = (a) => words(a === "sitepr" ? "system" : a);  // the Site PR service's own steps
export const chip = (code) => `<span class="chip v-${esc(code)}">${words(code)}</span>`;
export const statusChip = (status) => `<span class="chip s-${esc(status)}">${words(status)}</span>`;

export function table(headers, rows, emptyText) {
  if (!rows.length) return `<p class="empty">${esc(emptyText)}</p>`;
  return `<table><thead><tr>${headers.map((h) => `<th scope="col">${h}</th>`).join("")}</tr></thead>
    <tbody>${rows.join("")}</tbody></table>`;
}
