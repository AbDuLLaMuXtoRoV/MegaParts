const PROBLEMS = {
  LENGTH: "Not 17 characters",
  CHARACTERS: "Letters other than A–Z and 0–9, or a Q",
  CHECK_DIGIT: "Check digit wrong (US, Canadian or Chinese car)",
  EMPTY: "Empty",
};
const SOURCES = { VPIC: "vPIC", PATTERN: "Our pattern", CUSTOMER: "Customer", PAID: "Paid lookup", NONE: "Nothing" };

const cell = (text) => { const td = document.createElement("td"); td.textContent = text ?? "—"; return td; };
const row = (...values) => { const tr = document.createElement("tr"); tr.append(...values.map(cell)); return tr; };
const empty = (columns, text) => { const tr = row(text); tr.firstChild.colSpan = columns; return tr; };
const date = (value) => new Date(value).toLocaleString("en-GB", { dateStyle: "short", timeStyle: "short" });
const percent = (part, whole) => (whole ? `${Math.round((100 * part) / whole)}%` : "—");

fetch("/api/admin/vin/stats").then(async (response) => {
  if (!response.ok) throw new Error("The VIN report could not be loaded. Reload the page.");
  return response.json();
}).then((stats) => {
  const thisMonth = new Date().toISOString().slice(0, 7);
  const current = stats.months.find((month) => month.month === thisMonth);
  document.querySelector("#metric-entered").textContent = current ? current.entered : 0;
  document.querySelector("#metric-valid").textContent = current ? percent(current.valid, current.entered) : "—";
  document.querySelector("#metric-free").textContent = current?.free_share != null ? `${current.free_share}%` : "—";

  document.querySelector("#month-rows").replaceChildren(...(stats.months.length
    ? stats.months.map((month) => row(month.month, month.entered, month.valid, month.cache, month.vpic, month.pattern, month.none, month.free_share != null ? `${month.free_share}%` : "—"))
    : [empty(8, "No VINs yet.")]));

  document.querySelector("#pattern-count").textContent = `${stats.patterns.confirmed} confirmed · ${stats.patterns.likely} probable`;
  document.querySelector("#feedback-rows").replaceChildren(...(stats.feedback.length
    ? stats.feedback.map((item) => row(
      date(item.created_at),
      item.vin,
      item.shown_car ? `${item.shown_car} (${SOURCES[item.shown_source] || item.shown_source})` : SOURCES.NONE,
      item.correct === true ? "Yes" : item.correct === false ? "No" : "Told us",
      item.car,
    ))
    : [empty(5, "No answers yet.")]));

  const problems = Object.entries(stats.problems);
  document.querySelector("#problem-rows").replaceChildren(...(problems.length
    ? problems.map(([problem, count]) => row(PROBLEMS[problem] || problem, count))
    : [empty(2, "None yet.")]));
  document.querySelector("#unknown-rows").replaceChildren(...(stats.unknown_makers.length
    ? stats.unknown_makers.map((item) => row(item.wmi, item.count))
    : [empty(2, "None yet.")]));
}).catch((error) => {
  const box = document.querySelector("#vin-error");
  box.hidden = false;
  box.textContent = error.message;
});

// Layer 3: what the paid provider (17vin) cost, and whether it is working.
const FAILURES = {
  ACCOUNT: "17vin refused the login, or the balance is used up",
  ERROR: "17vin returned an error",
  OFFLINE: "17vin could not be reached",
};
fetch("/api/admin/vin/paid").then(async (response) => {
  if (!response.ok) throw new Error("The paid lookup report could not be loaded. Reload the page.");
  return response.json();
}).then((paid) => {
  document.querySelector("#paid-count").textContent = `${paid.builds} ${paid.builds === 1 ? "car" : "cars"} kept`;
  document.querySelector("#paid-status").textContent = paid.configured
    ? `On. Customers with an imported car can ask for its exact build (never for local UzAuto cars). Each car is paid for once and kept. Limits: ${paid.daily_limit} lookups a day for the whole site, ${paid.visitor_daily_limit} per visitor; ${paid.today} in the last 24 hours. Cost estimate at $${paid.price} per car found.`
    : "Off: customers don't see the button. To switch it on, put your 17vin API login in .env as VIN17_USER and VIN17_PASSWORD, then restart the site.";
  if (paid.problem) {
    const box = document.querySelector("#paid-problem");
    box.hidden = false;
    box.textContent = `Last failure ${date(paid.problem.created_at)}: ${FAILURES[paid.problem.status] || paid.problem.status}${paid.problem.code != null ? ` (code ${paid.problem.code})` : ""}.`;
  }
  document.querySelector("#paid-rows").replaceChildren(...(paid.months.length
    ? paid.months.map((month) => row(month.month, month.calls, month.found, month.not_found, month.failed, `$${month.cost.toFixed(2)}`))
    : [empty(6, "No paid lookups yet.")]));
  document.querySelector("#paid-balance-row").hidden = !paid.configured;
}).catch((error) => {
  const box = document.querySelector("#paid-problem");
  box.hidden = false;
  box.textContent = error.message;
});

document.querySelector("#paid-balance").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const text = document.querySelector("#paid-balance-text");
  button.disabled = true;
  text.textContent = "Asking 17vin…";
  try {
    const response = await fetch("/api/admin/vin/paid/balance", { method: "POST" });
    const body = await response.json().catch(() => ({}));
    text.textContent = response.ok
      ? `Balance: ${body.balance ?? "—"}${body.remark ? ` (${body.remark})` : ""}`
      : body.detail || "17vin could not be asked.";
  } catch {
    text.textContent = "17vin could not be asked.";
  }
  button.disabled = false;
});
