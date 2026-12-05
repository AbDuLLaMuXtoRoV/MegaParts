// Admin -> Delivery: orders by seller part, the delivery schedule, pickup places and seller links.
const $ = (selector) => document.querySelector(selector);
const API = "/api/admin/fulfillment";
const PICKUP = ["PREPARING", "READY_FOR_PICKUP", "COLLECTED", "PICKUP_DELAYED", "CANCELLED"];
const DELIVERY = ["ORDER_PLACED", "PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER", "PICKED_UP", "IN_TRANSIT", "ARRIVING", "DELIVERED", "DELIVERY_FAILED", "CANCELLED"];
const WEEKDAYS = [["1", "Mon"], ["2", "Tue"], ["3", "Wed"], ["4", "Thu"], ["5", "Fri"], ["6", "Sat"], ["7", "Sun"]];
const words = (status) => status.replaceAll("_", " ").toLowerCase();
const when = (value) => (value ? new Date(value).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "short" }) : "—");
const day = (value) => (value ? new Date(`${value}T00:00:00`).toLocaleDateString("en-GB", { weekday: "short", day: "numeric", month: "short" }) : "—");
let suppliers = [];

function h(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  Object.entries(attrs).forEach(([key, value]) => {
    if (value === null || value === undefined || value === false) return;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "value") node.value = value;
    else node.setAttribute(key, value === true ? "" : value);
  });
  node.append(...[].concat(children).filter((child) => child !== null && child !== undefined && child !== false));
  return node;
}

function showError(message) {
  $("#delivery-error").textContent = message;
  $("#delivery-error").hidden = !message;
  if (message) $("#delivery-error").scrollIntoView({ block: "center" });
}

async function send(url, method = "POST", body = undefined) {
  const response = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  if (!response.ok) {
    let detail = `${response.status}`;
    try {
      const data = await response.json();
      detail = typeof data.detail === "string" ? data.detail : data.detail?.message || JSON.stringify(data.detail);
    } catch { /* keep the status code */ }
    throw new Error(detail);
  }
  return response.status === 204 ? null : response.json();
}

// ---------- Orders ----------

function statusSelect(group) {
  const select = h("select", { "aria-label": "Status" }, (group.method === "PICKUP" ? PICKUP : DELIVERY).map((status) => h("option", { value: status, text: words(status) })));
  select.value = group.status;
  return select;
}

function groupRow(order, group) {
  const select = statusSelect(group);
  const note = h("input", { type: "text", maxlength: "500", placeholder: "Note (optional)", "aria-label": "Note" });
  const save = h("button", { type: "button", class: "secondary-button", text: "Save status", onclick: async () => {
    try {
      await send(`${API}/groups/${group.id}/status`, "POST", { status: select.value, note: note.value || null });
      showError("");
      loadOrders();
    } catch (error) { showError(`Status not saved: ${error.message}`); }
  } });
  const delivery = group.delivery;
  const info = group.method === "PICKUP"
    ? h("div", { class: "dl-info" }, [
      h("strong", { text: group.location ? group.location.name : "—" }),
      h("span", { text: group.location?.address || "" }),
      group.location?.from_seller ? h("span", { class: "dl-warn", text: "No pickup place set up: the seller's address is shown" }) : null,
      locationPicker(group),
    ])
    : h("div", { class: "dl-info" }, [
      h("span", { text: `Wanted: ${day(group.preferred_date)}${group.time_slot_label ? `, ${group.time_slot_label}` : ""}` }),
      h("span", { text: `Confirmed: ${delivery?.confirmed_date ? `${day(delivery.confirmed_date)}${delivery.confirmed_slot ? `, ${delivery.confirmed_slot}` : ""}` : "not yet"}` }),
      h("span", { text: `${delivery?.provider || "—"} · ${group.external_id || "not booked"}${delivery?.tracking_number ? ` · tracking ${delivery.tracking_number}` : ""}` }),
      group.date_unavailable ? h("span", { class: "dl-warn", text: "The chosen day is now closed: agree a new day with the customer" }) : null,
      group.delivery_error ? h("span", { class: "dl-warn", text: `Courier service: ${group.delivery_error} (attempt ${group.attempts})` }) : null,
      h("div", { class: "dl-buttons" }, [
        group.external_id ? null : h("button", { type: "button", class: "secondary-button", text: "Send to courier service", onclick: async () => {
          try { await send(`${API}/groups/${group.id}/book`); showError(""); } catch (error) { showError(`Not booked: ${error.message}`); }
          loadOrders();
        } }),
        group.external_id ? h("button", { type: "button", class: "secondary-button", text: "Refresh tracking", onclick: async () => {
          try { await send(`${API}/groups/${group.id}/refresh`); showError(""); } catch (error) { showError(`Tracking not refreshed: ${error.message}`); }
          loadOrders();
        } }) : null,
      ]),
    ]);
  return h("tr", {}, [
    h("td", {}, [h("strong", { text: group.supplier_name }), h("div", { class: "dl-muted", text: group.method === "PICKUP" ? "Pickup" : "Delivery" })]),
    h("td", {}, h("ul", { class: "dl-items" }, group.items.map((item) => h("li", { text: `${item.name} × ${item.quantity}${item.status === "CANCELLED" ? " (cancelled)" : ""}` })))),
    h("td", {}, info),
    h("td", {}, [h("span", { class: `dl-status is-${group.status.toLowerCase()}`, text: words(group.status) })]),
    h("td", { class: "dl-change" }, [select, note, save]),
  ]);
}

function locationPicker(group) {
  const supplier = suppliers.find((entry) => entry.id === group.supplier_id);
  const places = (supplier?.locations || []).filter((location) => location.is_active);
  if (places.length < 2) return null;
  const select = h("select", { "aria-label": "Pickup place" }, places.map((location) => h("option", { value: String(location.id), text: location.name })));
  select.value = String(group.pickup_location_id || "");
  select.addEventListener("change", async () => {
    try { await send(`${API}/groups/${group.id}`, "PATCH", { pickup_location_id: Number(select.value) }); showError(""); loadOrders(); } catch (error) { showError(`Place not changed: ${error.message}`); }
  });
  return h("label", { class: "dl-inline" }, ["Hand over at ", select]);
}

async function loadOrders() {
  const params = new URLSearchParams(new FormData($("#order-filters")));
  [...params.keys()].forEach((key) => { if (!params.get(key)) params.delete(key); });
  try {
    const orders = await send(`${API}/orders?${params}`, "GET");
    $("#order-count").textContent = `${orders.length}`;
    $("#order-list").replaceChildren(...(orders.length ? orders.map((order) => h("article", { class: "dl-order" }, [
      h("header", {}, [
        h("div", {}, [
          h("h3", { text: `${order.number} · ${order.status.toLowerCase()}` }),
          h("p", { class: "dl-muted", text: `${when(order.created_at)} · ${order.customer_name} · ${order.phone}` }),
          order.address ? h("p", { class: "dl-muted", text: `Deliver to: ${[order.address.region, order.address.district, order.address.street, order.address.building, order.address.apartment && `apt ${order.address.apartment}`, order.address.details].filter(Boolean).join(", ")}${order.address.courier_note ? ` · Note: ${order.address.courier_note}` : ""}` }) : null,
        ]),
      ]),
      h("div", { class: "table-wrap" }, h("table", { class: "text-table" }, [
        h("thead", {}, h("tr", {}, ["Seller", "Parts", "Pickup or delivery", "Status", "Change"].map((title) => h("th", { text: title })))),
        h("tbody", {}, order.groups.map((group) => groupRow(order, group))),
      ])),
    ])) : [h("p", { class: "dl-muted", text: "No orders match." })]));
  } catch (error) { showError(`Orders could not be loaded: ${error.message}`); }
}

// ---------- Schedule ----------

function weekdayBoxes(name, value) {
  return h("div", { class: "dl-weekdays", role: "group", "aria-label": "Days" }, WEEKDAYS.map(([number, label]) => h("label", {}, [
    h("input", { type: "checkbox", name, value: number, checked: value.includes(number) }), ` ${label}`,
  ])));
}

function slotRow(slot = { start_time: "10:00", end_time: "13:00", weekdays: "1234567", is_active: true }) {
  const row = h("div", { class: "dl-slot" }, [
    h("input", { type: "time", name: "start", value: slot.start_time, required: true, "aria-label": "From" }),
    h("span", { text: "–" }),
    h("input", { type: "time", name: "end", value: slot.end_time, required: true, "aria-label": "To" }),
    weekdayBoxes("slotday", slot.weekdays),
    h("label", {}, [h("input", { type: "checkbox", name: "active", checked: slot.is_active }), " open"]),
    h("button", { type: "button", class: "link-button", text: "Remove", onclick: () => row.remove() }),
  ]);
  return row;
}

function closedRow(closed = { day: "", reason: "" }) {
  const row = h("div", { class: "dl-closed" }, [
    h("input", { type: "date", name: "day", value: closed.day, required: true, "aria-label": "Closed day" }),
    h("input", { type: "text", name: "reason", value: closed.reason || "", maxlength: "200", placeholder: "Reason (holiday…)", "aria-label": "Reason" }),
    h("button", { type: "button", class: "link-button", text: "Remove", onclick: () => row.remove() }),
  ]);
  return row;
}

function renderSchedule(schedule) {
  $("#provider-line").textContent = schedule.provider === "mock"
    ? "Courier service: test mode (mock). Deliveries are booked instantly and nothing is sent anywhere. Set DELIVERY_PROVIDER=noor once Noor's API is connected (docs/noor-integration.md)."
    : `Courier service: ${schedule.provider}${schedule.provider_configured ? "" : " (not configured: set the NOOR_* settings)"}`;
  const slots = h("div", { class: "dl-slots" }, schedule.slots.map((slot) => slotRow(slot)));
  const closed = h("div", { class: "dl-closed-list" }, schedule.closed_dates.map((entry) => closedRow(entry)));
  const form = $("#schedule-form");
  form.replaceChildren(
    h("label", { class: "dl-inline" }, [h("input", { type: "checkbox", name: "enabled", checked: schedule.enabled }), " Offer delivery at checkout"]),
    h("div", { class: "dl-grid" }, [
      h("label", { class: "field" }, [h("span", { class: "field-label", text: "Fee per seller's part (0 = the courier service prices it)" }), h("input", { type: "number", name: "fee", min: "0", step: "1000", value: String(Number(schedule.fee)) })]),
      h("label", { class: "field" }, [h("span", { class: "field-label", text: "Currency" }), h("select", { name: "currency" }, ["UZS", "USD"].map((code) => h("option", { value: code, text: code, selected: schedule.currency === code })))]),
      h("label", { class: "field" }, [h("span", { class: "field-label", text: "Preparation time (hours)" }), h("input", { type: "number", name: "min_prep_hours", min: "0", max: "336", value: String(schedule.min_prep_hours) })]),
      h("label", { class: "field" }, [h("span", { class: "field-label", text: "Days ahead to offer" }), h("input", { type: "number", name: "days_ahead", min: "1", max: "60", value: String(schedule.days_ahead) })]),
    ]),
    h("div", { class: "field" }, [h("span", { class: "field-label", text: "Courier days" }), weekdayBoxes("weekday", schedule.weekdays)]),
    h("div", { class: "field" }, [h("span", { class: "field-label", text: "Time windows" }), slots,
      h("button", { type: "button", class: "secondary-button", text: "Add a window", onclick: () => slots.append(slotRow()) })]),
    h("div", { class: "field" }, [h("span", { class: "field-label", text: "Closed days and holidays" }), closed,
      h("button", { type: "button", class: "secondary-button", text: "Add a closed day", onclick: () => closed.append(closedRow()) })]),
    h("button", { type: "submit", class: "primary-button", text: "Save schedule" }),
  );
  $("#schedule-preview").replaceChildren(
    h("h3", { text: "What customers can pick now" }),
    schedule.days.length
      ? h("ul", { class: "dl-days" }, schedule.days.map((entry) => h("li", {}, [h("strong", { text: day(entry.date) }), ` ${entry.slots.map((slot) => slot.label).join(", ") || "any time"}`])))
      : h("p", { class: "dl-warn", text: "No day is open: customers cannot choose delivery." }),
  );
}

$("#schedule-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const checked = (root, name) => [...root.querySelectorAll(`input[name=${name}]:checked`)].map((box) => box.value).join("");
  const payload = {
    enabled: form.querySelector("[name=enabled]").checked,
    fee: Number(form.querySelector("[name=fee]").value || 0),
    currency: form.querySelector("[name=currency]").value,
    min_prep_hours: Number(form.querySelector("[name=min_prep_hours]").value || 0),
    days_ahead: Number(form.querySelector("[name=days_ahead]").value || 14),
    weekdays: checked(form.querySelector(".field > .dl-weekdays"), "weekday"),
    slots: [...form.querySelectorAll(".dl-slot")].map((row) => ({
      start_time: row.querySelector("[name=start]").value, end_time: row.querySelector("[name=end]").value,
      weekdays: checked(row, "slotday") || "1234567", is_active: row.querySelector("[name=active]").checked,
    })),
    closed_dates: [...form.querySelectorAll(".dl-closed")].filter((row) => row.querySelector("[name=day]").value).map((row) => ({
      day: row.querySelector("[name=day]").value, reason: row.querySelector("[name=reason]").value || null,
    })),
  };
  if (!payload.weekdays) { showError("Choose at least one courier day."); return; }
  try {
    renderSchedule(await send(`${API}/schedule`, "PUT", payload));
    showError("");
    loadOrders();  // a closed day may now affect an order
  } catch (error) { showError(`Schedule not saved: ${error.message}`); }
});

// ---------- Sellers and pickup places ----------

function locationForm(supplier, location = null) {
  const value = (key) => (location && location[key] != null ? String(location[key]) : "");
  const input = (name, label, attrs = {}) => h("label", { class: "field" }, [h("span", { class: "field-label", text: label }), h("input", { name, value: value(name), ...attrs })]);
  const form = h("form", { class: "dl-location-form" }, [
    h("div", { class: "dl-grid" }, [
      input("name", "Name", { required: true, maxlength: "200", placeholder: "Main shop" }),
      input("address", "Address", { required: true, maxlength: "1000" }),
      input("city", "City", { maxlength: "200" }),
      input("district", "District / market", { maxlength: "200" }),
      input("phone", "Phone", { maxlength: "50" }),
      input("work_hours", "Hours", { maxlength: "200", placeholder: "Mon–Sat 9:00–18:00" }),
      input("latitude", "Latitude", { type: "number", step: "0.000001", min: "-90", max: "90" }),
      input("longitude", "Longitude", { type: "number", step: "0.000001", min: "-180", max: "180" }),
      input("map_url", "Map link", { type: "url", maxlength: "500", placeholder: "https://maps.app.goo.gl/…" }),
      input("instructions", "How to find it", { maxlength: "1000", placeholder: "Row 4, stall 12" }),
    ]),
    h("label", { class: "dl-inline" }, [h("input", { type: "checkbox", name: "is_default", checked: location ? location.is_default : !supplier.locations.length }), " Offer first"]),
    h("label", { class: "dl-inline" }, [h("input", { type: "checkbox", name: "is_active", checked: location ? location.is_active : true }), " In use"]),
    h("button", { type: "submit", class: "primary-button", text: location ? "Save place" : "Add place" }),
  ]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const data = Object.fromEntries(new FormData(form));
    const number = (text) => (text === "" ? null : Number(text));
    const payload = {
      supplier_id: supplier.id, name: data.name, address: data.address,
      city: data.city || null, district: data.district || null, phone: data.phone || null, work_hours: data.work_hours || null,
      latitude: number(data.latitude), longitude: number(data.longitude), map_url: data.map_url || null,
      instructions: data.instructions || null, is_default: form.querySelector("[name=is_default]").checked,
      is_active: form.querySelector("[name=is_active]").checked,
    };
    try {
      await send(location ? `${API}/locations/${location.id}` : `${API}/locations`, location ? "PUT" : "POST", payload);
      showError("");
      loadSuppliers();
    } catch (error) { showError(`Place not saved: ${error.message}`); }
  });
  return form;
}

function supplierCard(supplier) {
  const hours = h("input", { value: supplier.work_hours || "", maxlength: "200", placeholder: "Mon–Sat 9:00–18:00", "aria-label": "Seller hours" });
  return h("details", { class: "dl-supplier" }, [
    h("summary", {}, [h("strong", { text: supplier.name }), h("span", { class: "dl-muted", text: ` · ${supplier.locations.filter((location) => location.is_active).length} place(s)` })]),
    h("div", { class: "dl-supplier-body" }, [
      h("div", { class: "dl-row" }, [h("span", { class: "field-label", text: "Seller hours" }), hours,
        h("button", { type: "button", class: "secondary-button", text: "Save hours", onclick: async (event) => {
          try { await send(`${API}/suppliers/${supplier.id}`, "PATCH", { work_hours: hours.value || null }); event.currentTarget.textContent = "Saved"; } catch (error) { showError(`Hours not saved: ${error.message}`); }
        } })]),
      h("div", { class: "dl-row" }, [h("span", { class: "field-label", text: "Panel login" }), h("a", { href: "/admin/panel#sellers", text: "Set up in Control panel → Sellers" })]),
      ...supplier.locations.map((place) => h("details", { class: "dl-place" }, [
        h("summary", { text: `${place.name} · ${place.address}${place.latitude == null ? " · no map point" : ""}${place.is_active ? "" : " · not in use"}` }),
        locationForm(supplier, place),
      ])),
      h("details", { class: "dl-place", open: !supplier.locations.length }, [h("summary", { text: "Add a pickup place" }), locationForm(supplier)]),
    ]),
  ]);
}

async function loadSuppliers() {
  try {
    suppliers = await send(`${API}/suppliers`, "GET");
    const open = new Set([...document.querySelectorAll(".dl-supplier[open] > summary strong")].map((node) => node.textContent));
    $("#supplier-list").replaceChildren(...suppliers.map((supplier) => {
      const card = supplierCard(supplier);
      card.open = open.has(supplier.name);
      return card;
    }));
  } catch (error) { showError(`Sellers could not be loaded: ${error.message}`); }
}

async function loadWebhooks() {
  try {
    const events = await send(`${API}/webhooks`, "GET");
    $("#webhook-count").textContent = `${events.length}`;
    $("#webhook-rows").replaceChildren(...(events.length ? events.map((event) => h("tr", {}, [
      h("td", { text: when(event.received_at) }), h("td", { text: event.provider }), h("td", { text: event.event_id || "—" }),
      h("td", { text: event.signature_valid ? "yes" : "no" }), h("td", { text: event.error || (event.processed_at ? "applied" : "—") }),
    ])) : [h("tr", {}, h("td", { colspan: "5", class: "dl-muted", text: "No calls yet." }))]));
  } catch { /* the rest of the page still works */ }
}

[...new Set([...DELIVERY, ...PICKUP])].forEach((status) => $("#status-filter").append(h("option", { value: status, text: words(status) })));
$("#order-filters").addEventListener("submit", (event) => { event.preventDefault(); loadOrders(); });
$("#order-filters").addEventListener("change", () => loadOrders());
Promise.all([loadSuppliers(), send(`${API}/schedule`, "GET").then(renderSchedule)]).catch((error) => showError(error.message)).finally(loadOrders);
loadWebhooks();
