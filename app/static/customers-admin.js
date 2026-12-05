// Admin -> Customers: find an account and reset a forgotten password.
const $ = (selector) => document.querySelector(selector);
const when = (value) => (value ? new Date(value).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "—");

function cell(content) {
  const td = document.createElement("td");
  td.append(content ?? "—");
  return td;
}

function resetControl(customer) {
  const box = document.createElement("div");
  box.className = "dl-buttons";
  const start = () => {
    const button = document.createElement("button");
    button.type = "button"; button.className = "secondary-button"; button.textContent = "Reset password";
    button.addEventListener("click", ask);
    box.replaceChildren(button);
  };
  const ask = () => {
    const sure = document.createElement("button");
    sure.type = "button"; sure.className = "primary-button"; sure.textContent = `Yes, reset ${customer.name}'s password`;
    const no = document.createElement("button");
    no.type = "button"; no.className = "secondary-button"; no.textContent = "Cancel";
    no.addEventListener("click", start);
    sure.addEventListener("click", async () => {
      sure.disabled = true;
      const response = await fetch(`/api/admin/customers/${customer.id}/reset-password`, { method: "POST" });
      if (!response.ok) { $("#customers-error").hidden = false; $("#customers-error").textContent = "Password not reset."; start(); return; }
      const { temporary_password: temporary } = await response.json();
      const shown = document.createElement("strong");
      shown.className = "dl-temp";
      shown.textContent = `Temporary password: ${temporary}`;
      const note = document.createElement("span");
      note.className = "dl-muted";
      note.textContent = " Read it to the buyer now; it is not shown again.";
      box.replaceChildren(shown, note);
    });
    box.replaceChildren(sure, no);
  };
  start();
  return box;
}

async function load() {
  const q = new FormData($("#customer-search")).get("q") || "";
  const response = await fetch(`/api/admin/customers${q ? `?q=${encodeURIComponent(q)}` : ""}`);
  if (!response.ok) { $("#customers-error").hidden = false; $("#customers-error").textContent = "Customers could not be loaded."; return; }
  const rows = await response.json();
  $("#customer-count").textContent = String(rows.length);
  $("#customer-rows").replaceChildren(...(rows.length ? rows.map((customer) => {
    const tr = document.createElement("tr");
    tr.append(cell(customer.name), cell(customer.phone_verified ? `${customer.phone} ✓` : customer.phone), cell(when(customer.created_at)), cell(when(customer.last_login_at)),
      cell(String(customer.orders)), cell(resetControl(customer)));
    return tr;
  }) : [(() => { const tr = document.createElement("tr"); const td = cell("No accounts found."); td.colSpan = 6; tr.append(td); return tr; })()]));
}

// Test mode: the codes that would have been sent.
async function loadTestSms() {
  const session = await fetch("/api/v1/account/session").then((response) => response.json()).catch(() => ({}));
  if (!session.sms_test) return;
  $("#test-sms").hidden = false;
  const draw = async () => {
    const response = await fetch("/api/admin/customers/test-sms");
    if (!response.ok) return;
    const rows = await response.json();
    $("#test-sms-count").textContent = String(rows.length);
    $("#test-sms-rows").replaceChildren(...(rows.length ? rows.map((sms) => {
      const tr = document.createElement("tr");
      tr.append(cell(sms.phone), cell(sms.text), cell(when(sms.at)));
      return tr;
    }) : [(() => { const tr = document.createElement("tr"); const td = cell("No codes asked for since the server started."); td.colSpan = 3; tr.append(td); return tr; })()]));
  };
  await draw();
  setInterval(draw, 5000);
}
loadTestSms();

$("#customer-search").addEventListener("submit", (event) => { event.preventDefault(); load(); });
load();
