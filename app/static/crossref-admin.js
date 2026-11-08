const API = "/api/admin/crossref";
const KINDS = { ORIGINAL: "Original", NEWER: "Original, newer number", EQUIVALENT: "Equivalent" };
const SOURCES = { SELLER: "seller pair, confirmed", FILE: "uploaded list", MANUAL: "staff", SUPERSESSION: "supersession" };
const SIDES = { LEFT: "left", RIGHT: "right", FRONT: "front", REAR: "rear" };
const STATUSES = { ACTIVE: "Active", VERIFIED: "Checked", REJECTED: "Rejected" };

const $ = (selector) => document.querySelector(selector);
const node = (tag, props = {}, children = []) => {
  const element = Object.assign(document.createElement(tag), props);
  element.append(...[].concat(children).filter((child) => child != null));
  return element;
};
const cell = (content) => node("td", {}, typeof content === "object" && content ? content : String(content ?? "—"));
const row = (...cells) => node("tr", {}, cells.map(cell));
const empty = (columns, text) => node("tr", {}, node("td", { colSpan: columns, textContent: text }));
const button = (text, onclick, extra = "") => node("button", { type: "button", className: `fix-button ${extra}`.trim(), textContent: text, onclick });
const partName = (part) => (part ? [part.brand, part.name, [part.position, part.side].filter(Boolean).map((word) => SIDES[word] || word).join(" ")].filter(Boolean).join(" · ") : "—");
const partLink = (part) => (part ? node("a", { href: `/part/${encodeURIComponent(part.id)}`, target: "_blank", textContent: partName(part) }) : "—");

function showError(message) {
  const box = $("#xref-error");
  box.hidden = !message;
  box.textContent = message || "";
}

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, options);
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "The request failed. Try again.");
  return body;
}
const send = (path, method, payload) => api(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });

async function loadSummary() {
  const summary = await api("/summary");
  $("#metric-shared").textContent = summary.shared_numbers;
  const links = Object.values(summary.links).reduce((total, statuses) => total + (statuses.ACTIVE || 0) + (statuses.VERIFIED || 0), 0);
  $("#metric-links").textContent = links;
  const checked = summary.checks.ok + summary.checks.wrong;
  $("#metric-checks").textContent = `${checked} / ${summary.checks.goal}`;
  $("#check-count").textContent = `${summary.checks.ok} right · ${summary.checks.wrong} wrong`;
}

// How a part was reached: the same number, or each link followed and where it came from.
function howReached(match, onReject) {
  if (!match.links) return "The same number";
  const list = node("div", { className: "xref-steps" });
  match.steps.forEach((step, index) => {
    const from = match.path[index];
    const where = step.source === "SUPERSESSION" && step.via_part
      ? `${SOURCES.SUPERSESSION}: ${partName(step.via_part)}`
      : SOURCES[step.source] || step.source;
    const text = `${from} → ${step.number} (${step.kind === "NEWER" ? "newer number" : "same part"}, ${where})`;
    list.append(node("div", {}, [text, " ", button("Reject this link", () => onReject(step, from), "is-small")]));
  });
  return list;
}

async function rejectStep(step, from, after) {
  try {
    if (step.link_id) await send(`/links/${step.link_id}`, "PATCH", { status: "REJECTED" });
    else {
      // A seller's link (two numbers on one part) is stopped by a rejected link for the pair.
      await send("/links", "POST", {
        number_a: from, brand_a: step.from[1] || null, number_b: step.number, brand_b: step.to[1] || null,
        link_type: step.kind === "NEWER" ? "REPLACEMENT" : "EQUIVALENT", status: "REJECTED",
        note: "Rejected from the cross-reference page",
      });
    }
    showError("");
    await Promise.all([after(), loadLinks(), loadSummary()]);
  } catch (error) {
    showError(error.message);
  }
}

function verdictCell(number, match, after) {
  const verdict = async (value) => {
    try {
      await send("/checks", "POST", { number, product_id: match.part.id, verdict: value, kind: match.kind, links: match.links });
      showError("");
      await Promise.all([after(), loadSummary()]);
    } catch (error) {
      showError(error.message);
    }
  };
  return node("div", { className: "xref-verdict" }, [
    match.check ? node("strong", { textContent: match.check === "OK" ? "✓ Right" : "✗ Wrong" }) : null,
    button("Right", () => verdict("OK")),
    button("Wrong", () => verdict("WRONG"), "is-danger"),
  ]);
}

function matchCells(number, match, after) {
  return [
    KINDS[match.kind] + (match.kind === "EQUIVALENT" && match.part?.brand ? ` (${match.part.brand})` : ""),
    partLink(match.part),
    match.number,
    howReached(match, (step, from) => rejectStep(step, from, after)),
    match.part?.offers ?? 0,
    verdictCell(number, match, after),
  ];
}

let lastLookup = null;
async function lookup(number, brand) {
  lastLookup = { number, brand };
  const params = new URLSearchParams({ number });
  if (brand) params.set("brand", brand);
  const result = await api(`/lookup?${params}`);
  const again = () => lookup(number, brand);
  $("#lookup-status").textContent = `${result.matches.length} part(s) offered for ${result.number}.`;
  $("#lookup-rows").replaceChildren(...(result.matches.length
    ? result.matches.map((match) => node("tr", {}, matchCells(result.number, match, again).map(cell)))
    : [empty(6, "No part carries this number or a linked one.")]));
  const wrong = $("#lookup-wrong");
  wrong.hidden = !result.marked_wrong.length;
  wrong.replaceChildren(...(result.marked_wrong.length ? [
    "Marked wrong for this number (not shown to customers): ",
    ...result.marked_wrong.flatMap((part) => [partName(part), " ", button("Undo", async () => {
      await api(`/checks?${new URLSearchParams({ number: result.number, product_id: part.id })}`, { method: "DELETE" });
      await Promise.all([again(), loadSummary()]);
    }), " "]),
  ] : []));
}

$("#lookup-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(event.currentTarget);
  try {
    await lookup(form.get("number").trim(), form.get("brand").trim());
    showError("");
  } catch (error) {
    showError(error.message);
  }
});

async function loadSample() {
  const items = await api("/sample?size=5");
  const rows = items.flatMap((item) => item.matches.map((match) => node("tr", {}, [item.number, ...matchCells(item.number, match, loadSample)].map(cell))));
  $("#sample-rows").replaceChildren(...(rows.length ? rows : [empty(7, "Nothing left to check: every shared number's matches are checked.")]));
}
$("#sample-button").addEventListener("click", () => loadSample().catch((error) => showError(error.message)));

$("#link-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const data = Object.fromEntries(new FormData(form));
  try {
    const link = await send("/links", "POST", { ...data, brand_a: data.brand_a || null, brand_b: data.brand_b || null, status: "VERIFIED" });
    $("#link-status").textContent = link.added ? "Link added." : "That link was there already; it is now marked checked.";
    form.reset();
    await Promise.all([loadLinks(), loadSummary(), lastLookup ? lookup(lastLookup.number, lastLookup.brand) : null]);
  } catch (error) {
    $("#link-status").textContent = error.message;
  }
});

$("#upload-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const status = $("#upload-status");
  status.textContent = "Uploading…";
  try {
    const result = await api("/upload", { method: "POST", body: new FormData(event.currentTarget) });
    status.textContent = `${result.rows} rows: ${result.added} links added, ${result.already_there} already there.`
      + (result.invalid.length ? ` Skipped: ${result.invalid.slice(0, 5).join("; ")}${result.invalid.length > 5 ? "…" : ""}` : "");
    event.currentTarget.reset();
    await Promise.all([loadLinks(), loadSummary()]);
  } catch (error) {
    status.textContent = error.message;
  }
});

async function loadLinks() {
  const links = await api("/links?limit=50");
  const side = (number, brand) => (brand ? `${brand} ${number}` : number);
  $("#link-rows").replaceChildren(...(links.length ? links.map((link) => row(
    side(link.number_a, link.brand_a),
    side(link.number_b, link.brand_b),
    link.link_type === "REPLACEMENT" ? "A replaced by B" : "Same part",
    SOURCES[link.source] || link.source,
    STATUSES[link.status] || link.status,
    node("div", { className: "xref-verdict" }, link.status === "REJECTED"
      ? [button("Restore", () => setStatus(link.id, "ACTIVE"))]
      : [link.status !== "VERIFIED" ? button("Checked", () => setStatus(link.id, "VERIFIED")) : null, button("Reject", () => setStatus(link.id, "REJECTED"), "is-danger")]),
  )) : [empty(6, "No links yet. Seller links (two numbers on one part) work without being listed here.")]));
}

async function setStatus(id, status) {
  try {
    await send(`/links/${id}`, "PATCH", { status });
    await Promise.all([loadLinks(), loadSummary(), lastLookup ? lookup(lastLookup.number, lastLookup.brand) : null]);
  } catch (error) {
    showError(error.message);
  }
}

// Seller pairs: staff decide, nothing is followed before that.
async function loadPairs() {
  const data = await api("/suggestions?limit=30");
  $("#pair-count").textContent = `${data.total} waiting`;
  const parts = (list) => (list.length ? node("div", { className: "xref-steps" }, list.map((part) => node("div", {}, partLink(part)))) : "—");
  const decide = async (pair, status) => {
    try {
      await send("/links", "POST", {
        number_a: pair.number_a, brand_a: pair.brand_a, number_b: pair.number_b, brand_b: pair.brand_b,
        link_type: "EQUIVALENT", status, source: "SELLER",
      });
      showError("");
      await Promise.all([loadPairs(), loadLinks(), loadSummary(), lastLookup ? lookup(lastLookup.number, lastLookup.brand) : null]);
    } catch (error) {
      showError(error.message);
    }
  };
  const side = (number, brand) => (brand ? `${brand.toUpperCase()} ${number}` : number);
  $("#pair-rows").replaceChildren(...(data.pairs.length ? data.pairs.map((pair) => row(
    node("div", {}, [
      node("strong", { className: "mono", textContent: `${side(pair.number_a, pair.brand_a)} · ${side(pair.number_b, pair.brand_b)}` }),
      pair.consecutive ? node("div", { className: "error", textContent: "Consecutive numbers: left and right?" }) : null,
    ]),
    parts(pair.together),
    parts(pair.only_a),
    parts(pair.only_b),
    node("div", { className: "xref-verdict" }, [
      button("Same part", () => decide(pair, "VERIFIED")),
      button("Different parts", () => decide(pair, "REJECTED"), "is-danger"),
    ]),
  )) : [empty(5, "No seller pair is waiting for a decision.")]));
}

async function loadReported() {
  const parts = await api("/reported");
  $("#reported-rows").replaceChildren(...(parts.length ? parts.map((item) => row(
    partLink(item.part), item.reports, item.cars.join(", ") || "—",
    node("div", {}, item.numbers.map((number) => button(number, () => {
      $("#lookup-form").number.value = number;
      lookup(number, "").catch((error) => showError(error.message));
      $("#lookup-form").scrollIntoView({ behavior: "smooth" });
    }, "is-small"))),
  )) : [empty(4, "No buyer has reported a part as not fitting.")]));
}

Promise.all([loadSummary(), loadPairs(), loadLinks(), loadReported()]).catch((error) => showError(error.message));
