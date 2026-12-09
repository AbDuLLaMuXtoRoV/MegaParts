/* MegaParts in Telegram (/tg): the whole shop inside the bot — search, catalog, parts,
   basket and checkout, orders, sellers and the buyer's profile. Every request carries
   Telegram's signed data; the server checks it (app/tg_webapp.py). Words: tg-words.js. */
"use strict";

const tg = window.Telegram && window.Telegram.WebApp;
const initData = (tg && tg.initData) || "";
const can = (version) => Boolean(tg && tg.isVersionAtLeast && tg.isVersionAtLeast(version));
const app = document.getElementById("app");
const tabsNav = document.getElementById("tabs");
const WORDS = window.TG_WORDS;

let lang = "uz";
const t = (key, ...args) => {
  const value = WORDS[lang][key] ?? WORDS.uz[key];
  return typeof value === "function" ? value(...args) : value;
};

// ---------- Icons (fixed markup only) ----------

const ICON = {
  search: '<svg viewBox="0 0 24 24"><circle cx="11" cy="11" r="6.5"/><path d="m16 16 4 4"/></svg>',
  grid: '<svg viewBox="0 0 24 24"><rect x="4" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5"/></svg>',
  basket: '<svg viewBox="0 0 24 24"><path d="M3.5 5h2l2.2 10h10.1l2-7.5H6.6"/><circle cx="9" cy="19" r="1.3"/><circle cx="17" cy="19" r="1.3"/></svg>',
  store: '<svg viewBox="0 0 24 24"><path d="M3 9.5 4.6 4h14.8L21 9.5"/><path d="M3 9.5h18v1.2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0Z"/><path d="M4.5 13.4V20h15v-6.6"/><path d="M10 20v-4.5h4V20"/></svg>',
  bookmark: '<svg viewBox="0 0 24 24"><path d="M7 4h10v16l-5-3.5L7 20z"/></svg>',
  box: '<svg viewBox="0 0 24 24"><path d="M4 7.5 12 3.5l8 4v9l-8 4-8-4z"/><path d="m4 7.5 8 4 8-4M12 11.5v9"/></svg>',
  pin: '<svg viewBox="0 0 24 24"><path d="M12 21s-6.5-5.6-6.5-11a6.5 6.5 0 0 1 13 0c0 5.4-6.5 11-6.5 11Z"/><circle cx="12" cy="10" r="2.3"/></svg>',
  phone: '<svg viewBox="0 0 24 24"><path d="M6.6 3.8h2.6l1.4 4-1.9 1.3a11.6 11.6 0 0 0 6.2 6.2l1.3-1.9 4 1.4v2.6a1.9 1.9 0 0 1-2 1.9C10.6 18.9 5.1 13.4 4.7 5.8a1.9 1.9 0 0 1 1.9-2Z"/></svg>',
  send: '<svg viewBox="0 0 24 24"><path d="M20.5 4 3.8 10.6l6 2.1 2.2 6.3L20.5 4Z"/><path d="m9.8 12.7 4.4-4.1"/></svg>',
  route: '<svg viewBox="0 0 24 24"><circle cx="6" cy="18" r="2.2"/><circle cx="18" cy="6" r="2.2"/><path d="M8.2 18H15a3 3 0 0 0 0-6H9a3 3 0 0 1 0-6h6.8"/></svg>',
  bell: '<svg viewBox="0 0 24 24"><path d="M6 16.5V11a6 6 0 0 1 12 0v5.5l1.5 1.5h-15Z"/><path d="M10 20.5a2.2 2.2 0 0 0 4 0"/></svg>',
  truck: '<svg viewBox="0 0 24 24"><path d="M2.5 6h11v10h-11z"/><path d="M13.5 9.5h4.2l3.3 3.6V16h-7.5"/><circle cx="6.5" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/></svg>',
  car: '<svg viewBox="0 0 24 24"><path d="M4 16.5v-4l2-5.2A2 2 0 0 1 7.9 6h8.2a2 2 0 0 1 1.9 1.3l2 5.2v4"/><path d="M3.5 12.5h17v4.5h-17z"/><circle cx="7.5" cy="17" r="1.6"/><circle cx="16.5" cy="17" r="1.6"/></svg>',
  globe: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M3.5 12h17M12 3.5c2.4 2.4 3.6 5.2 3.6 8.5s-1.2 6.1-3.6 8.5c-2.4-2.4-3.6-5.2-3.6-8.5S9.6 5.9 12 3.5Z"/></svg>',
  help: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="8.5"/><path d="M9.6 9.4a2.5 2.5 0 1 1 3.4 2.3c-.6.3-1 .8-1 1.5v.6"/><path d="M12 16.6v.1"/></svg>',
  star: '<svg viewBox="0 0 24 24"><path d="m12 3.8 2.5 5.1 5.6.8-4 4 .9 5.6-5-2.7-5 2.7.9-5.6-4-4 5.6-.8z"/></svg>',
  plus: '<svg viewBox="0 0 24 24"><path d="M12 5v14M5 12h14"/></svg>',
  minus: '<svg viewBox="0 0 24 24"><path d="M5 12h14"/></svg>',
  check: '<svg viewBox="0 0 24 24"><path d="m5 12.5 4.5 4.5L19 7.5"/></svg>',
  close: '<svg viewBox="0 0 24 24"><path d="m6 6 12 12M18 6 6 18"/></svg>',
  copy: '<svg viewBox="0 0 24 24"><rect x="8" y="8" width="11.5" height="11.5" rx="2"/><path d="M15.5 8V5.5a1.5 1.5 0 0 0-1.5-1.5H5.5A1.5 1.5 0 0 0 4 5.5V14a1.5 1.5 0 0 0 1.5 1.5H8"/></svg>',
  part: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M12 3.5v3M12 17.5v3M3.5 12h3M17.5 12h3M6 6l2.1 2.1M15.9 15.9 18 18M6 18l2.1-2.1M15.9 8.1 18 6"/></svg>',
};

// ---------- Small helpers ----------

function el(tag, attrs = {}, children = []) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "text") node.textContent = value;
    else if (key === "icon") node.innerHTML = ICON[value];
    else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  for (const child of [].concat(children)) {
    if (child === null || child === undefined || child === false) continue;
    node.append(child instanceof Node ? child : document.createTextNode(String(child)));
  }
  return node;
}
const icon = (name, className = "icon-box") => el("span", { class: className, icon: name, "aria-hidden": "true" });
const glyph = (name) => el("span", { class: "glyph", icon: name, "aria-hidden": "true" });
const chevron = () => el("span", { class: "chev", "aria-hidden": "true" });

const storage = {
  get(key) { try { return localStorage.getItem(key); } catch { return null; } },
  set(key, value) { try { localStorage.setItem(key, value); } catch { /* private mode */ } },
};
const readJson = (key, fallback) => { try { return JSON.parse(storage.get(key)) ?? fallback; } catch { return fallback; } };

let sessionId = storage.get("megaparts_tg_session");
if (!sessionId || sessionId.length < 8) {
  const random = window.crypto && crypto.randomUUID ? crypto.randomUUID() : `${Date.now()}-${Math.random().toString(36).slice(2)}`;
  sessionId = `tg-${random}`;
  storage.set("megaparts_tg_session", sessionId);
}

async function api(path, { method = "GET", body } = {}) {
  const headers = { Accept: "application/json" };
  if (initData) headers["X-Telegram-Init-Data"] = initData;
  if (body !== undefined) headers["Content-Type"] = "application/json";
  let response;
  try {
    response = await fetch(path, { method, headers, credentials: "same-origin", body: body === undefined ? undefined : JSON.stringify(body) });
  } catch {
    throw Object.assign(new Error("network"), { code: "network", status: 0 });
  }
  if (response.status === 204) return null;
  let data = null;
  try { data = await response.json(); } catch { /* not JSON */ }
  if (!response.ok) {
    const detail = data && data.detail;
    throw Object.assign(new Error((detail && detail.message) || response.statusText), {
      status: response.status, code: (detail && detail.code) || String(response.status),
    });
  }
  return data;
}

const numberText = (value, decimals = 0) => new Intl.NumberFormat("ru-RU", { minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(Number(value));
function money(value, currency) {
  if (value === null || value === undefined) return t("priceAsk");
  if (!currency || currency === "UZS") return `${numberText(Math.round(Number(value)))} ${t("som")}`;
  return currency === "USD" ? `${numberText(value, 2)} $` : `${numberText(value, 2)} ${currency}`;
}
const pad = (n) => String(n).padStart(2, "0");
const dayStart = (d) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime();
function when(iso, withTime = true) {
  const date = new Date(iso);
  const now = new Date();
  const days = Math.round((dayStart(now) - dayStart(date)) / 86400000);
  const time = `${pad(date.getHours())}:${pad(date.getMinutes())}`;
  const day = days === 0 ? t("today") : days === 1 ? t("yesterday")
    : `${pad(date.getDate())}.${pad(date.getMonth() + 1)}${date.getFullYear() === now.getFullYear() ? "" : `.${date.getFullYear()}`}`;
  return withTime ? `${day}, ${time}` : day;
}
function dayText(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  return `${pad(day)}.${pad(month)}.${year}`;
}
function dayChip(isoDate) {
  const [year, month, day] = isoDate.split("-").map(Number);
  const date = new Date(year, month - 1, day);
  const days = Math.round((dayStart(date) - dayStart(new Date())) / 86400000);
  const top = days === 0 ? t("today") : days === 1 ? t("tomorrow") : t("weekdays")[date.getDay()];
  return [top, `${pad(day)}.${pad(month)}`];
}
const phoneText = (phone) => {
  const digits = (phone || "").replace(/\D/g, "");
  return digits.length === 12 && digits.startsWith("998")
    ? `+998 ${digits.slice(3, 5)} ${digits.slice(5, 8)} ${digits.slice(8, 10)} ${digits.slice(10)}`
    : phone;
};
const named = (item) => (lang === "ru" && item.name_ru) || (lang === "en" && item.name_en) || item.name;
const categoryName = (category) => (category ? (lang === "ru" && category.name_ru) || (lang === "en" && category.name_en) || category.name_uz : "");
const initials = (name) => (name || "?").trim().split(/\s+/).slice(0, 2).map((part) => part[0]).join("").toUpperCase();

function telegramLink(value) {
  const text = (value || "").trim();
  if (!text) return null;
  if (/^https?:\/\/(t\.me|telegram\.me)\//i.test(text)) return text;
  if (/^(t\.me|telegram\.me)\//i.test(text)) return `https://${text}`;
  if (text.startsWith("@")) return `https://t.me/${text.slice(1)}`;
  const digits = text.replace(/[\s()-]/g, "");
  if (/^\+?\d{9,15}$/.test(digits)) return `https://t.me/+${digits.replace(/^\+/, "").replace(/^(\d{9})$/, "998$1")}`;
  if (/^[A-Za-z][A-Za-z0-9_]{4,31}$/.test(text)) return `https://t.me/${text}`;
  return null;
}
const telLink = (phone) => (phone ? `tel:${phone.replace(/[^\d+]/g, "")}` : null);

function openExternal(url) {
  if (tg && can("6.1") && tg.openLink) tg.openLink(url);
  else window.open(url, "_blank", "noopener");
}
function openTelegram(url) {
  if (tg && can("6.1") && tg.openTelegramLink) tg.openTelegramLink(url);
  else window.open(url, "_blank", "noopener");
}
function contactActions(phone, telegram, extra = []) {
  const chat = telegramLink(telegram);
  const buttons = [
    ...extra,
    phone ? el("a", { class: "action", href: telLink(phone) }, [glyph("phone"), t("call")]) : null,
    chat ? el("button", { type: "button", class: "action", onclick: () => openTelegram(chat) }, [glyph("send"), t("write")]) : null,
  ].filter(Boolean);
  return buttons.length ? el("div", { class: "actions" }, buttons) : null;
}

function haptic(kind) {
  const feedback = tg && can("6.1") && tg.HapticFeedback;
  if (!feedback) return;
  if (kind === "select") feedback.selectionChanged();
  else if (kind === "light") feedback.impactOccurred("light");
  else feedback.notificationOccurred(kind);
}
function confirmBox(message) {
  return new Promise((resolve) => {
    if (tg && can("6.2") && tg.showConfirm) tg.showConfirm(message, (ok) => resolve(Boolean(ok)));
    else resolve(window.confirm(message));
  });
}
let toastTimer;
function toast(message) {
  document.querySelector(".toast")?.remove();
  const box = el("div", { class: "toast", role: "status", text: message });
  document.body.append(box);
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => box.remove(), 2200);
}

// ---------- Theme and Telegram's frame ----------

function applyTheme() {
  const dark = tg && tg.colorScheme ? tg.colorScheme === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.scheme = dark ? "dark" : "light";
}
if (tg) {
  tg.ready();
  tg.expand();
  if (can("6.1")) {
    try { tg.setHeaderColor("secondary_bg_color"); tg.setBackgroundColor("secondary_bg_color"); } catch { /* older clients */ }
  }
  if (can("7.7") && tg.disableVerticalSwipes) tg.disableVerticalSwipes(); // long lists scroll instead of closing the app
  tg.onEvent("themeChanged", applyTheme);
}
applyTheme();

let backHandler = null;
function setBack(handler) {
  if (!tg || !can("6.1")) return;
  if (backHandler) tg.BackButton.offClick(backHandler);
  backHandler = handler;
  if (handler) { tg.BackButton.onClick(handler); tg.BackButton.show(); } else tg.BackButton.hide();
}
const nativeBack = () => Boolean(tg && initData && can("6.1"));

// ---------- State ----------

let me = null;
let orders = null;
let notes = [];
let loadedAt = 0;
let groupsCache = { key: null, data: null };
let vehiclesCache = null;
let sellersCache = null;
let ordersFilter = "active";
const DONE = ["COLLECTED", "DELIVERED"];
const GOOD = ["READY_FOR_PICKUP", "ARRIVING"];
const BAD = ["PICKUP_DELAYED", "DELIVERY_FAILED"];
const PICKUP_STEPS = { PREPARING: 1, PICKUP_DELAYED: 1, READY_FOR_PICKUP: 2, COLLECTED: 3 };
const DELIVERY_STEPS = { ORDER_PLACED: 1, PROCESSING: 2, PREPARING_SHIPMENT: 2, READY_FOR_COURIER: 3, DELIVERY_FAILED: 3, PICKED_UP: 4, IN_TRANSIT: 5, ARRIVING: 5, DELIVERED: 6 };
const OPEN_RESERVATIONS = ["REQUESTED", "CONFIRMED", "READY"];

// The basket lives on this phone, like the site's: [{offer_id, product_id, quantity}].
let basket = readJson("megaparts_tg_basket", []).filter((entry) => entry && entry.offer_id && entry.product_id);
const saveBasket = () => { storage.set("megaparts_tg_basket", JSON.stringify(basket)); updateTabCounts(); };
const inBasket = (offerId) => basket.find((entry) => entry.offer_id === offerId);
function addToBasket(offerId, productId) {
  const entry = inBasket(offerId);
  if (entry) entry.quantity = Math.min(entry.quantity + 1, 99);
  else basket.push({ offer_id: offerId, product_id: productId, quantity: 1 });
  saveBasket();
  haptic("success");
  toast(t("added"));
}
function setQuantity(offerId, quantity) {
  if (quantity < 1) basket = basket.filter((entry) => entry.offer_id !== offerId);
  else {
    const entry = inBasket(offerId);
    if (entry) entry.quantity = Math.min(quantity, 99);
  }
  saveBasket();
  haptic("select");
}

// The car the catalog shows parts for: one of the account's cars, or none.
let car = readJson("megaparts_tg_car", null);
const carLabel = (entry) => (entry ? [entry.make, entry.model].filter(Boolean).join(" ") : "");
const sameCar = (a, b) => Boolean(a && b) && a.make === b.make && (a.model || "") === (b.model || "") && (a.vehicle_id || "") === (b.vehicle_id || "");
function setCar(entry) {
  car = entry || null;
  storage.set("megaparts_tg_car", JSON.stringify(car));
  groupsCache = { key: null, data: null };
}
function carParams(params = new URLSearchParams()) {
  if (car) {
    if (car.make) params.set("make", car.make);
    if (car.model) params.set("model", car.model);
    if (car.vehicle_id) params.set("vehicle_id", car.vehicle_id);
  }
  return params;
}

const tone = (status) => (status === "CANCELLED" ? "is-done" : BAD.includes(status) ? "is-bad"
  : DONE.includes(status) ? "is-done" : GOOD.includes(status) ? "is-good" : "");
const pill = (status) => el("span", { class: `pill ${tone(status)}`, text: t("status")[status] || status });
const orderPill = (order) => {
  if (order.status !== "OPEN") return el("span", { class: `pill ${order.status === "COMPLETED" ? "is-good" : "is-done"}`, text: t("orderStatus")[order.status] });
  const ready = order.groups.filter((group) => GOOD.includes(group.status)).length;
  const late = order.groups.some((group) => BAD.includes(group.status));
  return el("span", { class: `pill ${late ? "is-bad" : ready ? "is-good" : ""}`, text: t("orderStatus").OPEN });
};
const liveGroups = (order) => order.groups.filter((group) => group.status !== "CANCELLED");

function sumOf(lines) {
  let sum = 0;
  let currency = null;
  for (const { price, currency: itemCurrency, quantity } of lines) {
    if (price === null || price === undefined) return null;
    if (currency && itemCurrency && itemCurrency !== currency) return null;
    currency = currency || itemCurrency;
    sum += Number(price) * quantity;
  }
  return lines.length ? money(sum, currency) : null;
}
const orderTotal = (order) => sumOf(liveGroups(order).flatMap((group) => group.items.filter((item) => item.status !== "CANCELLED")));
const activeOrders = () => (orders || []).filter((order) => order.status === "OPEN");
const doneOrders = () => (orders || []).filter((order) => order.status !== "OPEN");

// ---------- Navigation: five tabs, each with a stack of pages ----------

const nav = { tab: "home", stack: [] };
const current = (page) => nav.stack[nav.stack.length - 1] === page;

function updateTabs() {
  tabsNav.querySelectorAll(".tab").forEach((node) => {
    if (node.dataset.tab === nav.tab) node.setAttribute("aria-current", "page");
    else node.removeAttribute("aria-current");
  });
}
function renderCurrent({ scroll = 0 } = {}) {
  const page = nav.stack[nav.stack.length - 1];
  setBack(page ? goBack : null);
  if (page) page.render(page);
  else TAB_RENDER[nav.tab]();
  window.scrollTo(0, scroll);
}
function showTab(tab) {
  nav.tab = tab;
  nav.stack = [];
  updateTabs();
  renderCurrent();
}
function openPage(render, extra = {}) {
  const top = nav.stack[nav.stack.length - 1];
  if (top) top.scroll = window.scrollY;
  else nav.tabScroll = window.scrollY;
  nav.stack.push({ render, ...extra });
  renderCurrent();
}
function goBack(steps = 1) {
  haptic("select");
  for (let i = 0; i < (typeof steps === "number" ? steps : 1); i += 1) nav.stack.pop();
  const top = nav.stack[nav.stack.length - 1];
  renderCurrent({ scroll: top ? top.scroll || 0 : nav.tabScroll || 0 });
}
const backLink = () => (nativeBack() || !nav.stack.length ? null
  : el("button", { type: "button", class: "back", text: t("back"), onclick: () => goBack() }));

tabsNav.addEventListener("click", (event) => {
  const tab = event.target.closest(".tab");
  if (!tab) return;
  haptic("select");
  if (tab.dataset.tab === "orders" && nav.tab === "orders" && !nav.stack.length) ordersFilter = "active";
  showTab(tab.dataset.tab);
});
function translateTabs() {
  tabsNav.querySelectorAll("[data-t]").forEach((node) => { node.textContent = t(node.dataset.t); });
}
function updateTabCounts() {
  const set = (tab, count) => {
    const badge = tabsNav.querySelector(`.tab[data-tab="${tab}"] .tab-count`);
    if (!badge) return;
    badge.hidden = !count;
    badge.textContent = count;
  };
  set("orders", activeOrders().length);
  set("basket", basket.reduce((sum, entry) => sum + entry.quantity, 0));
}

// ---------- Frames ----------

function screen(children) {
  const node = el("div", { class: "screen" }, children);
  app.replaceChildren(node);
  return node;
}
const loadingBlock = () => el("div", { class: "loading", "aria-hidden": "true" }, [
  el("div", { class: "skeleton skeleton-hero" }), el("div", { class: "skeleton skeleton-row" }), el("div", { class: "skeleton skeleton-row" }),
]);
const showLoading = () => app.replaceChildren(el("div", { class: "screen" }, [backLink(), loadingBlock()]));

function errorCard(retry) {
  return el("div", { class: "card empty" }, [
    el("strong", { text: t("loadError") }),
    el("button", { type: "button", class: "button", text: t("retry"), onclick: retry }),
  ]);
}
function renderError(retry) {
  tabsNav.hidden = true;
  app.classList.add("is-bare");
  screen(errorCard(() => { app.replaceChildren(loadingBlock()); retry(); }));
}
const emptyCard = (title, sub, action) => el("div", { class: "card empty" }, [el("strong", { text: title }), sub ? el("p", { text: sub }) : null, action]);
const sectionHead = (title, link) => el("div", { class: "section-head" }, [
  el("h2", { class: "section-title", text: title }),
  link ? el("button", { type: "button", class: "section-link", text: link.text, onclick: link.onclick }) : null,
]);
const pageTitle = (title, sub) => el("header", { class: "detail-head" }, [el("h1", { text: title }), sub ? el("div", { class: "detail-meta" }, sub) : null]);

// A page that loads its data once and draws from it after (going back keeps it).
function loadingPage(load, draw) {
  return (page) => {
    if (page.data !== undefined) return draw(page, page.data);
    showLoading();
    load(page).then((data) => {
      page.data = data;
      if (current(page)) draw(page, data);
    }).catch((error) => {
      if (!current(page)) return;
      if (error.status === 404) screen([backLink(), emptyCard(t("notFound"), t("notFoundSub"))]);
      else screen([backLink(), errorCard(() => renderCurrent())]);
    });
  };
}

function renderOutside() {
  tabsNav.hidden = true;
  app.classList.add("is-bare");
  screen(el("div", { class: "welcome" }, [
    el("div", { class: "mark", "aria-hidden": "true", text: "M" }),
    el("h1", { text: t("outsideTitle") }),
    el("p", { class: "welcome-lead", text: t("outsideText") }),
    el("a", { class: "button is-block", href: "/", text: t("openSite") }),
  ]));
}

// ---------- Loading ----------

async function loadOrders() {
  const [list, feed] = await Promise.all([
    api(`/api/v1/orders?session_id=${encodeURIComponent(sessionId)}`),
    api(`/api/v1/notifications?session_id=${encodeURIComponent(sessionId)}`).catch(() => []),
  ]);
  orders = list;
  notes = feed || [];
  loadedAt = Date.now();
  updateTabCounts();
}

async function boot() {
  app.classList.remove("is-bare");
  try {
    me = await api("/api/v1/tg/me");
  } catch (error) {
    if (error.status === 401) return renderOutside();
    return renderError(boot);
  }
  lang = WORDS[me.language] ? me.language : "uz";
  document.documentElement.lang = lang;
  if (!me.linked) return renderWelcome();
  // A car chosen here before must still be one of the account's.
  if (car && !(me.account.garage || []).some((entry) => sameCar(entry, car))) setCar(null);
  try {
    await loadOrders();
  } catch {
    return renderError(boot);
  }
  translateTabs();
  tabsNav.hidden = false;
  updateTabCounts();
  const wanted = new URLSearchParams(location.search).get("order");
  if (wanted) {
    nav.tab = "orders";
    updateTabs();
    openPage(orderPage, { number: wanted });
  } else showTab("home");
}

async function refreshQuietly() {
  if (!me || !me.linked || Date.now() - loadedAt < 15000) return;
  try {
    await loadOrders();
    if (!nav.stack.length && (nav.tab === "home" || nav.tab === "orders")) renderCurrent({ scroll: window.scrollY });
  } catch { /* the old list stays */ }
}
document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshQuietly(); });
if (tg) tg.onEvent("activated", refreshQuietly);

// ---------- Not linked yet: share the phone ----------

function renderWelcome(message = null, waiting = false) {
  tabsNav.hidden = true;
  app.classList.add("is-bare");
  setBack(null);
  const name = me.telegram && me.telegram.first_name;
  const benefit = (iconName, title, sub) => el("li", {}, el("div", { class: "row" }, [
    icon(iconName),
    el("div", { class: "row-main" }, [el("span", { class: "row-title", text: title }), el("span", { class: "row-sub", text: sub })]),
  ]));
  screen(el("div", { class: "welcome" }, [
    el("div", { class: "mark", "aria-hidden": "true", text: "M" }),
    el("div", { class: "section" }, [el("h1", { text: t("welcomeTitle", name) }), el("p", { class: "welcome-lead", text: t("welcomeLead") })]),
    el("ul", { class: "card rows" }, [
      benefit("basket", t("benefitOrders"), t("benefitOrdersSub")),
      benefit("pin", t("benefitSellers"), t("benefitSellersSub")),
      benefit("bell", t("benefitNews"), t("benefitNewsSub")),
    ]),
    waiting ? el("p", { class: "waiting" }, [el("span", { class: "spinner", "aria-hidden": "true" }), t("waitingLink")]) : null,
    message ? el("p", { class: `notice ${message.tone || ""}`, text: message.text }) : null,
    message && message.check ? el("button", { type: "button", class: "button is-soft is-block", text: t("checkAgain"), onclick: () => waitForLink() }) : null,
    el("button", { type: "button", class: "button is-block", disabled: waiting, text: t("shareButton"), onclick: sharePhone }),
    el("p", { class: "foot-note", text: t("sharePrivacy") }),
  ]));
}

function sharePhone() {
  haptic("select");
  if (tg && can("6.9") && tg.requestContact) {
    tg.requestContact((shared) => {
      if (shared) waitForLink();
      else renderWelcome({ text: t("shareDeclined"), tone: "is-warn" });
    });
    return;
  }
  // Older Telegram: the bot asks in the chat with its own button.
  api("/api/v1/tg/ask-contact", { method: "POST" })
    .then(() => renderWelcome({ text: t("askedInChat"), check: true }))
    .catch(() => renderWelcome({ text: t("loadError"), tone: "is-bad" }));
}

// The bot links the phone as soon as Telegram passes it on; the app asks until it has.
async function waitForLink(tries = 20) {
  renderWelcome(null, true);
  for (let attempt = 0; attempt < tries; attempt += 1) {
    await new Promise((resolve) => setTimeout(resolve, attempt ? 1500 : 700));
    try {
      const answer = await api("/api/v1/tg/me");
      if (answer.linked) {
        haptic("success");
        return boot();
      }
    } catch { /* keep asking */ }
  }
  renderWelcome({ text: t("linkSlow"), tone: "is-warn", check: true });
}

// ---------- Search box and car bar (home, catalog, results) ----------

function searchForm(value = "") {
  const input = el("input", { type: "search", name: "q", value, placeholder: t("searchPlaceholder"), "aria-label": t("searchLabel"), enterkeyhint: "search", autocomplete: "off" });
  return el("form", { class: "search", role: "search", onsubmit: (event) => {
    event.preventDefault();
    const query = input.value.trim();
    if (!query) return;
    input.blur();
    const top = nav.stack[nav.stack.length - 1];
    if (top && top.kind === "results" && !top.category) { top.q = query; top.data = undefined; top.offset = 0; renderCurrent(); }
    else openPage(resultsPage, { kind: "results", q: query });
  } }, [glyph("search"), input, el("button", { type: "submit", text: t("searchGo") })]);
}

function carBar() {
  return el("button", { type: "button", class: `car-bar${car ? " is-set" : ""}`, onclick: () => openPage(carChooserPage) }, [
    icon("car", car ? "icon-box is-red" : "icon-box"),
    el("span", { class: "row-main" }, [
      el("span", { class: "row-sub", text: car ? t("carHint") : t("allCars") }),
      el("span", { class: "row-title", text: car ? [carLabel(car), car.generation].filter(Boolean).join(" · ") : t("chooseCar") }),
    ]),
    chevron(),
  ]);
}

// ---------- Home ----------

function orderCard(order) {
  const groups = liveGroups(order);
  const shown = groups.length ? groups : order.groups;
  const done = groups.filter((group) => DONE.includes(group.status) || GOOD.includes(group.status)).length;
  const total = orderTotal(order);
  return el("button", { type: "button", class: "order-card", onclick: () => { haptic("select"); openPage(orderPage, { number: order.number }); } }, [
    el("div", { class: "order-top" }, [
      el("span", { class: "order-number", text: order.number }),
      el("span", { class: "order-date", text: when(order.created_at, false) }),
    ]),
    order.status === "OPEN" && groups.length > 1
      ? el("div", { class: "progress", role: "img", "aria-label": t("ready", done, groups.length) }, el("span", { style: `width:${Math.round((done / groups.length) * 100)}%` }))
      : null,
    el("ul", { class: "order-sellers" }, shown.map((group) => el("li", {}, [el("span", { text: group.supplier_name }), pill(group.status)]))),
    el("div", { class: "order-foot" }, [
      el("span", { text: order.status === "OPEN" && groups.length > 1 ? t("ready", done, groups.length) : t("sellers", order.groups.length) }),
      total ? el("span", { class: "order-total", text: total }) : orderPill(order),
    ]),
  ]);
}

function renderHome() {
  const account = me.account;
  const active = activeOrders();
  const ready = active.reduce((sum, order) => sum + order.groups.filter((group) => GOOD.includes(group.status)).length, 0);
  const photo = me.telegram && me.telegram.photo_url;
  const tile = (iconName, label, onclick) => el("button", { type: "button", class: "tile", onclick: () => { haptic("select"); onclick(); } }, [glyph(iconName), label]);
  const unread = notes.some((note) => !note.read);
  const toOrders = (filter) => () => { ordersFilter = filter; showTab("orders"); };

  screen([
    el("section", { class: "card" }, [
      el("div", { class: "hello" }, [
        el("span", { class: "avatar", "aria-hidden": "true" }, photo ? el("img", { src: photo, alt: "" }) : initials(account.name)),
        el("div", { class: "row-main" }, [
          el("h1", { text: t("hello", account.name) }),
          el("p", { class: "hello-sub" }, [
            el("span", { class: "num", text: phoneText(account.phone) }),
            el("span", { class: account.phone_verified ? "verified" : "unverified", text: account.phone_verified ? `✓ ${t("verified")}` : t("notVerified") }),
          ]),
        ]),
      ]),
      el("div", { class: "stats" }, [
        el("button", { type: "button", class: "stat", onclick: toOrders("active") }, [el("strong", { text: active.length }), el("span", { text: t("statActive") })]),
        el("button", { type: "button", class: "stat", onclick: toOrders("active") }, [el("strong", { text: ready }), el("span", { text: t("statReady") })]),
        el("button", { type: "button", class: "stat", onclick: toOrders("done") }, [el("strong", { text: account.orders }), el("span", { text: t("statAll") })]),
      ]),
    ]),
    searchForm(),
    el("nav", { class: "tiles", "aria-label": t("tabHome") }, [
      tile("grid", t("tabCatalog"), () => showTab("catalog")),
      tile("store", t("tileSellers"), () => openPage(sellersPage)),
      tile("bookmark", t("tileReservations"), () => openPage(reservationsPage)),
      tile("help", t("tileHelp"), () => openPage(helpPage)),
    ]),
    el("section", { class: "section" }, [
      sectionHead(t("activeOrders"), active.length > 3 ? { text: t("seeAll"), onclick: toOrders("active") } : null),
      active.length
        ? el("div", { class: "section" }, active.slice(0, 3).map((order) => orderCard(order)))
        : emptyCard(t("noActive"), t("noActiveSub"), el("button", { type: "button", class: "button is-small", text: t("toCatalog"), onclick: () => showTab("catalog") })),
    ]),
    notes.length ? el("section", { class: "section" }, [
      sectionHead(t("updates")),
      el("ul", { class: "card rows" }, notes.slice(0, 5).map((note) => el("li", {}, el("button", {
        type: "button", class: "row", onclick: () => openPage(orderPage, { number: note.order_number }),
      }, [
        icon(note.method === "DELIVERY" ? "truck" : GOOD.includes(note.status) ? "box" : "bell", `icon-box${!note.read ? " is-red" : ""}`),
        el("span", { class: "row-main" }, [
          el("span", { class: "row-title", text: `${note.order_number} · ${t("status")[note.status] || note.status}` }),
          el("span", { class: "row-sub", text: [note.supplier_name, when(note.created_at)].filter(Boolean).join(" · ") }),
        ]),
        chevron(),
      ])))),
    ]) : null,
  ]);
  if (unread) api("/api/v1/notifications/read", { method: "POST", body: { session_id: sessionId } })
    .then(() => { notes = notes.map((note) => ({ ...note, read: true })); }).catch(() => {});
}

// ---------- Catalog ----------

async function partGroups() {
  const key = carParams().toString();
  if (groupsCache.key !== key) groupsCache = { key, data: await api(`/api/v1/part-groups?${key}`) };
  return groupsCache.data;
}

function renderCatalog() {
  const draw = (groups) => screen([
    searchForm(),
    carBar(),
    el("section", { class: "section" }, [
      sectionHead(t("catalogTitle")),
      el("ul", { class: "card rows" }, groups.filter((group) => group.part_count > 0).map((group) => el("li", {}, el("button", {
        type: "button", class: "row", onclick: () => { haptic("select"); openPage(groupPage, { group }); },
      }, [
        icon("part"),
        el("span", { class: "row-main" }, el("span", { class: "row-title", text: categoryName(group) })),
        el("span", { class: "row-end num", text: t("count", group.part_count) }),
        chevron(),
      ])))),
    ]),
  ]);
  if (groupsCache.data && groupsCache.key === carParams().toString()) return draw(groupsCache.data);
  app.replaceChildren(el("div", { class: "screen" }, [searchForm(), loadingBlock()]));
  partGroups().then((groups) => { if (nav.tab === "catalog" && !nav.stack.length) draw(groups); })
    .catch(() => { if (nav.tab === "catalog" && !nav.stack.length) screen([errorCard(renderCatalog)]); });
}

function groupPage(page) {
  // Counts follow the car: after a change of car the groups are fetched again.
  if (groupsCache.key !== carParams().toString()) {
    showLoading();
    partGroups().then(() => { if (current(page)) groupPage(page); })
      .catch(() => { if (current(page)) screen([backLink(), errorCard(() => renderCurrent())]); });
    return;
  }
  const fresh = (groupsCache.data || []).find((group) => group.id === page.group.id) || page.group;
  const types = fresh.types.filter((type) => type.part_count > 0);
  screen([
    backLink(),
    pageTitle(categoryName(fresh), [el("span", { text: t("found", fresh.part_count) })]),
    carBar(),
    el("ul", { class: "card rows" }, [
      el("li", {}, el("button", { type: "button", class: "row", onclick: () => openPage(resultsPage, { kind: "results", category: fresh.id, title: categoryName(fresh) }) }, [
        el("span", { class: "row-main" }, el("span", { class: "row-title strong", text: t("allInGroup") })),
        el("span", { class: "row-end num", text: t("count", fresh.part_count) }), chevron(),
      ])),
      ...types.map((type) => el("li", {}, el("button", {
        type: "button", class: "row", onclick: () => { haptic("select"); openPage(resultsPage, { kind: "results", category: type.id, title: categoryName(type) }); },
      }, [
        el("span", { class: "row-main" }, el("span", { class: "row-title", text: categoryName(type) })),
        el("span", { class: "row-end num", text: t("count", type.part_count) }), chevron(),
      ]))),
    ]),
  ]);
}

// ---------- Search results ----------

const PAGE_SIZE = 20;

async function loadResults(page, offset) {
  const params = carParams(new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(offset), session_id: sessionId }));
  if (page.q) params.set("q", page.q);
  if (page.category) params.set("category", page.category);
  return api(`/api/v1/search?${params}`);
}

function resultCard(item) {
  const offers = item.offers || item.supplier_offers || [];
  const offer = offers.find((entry) => entry.id === item.offer_id) || offers[0];
  const oem = (item.reference_numbers || [])[0];
  return el("button", { type: "button", class: "result", onclick: () => { haptic("select"); openPage(productPage, { id: item.id, offerId: offer && offer.id }); } }, [
    el("span", { class: "result-main" }, [
      el("span", { class: "result-name", text: named(item) }),
      el("span", { class: "row-sub", text: [item.brand && item.brand.name, item.quality && t("quality")[item.quality], oem && oem.number].filter(Boolean).join(" · ") }),
      offer ? el("span", { class: "row-sub", text: offer.supplier_name }) : null,
    ]),
    el("span", { class: "result-side" }, [
      el("span", { class: "result-price", text: offer ? money(offer.price, offer.currency) : t("noOffers") }),
      offer && inBasket(offer.id) ? el("span", { class: "tag", text: t("inBasket") }) : null,
    ]),
  ]);
}

function resultsPage(page) {
  const draw = () => {
    const data = page.data;
    const items = page.items;
    screen([
      backLink(),
      page.category ? pageTitle(page.title) : searchForm(page.q),
      carBar(),
      data.corrected_query ? el("p", { class: "notice", text: t("corrected", data.corrected_query) }) : null,
      items.length
        ? el("section", { class: "section" }, [
          sectionHead(t("found", data.total)),
          el("div", { class: "card results" }, items.map(resultCard)),
          items.length < data.total ? el("button", { type: "button", class: "button is-soft is-block", text: t("showMore"), onclick: async (event) => {
            event.currentTarget.disabled = true;
            try {
              const more = await loadResults(page, items.length);
              page.items = items.concat(more.items);
              const top = window.scrollY;
              if (current(page)) { draw(); window.scrollTo(0, top); }
            } catch { toast(t("loadError")); }
          } }) : null,
        ])
        : emptyCard(t("nothingFound"), t("nothingFoundSub"), car ? el("button", {
          type: "button", class: "button is-small", text: t("searchAllCars"),
          onclick: () => { setCar(null); page.data = undefined; renderCurrent(); },
        }) : null),
    ]);
  };
  if (page.data !== undefined) return draw();
  showLoading();
  loadResults(page, 0).then((data) => {
    page.data = data;
    page.items = data.items;
    if (current(page)) draw();
  }).catch(() => { if (current(page)) screen([backLink(), errorCard(() => renderCurrent())]); });
}

// ---------- One part ----------

function fitLine(product) {
  if (product.universal) return el("p", { class: "fit is-good" }, [glyph("check"), t("universal")]);
  if (!car) return null;
  const fits = product.vehicle_fitments.some(({ vehicle }) => (car.vehicle_id ? vehicle.id === car.vehicle_id
    : vehicle.make === car.make && (!car.model || vehicle.model === car.model)));
  const label = carLabel(car);
  return fits ? el("p", { class: "fit is-good" }, [glyph("check"), t("fitsYourCar", label)])
    : el("p", { class: "fit is-warn", text: t("fitUnknown", label) });
}

function offerRow(product, offer, highlighted) {
  const entry = inBasket(offer.id);
  const supplier = offer.supplier || {};
  const stock = offer.lead_time_days ? t("leadDays", offer.lead_time_days)
    : offer.stock_qty ? t("stockQty", offer.stock_qty) : offer.lead_time_days === 0 ? t("inStock") : null;
  const facts = [
    [supplier.city, supplier.verified ? `✓ ${t("verifiedSeller")}` : null].filter(Boolean).join(" · "),
    [stock, offer.warranty_months ? t("warranty", offer.warranty_months) : null].filter(Boolean).join(" · "),
  ].filter(Boolean);
  const control = entry
    ? stepper(entry.quantity, (quantity) => { setQuantity(offer.id, quantity); renderCurrent({ scroll: window.scrollY }); })
    : el("button", { type: "button", class: "button is-small", onclick: () => { addToBasket(offer.id, product.id); renderCurrent({ scroll: window.scrollY }); } }, [glyph("plus"), t("addToBasket")]);
  return el("li", { class: `offer${highlighted ? " is-highlighted" : ""}` }, [
    el("div", { class: "offer-top" }, [
      el("div", { class: "row-main" }, [
        el("span", { class: "row-title", text: offer.supplier_name }),
        ...facts.map((fact) => el("span", { class: "row-sub", text: fact })),
        ["STALE", "OUTDATED"].includes(offer.freshness_status) ? el("span", { class: "row-sub warn-text", text: t("stale") }) : null,
      ]),
      el("div", { class: "offer-price" }, [
        el("strong", { class: "num", text: money(offer.price, offer.currency) }),
        offer.discount_percent ? el("span", { class: "tag is-red", text: `−${offer.discount_percent}%` }) : null,
      ]),
    ]),
    el("div", { class: "offer-actions" }, [contactActions(supplier.phone, supplier.telegram), control]),
  ]);
}

function stepper(quantity, onChange) {
  return el("div", { class: "stepper", role: "group", "aria-label": t("quantity") }, [
    el("button", { type: "button", "aria-label": t("decrease"), onclick: () => onChange(quantity - 1) }, glyph(quantity > 1 ? "minus" : "close")),
    el("span", { class: "num", "aria-live": "polite", text: quantity }),
    el("button", { type: "button", "aria-label": t("increase"), disabled: quantity >= 99, onclick: () => onChange(quantity + 1) }, glyph("plus")),
  ]);
}

function fitsSection(product, expanded, expand) {
  const byMake = new Map();
  for (const { vehicle } of product.vehicle_fitments) {
    const make = vehicle.make || "—";
    if (!byMake.has(make)) byMake.set(make, new Set());
    byMake.get(make).add([vehicle.model, vehicle.generation && vehicle.generation.replace(/\s*[—·]\s*$/, "")].filter(Boolean).join(" "));
  }
  if (!byMake.size) return null;
  const makes = [...byMake.entries()];
  const shown = expanded ? makes : makes.slice(0, 3);
  return el("section", { class: "section" }, [
    sectionHead(t("fits"), makes.length > 3 && !expanded ? { text: t("showAllFits"), onclick: expand } : null),
    el("div", { class: "card card-pad fits" }, shown.map(([make, models]) => el("p", {}, [
      el("strong", { text: `${make}: ` }),
      [...models].slice(0, expanded ? 999 : 8).join(", ") + (!expanded && models.size > 8 ? "…" : ""),
    ]))),
  ]);
}

function relatedList(title, items) {
  if (!items || !items.length) return null;
  return el("section", { class: "section" }, [
    sectionHead(title),
    el("ul", { class: "card rows" }, items.slice(0, 6).map((item) => el("li", {}, el("button", {
      type: "button", class: "row", onclick: () => openPage(productPage, { id: item.id }),
    }, [
      el("span", { class: "row-main" }, [
        el("span", { class: "row-title", text: named(item) }),
        el("span", { class: "row-sub", text: [item.brand && item.brand.name, item.quality && t("quality")[item.quality], item.offer_count ? t("offersCount", item.offer_count) : null].filter(Boolean).join(" · ") }),
      ]),
      item.lowest_price !== null && item.lowest_price !== undefined ? el("span", { class: "row-end num", text: t("fromPrice", money(item.lowest_price, item.currency)) }) : null,
      chevron(),
    ])))),
  ]);
}

const productPage = loadingPage(
  (page) => api(`/api/v1/products/${encodeURIComponent(page.id)}?${carParams()}`),
  (page, product) => {
    const offers = product.offers || product.supplier_offers || [];
    const numbers = [...product.reference_numbers].sort((a, b) => Number(b.verified) - Number(a.verified));
    screen([
      backLink(),
      el("header", { class: "detail-head" }, [
        el("h1", { class: "product-title", text: named(product) }),
        el("div", { class: "detail-meta" }, [
          product.brand ? el("span", { class: "strong", text: product.brand.name }) : null,
          product.quality ? el("span", { text: t("quality")[product.quality] }) : null,
          product.category ? el("span", { text: categoryName(product.category) }) : null,
        ]),
        fitLine(product),
      ]),
      el("section", { class: "section" }, [
        sectionHead(t("offers")),
        offers.length
          ? el("ul", { class: "card offers" }, offers.map((offer) => offerRow(product, offer, offer.id === page.offerId && offers.length > 1)))
          : emptyCard(t("noOffers"), t("noOffersSub")),
      ]),
      numbers.length ? el("section", { class: "section" }, [
        sectionHead(t("oemNumbers")),
        el("div", { class: "card card-pad chips" }, numbers.slice(0, 12).map((ref) => el("button", {
          type: "button", class: `chip num${ref.verified ? " is-verified" : ""}`, title: ref.brand || ref.type,
          onclick: () => {
            navigator.clipboard?.writeText(ref.number).then(() => { haptic("light"); toast(t("copied")); }).catch(() => {});
          },
        }, [ref.brand ? `${ref.brand} ` : "", ref.number]))),
      ]) : null,
      fitsSection(product, page.allFits, () => { page.allFits = true; renderCurrent({ scroll: window.scrollY }); }),
      relatedList(t("alternatives"), product.alternatives),
      relatedList(t("completeJob"), product.complete_the_job),
    ]);
  },
);

// ---------- Choosing the car ----------

function carChooserPage() {
  const garage = me.account.garage || [];
  const choose = (entry) => {
    haptic("select");
    setCar(entry);
    nav.stack.pop();
    const top = nav.stack[nav.stack.length - 1];
    if (top) top.data = undefined;
    renderCurrent();
  };
  screen([
    backLink(),
    pageTitle(t("chooseCar")),
    el("ul", { class: "card rows" }, [
      el("li", {}, el("button", { type: "button", class: "row", onclick: () => choose(null) }, [
        icon("globe"), el("span", { class: "row-main" }, el("span", { class: "row-title", text: t("allCars") })),
        !car ? glyph("check") : null,
      ])),
      ...garage.map((entry) => el("li", {}, el("button", { type: "button", class: "row", onclick: () => choose(entry) }, [
        icon("car"),
        el("span", { class: "row-main" }, [
          el("span", { class: "row-title", text: carLabel(entry) }),
          entry.generation ? el("span", { class: "row-sub", text: entry.generation }) : null,
        ]),
        sameCar(entry, car) ? glyph("check") : null,
      ]))),
    ]),
    garage.length < 10 ? el("button", { type: "button", class: "button is-soft is-block", onclick: () => openPage(makePage, { choosing: true }) }, [glyph("plus"), t("addCar")])
      : el("p", { class: "foot-note", text: t("garageFull") }),
  ]);
}

async function vehicles() {
  if (!vehiclesCache) vehiclesCache = await api("/api/v1/vehicles");
  return vehiclesCache;
}

function pickList(title, options) {
  return [
    backLink(),
    pageTitle(title),
    el("ul", { class: "card rows" }, options.map(({ label, sub, count, onclick }) => el("li", {}, el("button", { type: "button", class: "row", onclick }, [
      el("span", { class: "row-main" }, [el("span", { class: "row-title", text: label }), sub ? el("span", { class: "row-sub", text: sub }) : null]),
      count ? el("span", { class: "row-end num", text: t("count", count) }) : null,
      chevron(),
    ])))),
  ];
}

const makePage = loadingPage(() => vehicles(), (page, list) => {
  const makes = new Map();
  for (const vehicle of list) makes.set(vehicle.make, (makes.get(vehicle.make) || 0) + vehicle.part_count);
  screen(pickList(t("chooseMake"), [...makes.entries()].sort((a, b) => b[1] - a[1]).map(([make]) => ({
    label: make, onclick: () => openPage(modelPage, { make, choosing: page.choosing }),
  }))));
});

const modelPage = loadingPage(() => vehicles(), (page, list) => {
  const models = new Map();
  for (const vehicle of list.filter((entry) => entry.make === page.make)) models.set(vehicle.model, (models.get(vehicle.model) || 0) + vehicle.part_count);
  screen(pickList(`${page.make} · ${t("chooseModel")}`, [...models.entries()].sort((a, b) => a[0].localeCompare(b[0])).map(([model, count]) => ({
    label: model, count, onclick: () => openPage(generationPage, { make: page.make, model, choosing: page.choosing }),
  }))));
});

const generationPage = loadingPage(() => vehicles(), (page, list) => {
  const options = list.filter((entry) => entry.make === page.make && entry.model === page.model);
  const save = (entry) => saveCar(entry, page.choosing ? 4 : 3);
  screen(pickList(`${page.make} ${page.model}`, [
    { label: t("allGenerations"), onclick: () => save({ make: page.make, model: page.model }) },
    ...options.filter((entry) => entry.generation).map((entry) => ({
      label: entry.generation, count: entry.part_count,
      onclick: () => save({ make: page.make, model: page.model, vehicle_id: entry.id, generation: entry.generation }),
    })),
  ]));
});

// A new car goes to the account (every device sees it) and becomes the chosen one.
async function saveCar(entry, popCount) {
  const garage = me.account.garage || [];
  const known = garage.find((existing) => sameCar(existing, entry));
  try {
    if (!known) me.account = await api("/api/v1/account/preferences", { method: "PUT", body: { garage: [entry, ...garage].slice(0, 10) } });
    setCar(known || entry);
    haptic("success");
    toast(t("carSaved"));
    for (let i = 0; i < popCount; i += 1) nav.stack.pop();
    const top = nav.stack[nav.stack.length - 1];
    if (top) top.data = undefined;
    renderCurrent();
  } catch {
    toast(t("saveFailed"));
  }
}

// ---------- Basket and checkout ----------

async function basketOffers() {
  if (!basket.length) return new Map();
  const list = await api(`/api/v1/offers?ids=${basket.map((entry) => entry.offer_id).join(",")}`);
  return new Map(list.map((entry) => [entry.offer.id, entry]));
}

function renderBasket() {
  if (!basket.length) {
    return screen([emptyCard(t("basketEmpty"), t("basketEmptySub"), el("button", { type: "button", class: "button is-small", text: t("toCatalog"), onclick: () => showTab("catalog") }))]);
  }
  app.replaceChildren(loadingBlock());
  basketOffers().then((offers) => {
    if (nav.tab !== "basket" || nav.stack.length) return;
    const missing = basket.filter((entry) => !offers.has(entry.offer_id));
    if (missing.length) {
      basket = basket.filter((entry) => offers.has(entry.offer_id));
      saveBasket();
    }
    if (!basket.length) return renderBasket();
    const bySeller = new Map();
    for (const entry of basket) {
      const { offer } = offers.get(entry.offer_id);
      if (!bySeller.has(offer.supplier_id)) bySeller.set(offer.supplier_id, { name: offer.supplier_name, lines: [] });
      bySeller.get(offer.supplier_id).lines.push({ entry, info: offers.get(entry.offer_id) });
    }
    const total = sumOf(basket.map((entry) => ({ ...offers.get(entry.offer_id).offer, quantity: entry.quantity })));
    screen([
      missing.length ? el("p", { class: "notice is-warn", text: t("gone") }) : null,
      ...[...bySeller.values()].map((seller) => el("section", { class: "section" }, [
        sectionHead(seller.name),
        el("ul", { class: "card rows" }, seller.lines.map(({ entry, info }) => el("li", {}, el("div", { class: "row basket-line" }, [
          el("button", { type: "button", class: "row-main link-like", onclick: () => openPage(productPage, { id: info.product_id, offerId: entry.offer_id }) }, [
            el("span", { class: "row-title", text: named(info) }),
            el("span", { class: "row-sub", text: [info.brand && info.brand.name, info.reference_numbers[0]].filter(Boolean).join(" · ") }),
            el("span", { class: "row-sub num", text: info.offer.price === null ? t("priceAsk") : `${money(info.offer.price, info.offer.currency)} × ${entry.quantity}` }),
          ]),
          stepper(entry.quantity, (quantity) => { setQuantity(entry.offer_id, quantity); renderBasket(); }),
        ])))),
      ])),
      el("div", { class: "sticky-bar" }, [
        el("div", { class: "row-main" }, [el("span", { class: "row-sub", text: t("total") }), el("strong", { class: "num", text: total || t("priceAsk") })]),
        el("button", { type: "button", class: "button", text: t("checkout"), onclick: () => { haptic("select"); openPage(checkoutPage, { offers }); } }),
      ]),
    ]);
  }).catch(() => { if (nav.tab === "basket" && !nav.stack.length) screen([errorCard(renderBasket)]); });
}

function field(label, input, id) {
  input.id = input.id || id;
  return el("div", { class: "field" }, [el("label", { for: input.id, text: label }), input]);
}
const textInput = (value, attrs = {}) => el("input", { type: "text", value: value || "", ...attrs });

function addressFields(draft, regions) {
  const region = el("select", { onchange: (event) => { draft.region = event.target.value; } }, [
    el("option", { value: "", text: "—" }),
    ...regions.map((name) => el("option", { value: name, text: name, selected: draft.region === name })),
  ]);
  const bind = (key, attrs = {}) => textInput(draft[key], { ...attrs, oninput: (event) => { draft[key] = event.target.value; } });
  return el("div", { class: "form-grid" }, [
    field(t("region"), region, "f-region"),
    field(t("district"), bind("district", { autocomplete: "address-level2" }), "f-district"),
    field(t("street"), bind("street", { autocomplete: "address-line1" }), "f-street"),
    el("div", { class: "field-pair" }, [
      field(t("building"), bind("building"), "f-building"),
      field(t("apartment"), bind("apartment"), "f-apartment"),
    ]),
    field(t("courierNote"), bind("courier_note"), "f-courier"),
  ]);
}

function dayPicker(days, draft, onChange) {
  const day = days.find((entry) => entry.date === draft.date);
  return el("div", { class: "form-grid" }, [
    el("div", { class: "field" }, [
      el("span", { class: "field-label", text: t("day") }),
      el("div", { class: "day-chips", role: "group", "aria-label": t("day") }, days.slice(0, 14).map((entry) => {
        const [top, date] = dayChip(entry.date);
        return el("button", {
          type: "button", class: "day-chip", "aria-pressed": String(draft.date === entry.date),
          onclick: () => { draft.date = entry.date; draft.slot = entry.slots[0] ? entry.slots[0].id : null; haptic("select"); onChange(); },
        }, [el("span", { text: top }), el("strong", { class: "num", text: date })]);
      })),
    ]),
    day && day.slots.length ? el("div", { class: "field" }, [
      el("span", { class: "field-label", text: t("slot") }),
      el("div", { class: "slot-chips", role: "group", "aria-label": t("slot") }, day.slots.map((slot) => el("button", {
        type: "button", class: "chip", "aria-pressed": String(draft.slot === slot.id),
        onclick: () => { draft.slot = slot.id; haptic("select"); onChange(); },
      }, slot.label))),
    ]) : null,
  ]);
}

const ADDRESS_KEYS = ["region", "district", "street", "building", "apartment", "details", "courier_note"];
const cleanAddress = (draft) => Object.fromEntries(ADDRESS_KEYS.map((key) => [key, (draft[key] || "").trim() || null]));
const addressComplete = (draft) => ["region", "district", "street", "building"].every((key) => (draft[key] || "").trim().length >= (key === "building" ? 1 : 2));
const addressText = (address) => [[address.street, address.building, address.apartment].filter(Boolean).join(", "), [address.district, address.region].filter(Boolean).join(", ")];

const ORDER_ERRORS = { date_unavailable: "errDateGone", slot_unavailable: "errDateGone", date_required: "errDate", delivery_off: "errDeliveryOff", address_required: "errAddress" };

const checkoutPage = loadingPage(
  () => api(`/api/v1/delivery/options?offers=${basket.map((entry) => entry.offer_id).join(",")}`),
  (page, options) => {
    const account = me.account;
    const saved = account.addresses || [];
    const draft = page.draft || (page.draft = {
      name: account.name, phone: phoneText(account.phone), method: "PICKUP", places: {},
      addressId: saved.length ? saved[0].id : "new", address: { region: "" }, saveAddress: true,
      date: options.days[0] ? options.days[0].date : null, slot: options.days[0] && options.days[0].slots[0] ? options.days[0].slots[0].id : null,
      note: "",
    });
    const redraw = () => { const top = window.scrollY; renderCurrent({ scroll: top }); };
    const lines = basket.filter((entry) => page.offers.has(entry.offer_id));
    const total = sumOf(lines.map((entry) => ({ ...page.offers.get(entry.offer_id).offer, quantity: entry.quantity })));
    const delivery = draft.method === "DELIVERY";
    const bind = (key, attrs = {}) => textInput(draft[key], { ...attrs, oninput: (event) => { draft[key] = event.target.value; } });

    const methodSwitch = el("div", { class: "segmented", role: "group", "aria-label": t("howToGet") }, ["PICKUP", "DELIVERY"].map((method) => el("button", {
      type: "button", "aria-pressed": String(draft.method === method), disabled: method === "DELIVERY" && !options.delivery_available,
      onclick: () => { draft.method = method; haptic("select"); redraw(); },
    }, t("method")[method])));

    const pickupBlock = el("div", { class: "section" }, options.sellers.map((seller) => {
      const chosen = draft.places[seller.supplier_id] || (seller.locations[0] && seller.locations[0].id);
      return el("div", { class: "card card-pad place-pick" }, [
        el("strong", { text: seller.supplier_name }),
        seller.locations.length > 1
          ? el("div", { class: "choice-list" }, seller.locations.map((location) => el("button", {
            type: "button", class: "choice", "aria-pressed": String(chosen === location.id),
            onclick: () => { draft.places[seller.supplier_id] = location.id; haptic("select"); redraw(); },
          }, [el("span", { class: "row-title", text: location.name }), el("span", { class: "row-sub", text: [location.address, location.work_hours].filter(Boolean).join(" · ") })])))
          : seller.locations[0] ? el("span", { class: "row-sub", text: [seller.locations[0].address, seller.locations[0].city, seller.locations[0].work_hours].filter(Boolean).join(" · ") }) : null,
      ]);
    }));

    const addressBlock = el("div", { class: "section" }, [
      sectionHead(t("address")),
      saved.length ? el("div", { class: "choice-list" }, [
        ...saved.map((address) => el("button", {
          type: "button", class: "choice", "aria-pressed": String(draft.addressId === address.id),
          onclick: () => { draft.addressId = address.id; haptic("select"); redraw(); },
        }, addressText(address).map((line, index) => el("span", { class: index ? "row-sub" : "row-title", text: line })))),
        el("button", { type: "button", class: "choice", "aria-pressed": String(draft.addressId === "new"), onclick: () => { draft.addressId = "new"; redraw(); } },
          el("span", { class: "row-title", text: `+ ${t("newAddress")}` })),
      ]) : null,
      draft.addressId === "new" ? el("div", { class: "card card-pad" }, [
        addressFields(draft.address, options.regions),
        el("label", { class: "check" }, [
          el("input", { type: "checkbox", checked: draft.saveAddress, onchange: (event) => { draft.saveAddress = event.target.checked; } }),
          t("saveAddress"),
        ]),
      ]) : null,
      sectionHead(t("deliveryDay")),
      options.days.length ? el("div", { class: "card card-pad" }, dayPicker(options.days, draft, redraw)) : el("p", { class: "notice is-warn", text: t("errDeliveryOff") }),
    ]);

    const problem = el("p", { class: "notice is-bad", role: "alert", hidden: true });
    const submit = el("button", { type: "submit", class: "button is-block", text: t("confirmOrder") });
    const form = el("form", { class: "screen-form", novalidate: true, onsubmit: async (event) => {
      event.preventDefault();
      const fail = (key) => { problem.textContent = t(key); problem.hidden = false; problem.scrollIntoView({ block: "center", behavior: "smooth" }); haptic("error"); };
      if ((draft.name || "").trim().length < 2) return fail("errName");
      if ((draft.phone || "").replace(/\D/g, "").length < 7) return fail("errPhone");
      let address = null;
      if (delivery) {
        address = draft.addressId === "new" ? cleanAddress(draft.address) : cleanAddress(saved.find((entry) => entry.id === draft.addressId) || {});
        if (!addressComplete(address)) return fail("errAddress");
        if (!draft.date) return fail("errDate");
      }
      problem.hidden = true;
      submit.disabled = true;
      submit.textContent = t("sending");
      const sellerIds = options.sellers.map((seller) => seller.supplier_id);
      try {
        const result = await api("/api/v1/reservations/basket", { method: "POST", body: {
          session_id: sessionId,
          items: lines.map((entry) => ({ product_id: entry.product_id, supplier_offer_id: entry.offer_id, quantity: entry.quantity })),
          phone: draft.phone.trim(),
          vehicle_id: car && car.vehicle_id ? car.vehicle_id : null,
          vehicle_label: car ? carLabel(car) : null,
          note: draft.note.trim() || null,
          fulfillment: {
            method: draft.method, customer_name: draft.name.trim(), phone: draft.phone.trim(),
            seller_methods: Object.fromEntries(sellerIds.map((id) => [id, draft.method])),
            pickup_locations: delivery ? {} : Object.fromEntries(Object.entries(draft.places).filter(([, value]) => value)),
            address, preferred_date: delivery ? draft.date : null, time_slot_id: delivery ? draft.slot : null,
          },
        } });
        basket = basket.filter((entry) => !lines.includes(entry));
        saveBasket();
        if (delivery && draft.addressId === "new" && draft.saveAddress) {
          api("/api/v1/account/addresses", { method: "POST", body: address }).then((account) => { me.account = account; }).catch(() => {});
        }
        haptic("success");
        toast(t("orderPlaced"));
        loadedAt = 0;
        await loadOrders().catch(() => {});
        me.account.orders += 1;
        nav.tab = "orders";
        nav.stack = [];
        updateTabs();
        openPage(orderPage, { number: result.order_number });
      } catch (error) {
        submit.disabled = false;
        submit.textContent = t("confirmOrder");
        if (error.code === "date_unavailable") { page.data = undefined; }
        fail(ORDER_ERRORS[error.code] || (error.status === 404 ? "errOfferGone" : "errGeneric"));
      }
    } }, [
      el("section", { class: "section" }, [
        sectionHead(t("contact")),
        el("div", { class: "card card-pad form-grid" }, [
          field(t("name"), bind("name", { autocomplete: "name" }), "f-name"),
          field(t("phone"), bind("phone", { type: "tel", inputmode: "tel", autocomplete: "tel" }), "f-phone"),
        ]),
      ]),
      el("section", { class: "section" }, [
        sectionHead(t("howToGet")),
        methodSwitch,
        !options.delivery_available ? el("p", { class: "foot-note", text: t("deliveryOff") }) : null,
      ]),
      delivery ? addressBlock : el("section", { class: "section" }, [sectionHead(t("pickupPlace")), pickupBlock]),
      el("section", { class: "section" }, [
        el("div", { class: "card card-pad" }, field(t("note"), el("textarea", { rows: "2", placeholder: t("notePlaceholder"), oninput: (event) => { draft.note = event.target.value; } }, draft.note), "f-note")),
      ]),
      el("div", { class: "card card-pad summary" }, [
        el("div", { class: "summary-line" }, [el("span", { text: t("items", lines.reduce((sum, entry) => sum + entry.quantity, 0)) }), el("span", { class: "num", text: total || t("priceAsk") })]),
        delivery ? el("div", { class: "summary-line" }, [el("span", { text: t("feeLine") }), el("span", { class: "num", text: options.fee === null || options.fee === undefined ? t("feeLater") : Number(options.fee) > 0 ? money(options.fee, options.currency) : t("freeDelivery") })]) : null,
      ]),
      problem,
      submit,
    ]);
    screen([backLink(), pageTitle(t("checkoutTitle")), form]);
  },
);

// ---------- Orders ----------

function renderOrders() {
  const list = ordersFilter === "done" ? doneOrders() : activeOrders();
  const segment = (key, label, count) => el("button", {
    type: "button", "aria-pressed": String(ordersFilter === key),
    onclick: () => { haptic("select"); ordersFilter = key; renderOrders(); },
  }, `${label}${count ? ` · ${count}` : ""}`);
  screen([
    el("div", { class: "segmented", role: "group", "aria-label": t("tabOrders") }, [
      segment("active", t("segActive"), activeOrders().length),
      segment("done", t("segDone"), doneOrders().length),
    ]),
    list.length
      ? el("div", { class: "section" }, list.map((order) => orderCard(order)))
      : ordersFilter === "done" ? emptyCard(t("noDone"), t("noDoneSub"))
        : emptyCard(t("noActive"), t("noActiveSub"), el("button", { type: "button", class: "button is-small", text: t("toCatalog"), onclick: () => showTab("catalog") })),
  ]);
}

function stepsBar(group) {
  const steps = group.method === "PICKUP" ? PICKUP_STEPS : DELIVERY_STEPS;
  const count = group.method === "PICKUP" ? 3 : 6;
  if (group.status === "CANCELLED") return null;
  const reached = steps[group.status] || 0;
  return el("div", { class: `steps${BAD.includes(group.status) ? " is-bad" : ""}`, "aria-hidden": "true" },
    Array.from({ length: count }, (_, index) => el("span", { class: index < reached ? "is-on" : "" })));
}

function placeBlock(group) {
  const place = group.location;
  if (!place) return null;
  const where = [place.address, place.district, place.city].filter(Boolean);
  return el("div", { class: "place" }, [
    el("strong", { text: place.name }),
    where.length ? el("span", { text: where.join(", ") }) : null,
    place.work_hours ? el("span", { text: `${t("hours")}: ${place.work_hours}` }) : null,
    place.instructions ? el("span", { text: place.instructions }) : null,
  ]);
}

function deliveryBlock(group) {
  const delivery = group.delivery;
  const lines = [];
  const day = (delivery && delivery.confirmed_date) || group.preferred_date;
  const slot = (delivery && delivery.confirmed_slot) || group.time_slot_label;
  if (day) lines.push(el("span", { text: `${t("deliveryDay")}: ${dayText(day)}${slot ? `, ${slot}` : ""}` }));
  if (delivery && delivery.tracking_number) lines.push(el("span", { class: "num", text: `${t("tracking")}: ${delivery.tracking_number}` }));
  if (delivery && delivery.fee !== null && delivery.fee !== undefined) lines.push(el("span", { text: `${t("fee")}: ${money(delivery.fee, delivery.currency)}` }));
  if (delivery && !delivery.booked && !DONE.includes(group.status) && group.status !== "CANCELLED") lines.push(el("span", { text: t("waitingCourier") }));
  return lines.length ? el("div", { class: "place" }, lines) : null;
}

function sellerCard(page, order, group) {
  const open = !DONE.includes(group.status) && group.status !== "CANCELLED";
  const directions = open && group.method === "PICKUP" && group.location && group.location.directions_url;
  const actions = contactActions((group.location && group.location.phone) || group.supplier_phone, group.supplier_telegram,
    directions ? [el("button", { type: "button", class: "action", onclick: () => openExternal(directions) }, [glyph("pin"), t("directions")])] : []);
  return el("article", { class: "seller-card" }, [
    el("div", { class: "seller-head" }, [
      el("div", { class: "row-main" }, [
        el("h2", { class: "seller-name", text: group.supplier_name }),
        el("span", { class: "seller-method", text: `${t("method")[group.method]} · ${t("items", group.items.length)}` }),
      ]),
      pill(group.status),
    ]),
    stepsBar(group),
    el("ul", { class: "items" }, group.items.map((item) => el("li", { class: item.status === "CANCELLED" ? "is-cancelled" : "" }, [
      el("button", { type: "button", class: "item-name link-like", onclick: () => openPage(productPage, { id: item.product_id }) }, [named(item), el("span", { class: "item-qty", text: ` × ${item.quantity}` })]),
      el("span", { class: "item-sum", text: item.price === null || item.price === undefined ? t("priceAsk") : money(Number(item.price) * item.quantity, item.currency) }),
    ]))),
    group.method === "PICKUP" ? placeBlock(group) : deliveryBlock(group),
    actions ? el("div", { class: "seller-actions" }, actions) : null,
    group.can_cancel ? el("div", { class: "cancel-line" }, el("button", {
      type: "button", class: "button is-danger is-small", text: t("cancelPart"),
      onclick: () => cancelGroup(page, order, group),
    })) : null,
    group.history.length ? el("details", { class: "history" }, [
      el("summary", { text: t("history") }),
      el("ol", {}, [...group.history].reverse().map((event) => el("li", {}, el("div", {}, [
        el("div", { text: t("status")[event.status] || event.status }),
        el("time", { datetime: event.at, text: `${when(event.at)} · ${t("actor")[event.actor] || event.actor}` }),
        event.note ? el("div", {}, el("small", { text: event.note })) : null,
      ])))),
    ]) : null,
  ]);
}

async function cancelGroup(page, order, group) {
  if (!(await confirmBox(t("cancelConfirm", group.supplier_name)))) return;
  try {
    page.data = await api(`/api/v1/orders/${encodeURIComponent(order.number)}/cancel`, {
      method: "POST", body: { session_id: sessionId, group_id: group.id },
    });
    haptic("success");
    toast(t("cancelDone"));
    loadedAt = 0;
    loadOrders().catch(() => {});
    if (current(page)) renderCurrent({ scroll: window.scrollY });
  } catch {
    haptic("error");
    toast(t("cancelFailed"));
  }
}

const orderPage = loadingPage(
  (page) => api(`/api/v1/orders/${encodeURIComponent(page.number)}?session_id=${encodeURIComponent(sessionId)}`),
  (page, order) => {
    const total = orderTotal(order);
    const pickups = order.groups.filter((group) => group.method === "PICKUP" && !DONE.includes(group.status) && group.status !== "CANCELLED");
    const live = liveGroups(order);
    const address = order.address;
    screen([
      backLink(),
      el("header", { class: "detail-head" }, [
        el("h1", { class: "num", text: order.number }),
        el("div", { class: "detail-meta" }, [
          orderPill(order),
          el("span", { class: "num", text: when(order.created_at) }),
          order.status === "OPEN" && live.length > 1 ? el("span", { text: t("ready", order.groups_done + order.groups_ready, live.length) }) : null,
          total ? el("span", { class: "order-total", text: `${t("total")}: ${total}` }) : null,
        ]),
      ]),
      pickups.length > 1 ? el("ul", { class: "card rows" }, el("li", {}, el("button", {
        type: "button", class: "row", onclick: () => openRoute(order.number),
      }, [icon("route", "icon-box is-red"), el("span", { class: "row-main" }, [
        el("span", { class: "row-title", text: t("route") }), el("span", { class: "row-sub", text: t("routeSub", pickups.length) }),
      ]), chevron()]))) : null,
      address ? el("section", { class: "section" }, [
        sectionHead(t("deliveryAddress")),
        el("div", { class: "card card-pad address-card" }, [
          ...addressText(address).map((line, index) => el("span", { class: index ? "row-sub" : "", text: line })),
          address.courier_note ? el("span", { class: "row-sub", text: address.courier_note }) : null,
          order.can_change_address ? el("button", { type: "button", class: "text-button", text: t("changeDelivery"), onclick: () => openPage(changeDeliveryPage, { order }) }) : null,
        ]),
      ]) : null,
      ...order.groups.map((group) => sellerCard(page, order, group)),
    ]);
  },
);

async function openRoute(number) {
  haptic("select");
  const where = await new Promise((resolve) => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition((position) => resolve(position.coords), () => resolve(null), { timeout: 6000, maximumAge: 300000 });
  });
  const params = new URLSearchParams({ session_id: sessionId });
  if (where) { params.set("lat", where.latitude.toFixed(5)); params.set("lng", where.longitude.toFixed(5)); }
  try {
    const route = await api(`/api/v1/orders/${encodeURIComponent(number)}/route?${params}`);
    if (route.google_maps_url) openExternal(route.google_maps_url);
  } catch {
    toast(t("loadError"));
  }
}

// The buyer moves the delivery (address or day) until a courier has the parts.
const changeDeliveryPage = loadingPage(
  () => api("/api/v1/delivery/options"),
  (page, options) => {
    const order = page.order;
    const group = order.groups.find((entry) => entry.method === "DELIVERY" && entry.status !== "CANCELLED");
    const draft = page.draft || (page.draft = {
      address: { ...order.address }, date: group && group.preferred_date, slot: null,
    });
    const redraw = () => renderCurrent({ scroll: window.scrollY });
    const problem = el("p", { class: "notice is-bad", role: "alert", hidden: true });
    const submit = el("button", { type: "submit", class: "button is-block", text: t("save") });
    screen([
      backLink(),
      pageTitle(t("changeDelivery"), [el("span", { class: "num", text: order.number })]),
      el("form", { class: "screen-form", novalidate: true, onsubmit: async (event) => {
        event.preventDefault();
        const address = cleanAddress(draft.address);
        if (!addressComplete(address)) { problem.textContent = t("errAddress"); problem.hidden = false; return; }
        submit.disabled = true;
        const dayChanged = Boolean(draft.date && (draft.date !== (group && group.preferred_date) || draft.slot));
        const addressChanged = JSON.stringify(address) !== JSON.stringify(cleanAddress(order.address));
        if (!dayChanged && !addressChanged) { nav.stack.pop(); renderCurrent(); return; }
        try {
          const updated = await api(`/api/v1/orders/${encodeURIComponent(order.number)}/delivery`, { method: "PUT", body: {
            session_id: sessionId, address: addressChanged ? address : null,
            preferred_date: dayChanged ? draft.date : null, time_slot_id: dayChanged ? draft.slot : null,
          } });
          haptic("success");
          toast(t("changeSaved"));
          nav.stack.pop();
          const below = nav.stack[nav.stack.length - 1];
          if (below) below.data = updated;
          renderCurrent();
        } catch (error) {
          submit.disabled = false;
          problem.textContent = t(ORDER_ERRORS[error.code] || "saveFailed");
          problem.hidden = false;
          haptic("error");
        }
      } }, [
        el("section", { class: "section" }, [sectionHead(t("address")), el("div", { class: "card card-pad" }, addressFields(draft.address, options.regions))]),
        options.days.length ? el("section", { class: "section" }, [sectionHead(t("deliveryDay")), el("div", { class: "card card-pad" }, dayPicker(options.days, draft, redraw))]) : null,
        problem,
        submit,
      ]),
    ]);
  },
);

// ---------- Sellers and reservations ----------

const sellersPage = loadingPage(
  async () => { if (!sellersCache) sellersCache = await api("/api/v1/sellers"); return sellersCache; },
  (page, sellers) => {
    const favourites = new Set(me.account.favourite_sellers || []);
    screen([
      backLink(),
      pageTitle(t("sellersTitle")),
      el("div", { class: "section" }, sellers.map(({ supplier, active_offers_count: count, brands }) => el("article", { class: "card seller-entry" }, [
        el("div", { class: "seller-entry-head" }, [
          el("button", { type: "button", class: "row-main link-like", onclick: () => openPage(sellerPage, { id: supplier.id }) }, [
            el("span", { class: "row-title strong" }, [supplier.name, supplier.verified ? el("span", { class: "verified", text: " ✓" }) : null]),
            el("span", { class: "row-sub", text: [supplier.city, supplier.address].filter(Boolean).join(", ") || null }),
            el("span", { class: "row-sub", text: [t("offersN", count), brands.slice(0, 4).join(", ")].filter(Boolean).join(" · ") }),
          ]),
          el("button", {
            type: "button", class: `star${favourites.has(supplier.id) ? " is-on" : ""}`, "aria-pressed": String(favourites.has(supplier.id)),
            "aria-label": favourites.has(supplier.id) ? t("favRemove") : t("favAdd"),
            onclick: () => toggleFavourite(supplier.id),
          }, glyph("star")),
        ]),
        contactActions(supplier.phone, supplier.telegram),
      ]))),
    ]);
  },
);

async function toggleFavourite(id) {
  const list = me.account.favourite_sellers || [];
  const next = list.includes(id) ? list.filter((value) => value !== id) : [...list, id];
  try {
    me.account = await api("/api/v1/account/preferences", { method: "PUT", body: { favourite_sellers: next } });
    haptic("light");
    const fresh = await api("/api/v1/tg/me").catch(() => null);
    if (fresh) me = fresh;
    renderCurrent({ scroll: window.scrollY });
  } catch {
    toast(t("saveFailed"));
  }
}

const sellerPage = loadingPage(
  (page) => api(`/api/v1/suppliers/${page.id}`),
  (page, seller) => {
    const shown = page.shown || 30;
    const trust = seller.trust || {};
    screen([
      backLink(),
      pageTitle(seller.name, [
        trust.verified ? el("span", { class: "verified", text: `✓ ${t("verifiedSeller")}` }) : null,
        el("span", { text: t("offersN", seller.active_offers_count) }),
      ]),
      el("div", { class: "card card-pad seller-info" }, [
        seller.address || trust.city ? el("span", { text: [seller.address, trust.city].filter(Boolean).join(", ") }) : null,
        trust.work_hours ? el("span", { class: "row-sub", text: `${t("hours")}: ${trust.work_hours}` }) : null,
        seller.brands.length ? el("span", { class: "row-sub", text: seller.brands.slice(0, 8).join(", ") }) : null,
        contactActions(seller.phone, seller.telegram, trust.map_url ? [el("button", { type: "button", class: "action", onclick: () => openExternal(trust.map_url) }, [glyph("pin"), t("directions")])] : []),
      ]),
      seller.products.length ? el("section", { class: "section" }, [
        sectionHead(t("sellerParts")),
        el("ul", { class: "card rows" }, seller.products.slice(0, shown).map((product) => el("li", {}, el("button", {
          type: "button", class: "row", onclick: () => openPage(productPage, { id: product.id }),
        }, [
          el("span", { class: "row-main" }, [
            el("span", { class: "row-title", text: named(product) }),
            el("span", { class: "row-sub", text: [product.brand, product.supplier_sku].filter(Boolean).join(" · ") }),
          ]),
          el("span", { class: "row-end num", text: money(product.price, product.currency) }),
          chevron(),
        ])))),
        seller.products.length > shown ? el("button", { type: "button", class: "button is-soft is-block", text: t("showMore"), onclick: () => { page.shown = shown + 30; renderCurrent({ scroll: window.scrollY }); } }) : null,
      ]) : null,
    ]);
  },
);

const reservationsPage = loadingPage(
  () => api(`/api/v1/reservations?session_id=${encodeURIComponent(sessionId)}`),
  (page, list) => {
    screen([
      backLink(),
      pageTitle(t("reservationsTitle")),
      list.length ? el("ul", { class: "card rows" }, list.map((item) => el("li", {}, el("div", { class: "row-static" }, [
        el("button", { type: "button", class: "row-main link-like", onclick: () => openPage(productPage, { id: item.product_id }) }, [
          el("span", { class: "row-title", text: named({ name: item.product_name, name_ru: item.product_name_ru, name_en: item.product_name_en }) }),
          el("span", { class: "row-sub", text: [item.supplier.name, `× ${item.quantity}`, item.price !== null ? money(Number(item.price) * item.quantity, item.currency) : null].filter(Boolean).join(" · ") }),
          el("span", { class: "row-sub num", text: when(item.created_at) }),
        ]),
        el("div", { class: "mini-actions spread" }, [
          el("span", { class: `pill ${item.status === "READY" ? "is-good" : ["COMPLETED", "CANCELLED"].includes(item.status) ? "is-done" : ""}`, text: t("reservation")[item.status] || item.status }),
          OPEN_RESERVATIONS.includes(item.status) ? el("button", { type: "button", class: "text-button is-danger", text: t("cancelReservation"), onclick: async () => {
            if (!(await confirmBox(t("cancelResConfirm")))) return;
            try {
              await api(`/api/v1/reservations/${item.id}/cancel`, { method: "POST", body: { session_id: sessionId } });
              haptic("success");
              page.data = undefined;
              loadedAt = 0;
              loadOrders().catch(() => {});
              renderCurrent({ scroll: window.scrollY });
            } catch { toast(t("saveFailed")); }
          } }) : null,
        ]),
      ])))) : emptyCard(t("noReservations"), t("noReservationsSub")),
    ]);
  },
);

// ---------- Profile ----------

function settingRow(iconName, title, sub, control) {
  return el("li", {}, el("div", { class: "row" }, [
    icon(iconName),
    el("div", { class: "row-main" }, [el("span", { class: "row-title", text: title }), sub ? el("span", { class: "row-sub", text: sub }) : null]),
    control,
  ]));
}

async function saveSettings(change) {
  try {
    const saved = await api("/api/v1/tg/settings", { method: "PATCH", body: change });
    me.notify = saved.notify;
    me.language = saved.language;
    haptic("success");
    return true;
  } catch {
    haptic("error");
    toast(t("saveFailed"));
    return false;
  }
}

function renderProfile(editing = false, nameError = "") {
  const account = me.account;
  const nameInput = el("input", { id: "name-input", value: account.name, maxlength: "200", autocomplete: "name" });
  const notifySwitch = el("button", {
    type: "button", class: "switch", role: "switch", "aria-checked": String(me.notify), "aria-label": t("notify"),
    onclick: async () => {
      const next = !me.notify;
      notifySwitch.setAttribute("aria-checked", String(next));
      if (!(await saveSettings({ notify: next }))) notifySwitch.setAttribute("aria-checked", String(me.notify));
    },
  });
  const langs = el("div", { class: "langs", role: "group", "aria-label": t("language") }, ["uz", "ru", "en"].map((code) => el("button", {
    type: "button", "aria-pressed": String(lang === code), text: code.toUpperCase(), lang: code,
    onclick: async () => {
      if (code === lang) return;
      if (await saveSettings({ language: code })) {
        lang = code;
        document.documentElement.lang = lang;
        translateTabs();
        renderProfile();
      }
    },
  })));

  const identity = editing
    ? el("form", { class: "edit-form", onsubmit: async (event) => {
      event.preventDefault();
      const name = nameInput.value.trim().replace(/\s+/g, " ");
      if (name.length < 2) return renderProfile(true, t("nameShort"));
      try {
        me.account = await api("/api/v1/account", { method: "PATCH", body: { name } });
        haptic("success");
        toast(t("saved"));
        renderProfile();
      } catch {
        renderProfile(true, t("saveFailed"));
      }
    } }, [
      el("div", { class: "field" }, [el("label", { for: "name-input", text: t("name") }), nameInput]),
      nameError ? el("p", { class: "field-error", role: "alert", text: nameError }) : null,
      el("div", { class: "mini-actions" }, [
        el("button", { type: "submit", class: "button is-small", text: t("save") }),
        el("button", { type: "button", class: "button is-soft is-small", text: t("cancel"), onclick: () => renderProfile() }),
      ]),
    ])
    : el("ul", { class: "rows" }, [
      el("li", {}, el("div", { class: "row" }, [
        el("div", { class: "row-main" }, [el("span", { class: "row-sub", text: t("name") }), el("span", { class: "row-title", text: account.name })]),
        el("button", { type: "button", class: "text-button", text: t("edit"), onclick: () => { renderProfile(true); document.getElementById("name-input")?.focus(); } }),
      ])),
      el("li", {}, el("div", { class: "row" }, [
        el("div", { class: "row-main" }, [el("span", { class: "row-sub", text: t("phone") }), el("span", { class: "row-title num", text: phoneText(account.phone) })]),
        el("span", { class: account.phone_verified ? "verified" : "unverified", text: account.phone_verified ? `✓ ${t("verified")}` : t("notVerified") }),
      ])),
      account.telegram_username || (me.telegram && me.telegram.username) ? el("li", {}, el("div", { class: "row" }, [
        el("div", { class: "row-main" }, [el("span", { class: "row-sub", text: t("telegram") }), el("span", { class: "row-title", text: `@${account.telegram_username || me.telegram.username}` })]),
      ])) : null,
      el("li", {}, el("div", { class: "row" }, [
        el("div", { class: "row-main" }, [el("span", { class: "row-sub", text: t("since") }), el("span", { class: "row-title num", text: when(account.created_at, false) })]),
      ])),
    ]);

  const addresses = account.addresses;
  const garage = account.garage || [];
  const sellers = me.favourite_sellers || [];

  screen([
    el("section", { class: "card" }, [
      el("div", { class: "hello" }, [
        el("span", { class: "avatar", "aria-hidden": "true" }, me.telegram && me.telegram.photo_url ? el("img", { src: me.telegram.photo_url, alt: "" }) : initials(account.name)),
        el("div", { class: "row-main" }, [el("h1", { text: account.name }), el("p", { class: "hello-sub num", text: phoneText(account.phone) })]),
      ]),
    ]),
    el("section", { class: "section" }, [sectionHead(t("tabProfile")), el("div", { class: "card" }, identity)]),
    el("section", { class: "section" }, [
      sectionHead(t("settings")),
      el("ul", { class: "card rows" }, [
        settingRow("bell", t("notify"), t("notifySub"), notifySwitch),
        settingRow("globe", t("language"), null, langs),
      ]),
    ]),
    el("section", { class: "section" }, [
      sectionHead(t("cars")),
      el("ul", { class: "card rows" }, [
        ...garage.map((entry, index) => el("li", {}, el("div", { class: "row" }, [
          icon("car", sameCar(entry, car) ? "icon-box is-red" : "icon-box"),
          el("div", { class: "row-main" }, [
            el("span", { class: "row-title", text: carLabel(entry) }),
            entry.generation ? el("span", { class: "row-sub", text: entry.generation.replace(/\s*[—·]\s*$/, "") }) : null,
          ]),
          el("button", { type: "button", class: "text-button is-danger", text: t("remove"), onclick: () => removeCar(index, carLabel(entry)) }),
        ]))),
        garage.length < 10 ? el("li", {}, el("button", { type: "button", class: "row", onclick: () => openPage(makePage, {}) }, [
          icon("plus"), el("span", { class: "row-main" }, [
            el("span", { class: "row-title link-text", text: t("addCar") }),
            garage.length ? null : el("span", { class: "row-sub", text: t("noCars") }),
          ]),
        ])) : null,
      ]),
    ]),
    el("section", { class: "section" }, [
      sectionHead(t("addresses")),
      addresses.length ? el("ul", { class: "card rows" }, addresses.map((address) => el("li", {}, el("div", { class: "row-static" }, [
        el("div", { class: "row-main" }, [
          el("span", { class: "row-title" }, [
            address.label ? `${address.label} · ` : "",
            addressText(address)[0],
            address.is_default ? el("span", {}, [" ", el("span", { class: "tag", text: t("isDefault") })]) : null,
          ]),
          el("span", { class: "row-sub", text: addressText(address)[1] }),
        ]),
        el("div", { class: "mini-actions" }, [
          address.is_default ? null : el("button", { type: "button", class: "text-button", text: t("makeDefault"), onclick: () => makeDefault(address) }),
          el("button", { type: "button", class: "text-button is-danger", text: t("remove"), onclick: () => removeAddress(address) }),
        ]),
      ])))) : el("p", { class: "card card-pad row-sub", text: t("noAddresses") }),
    ]),
    el("section", { class: "section" }, [
      sectionHead(t("favSellers"), { text: t("tileSellers"), onclick: () => openPage(sellersPage) }),
      sellers.length ? el("ul", { class: "card rows" }, sellers.map((seller) => el("li", {}, el("div", { class: "row-static" }, [
        el("button", { type: "button", class: "row-main link-like", onclick: () => openPage(sellerPage, { id: seller.id }) }, [
          el("span", { class: "row-title", text: seller.name }),
          [seller.address, seller.city].filter(Boolean).length ? el("span", { class: "row-sub", text: [seller.address, seller.city].filter(Boolean).join(", ") }) : null,
          seller.work_hours ? el("span", { class: "row-sub", text: `${t("hours")}: ${seller.work_hours}` }) : null,
        ]),
        contactActions(seller.phone, seller.telegram),
      ])))) : el("p", { class: "card card-pad row-sub", text: t("noFavSellers") }),
    ]),
    el("ul", { class: "card rows" }, [
      el("li", {}, el("button", { type: "button", class: "row", onclick: () => openPage(reservationsPage) }, [icon("bookmark"), el("span", { class: "row-main" }, el("span", { class: "row-title", text: t("reservationsTitle") })), chevron()])),
      el("li", {}, el("button", { type: "button", class: "row", onclick: () => openPage(helpPage) }, [icon("help"), el("span", { class: "row-main" }, el("span", { class: "row-title", text: t("help") })), chevron()])),
    ]),
  ]);
}

async function makeDefault(address) {
  const { id, ...fields } = address;
  try {
    me.account = await api(`/api/v1/account/addresses/${id}`, { method: "PUT", body: { ...fields, is_default: true } });
    haptic("success");
    renderProfile();
  } catch {
    toast(t("saveFailed"));
  }
}

async function removeAddress(address) {
  if (!(await confirmBox(t("removeAddress")))) return;
  try {
    me.account = await api(`/api/v1/account/addresses/${address.id}`, { method: "DELETE" });
    haptic("success");
    renderProfile();
  } catch {
    toast(t("saveFailed"));
  }
}

async function removeCar(index, label) {
  if (!(await confirmBox(t("removeCar", label)))) return;
  const removed = me.account.garage[index];
  const garage = me.account.garage.filter((_, position) => position !== index);
  try {
    me.account = await api("/api/v1/account/preferences", { method: "PUT", body: { garage } });
    if (sameCar(removed, car)) setCar(null);
    haptic("success");
    renderProfile();
  } catch {
    toast(t("saveFailed"));
  }
}

// ---------- Help ----------

function helpPage() {
  screen([
    backLink(),
    el("section", { class: "section" }, [
      sectionHead(t("helpTitle")),
      el("div", { class: "card faq" }, t("faq").map(([question, answer]) => el("details", {}, [
        el("summary", { text: question }),
        el("p", { text: answer }),
      ]))),
    ]),
    el("p", { class: "notice", text: t("helpNote") }),
  ]);
}

const TAB_RENDER = { home: renderHome, catalog: renderCatalog, basket: renderBasket, orders: renderOrders, profile: () => renderProfile() };

boot();
