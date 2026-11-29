// Every URL the dashboard calls. Moving a read into the review API (#28) is a one-line change here.
export const URLS = {
  sitePrs: () => "/site-prs",
  approve: (id) => `/site-prs/${id}/approve`,
  reject: (id) => `/site-prs/${id}/reject`,
  write: null, // POST /site-prs/{id}/write is not in the API yet; an approval then waits to be written
  verdicts: () => "/ui/data/verdicts",
  events: () => "/ui/data/events",
  records: (table) => `/ui/data/records/${table}`,
  photo: (observationId) => `/ui/data/photos/${observationId}`,
};

async function call(url, body) {
  const init = body === undefined ? {} : {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  };
  const resp = await fetch(url, init);
  const data = await resp.json().catch(() => ({}));
  if (!resp.ok) throw new Error(data.detail || `request failed (${resp.status})`);
  return data;
}

export const getJSON = (url) => call(url);
export const postJSON = (url, body) => call(url, body);
