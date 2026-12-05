// Shared by the seller panel (seller.js) and the owner's control panel (control.js).
const Kit = (() => {
  const UZ_MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"];
  const UZ_SHORT = ["yan", "fev", "mar", "apr", "may", "iyn", "iyl", "avg", "sen", "okt", "noy", "dek"];
  let lang = (() => { try { return localStorage.getItem("megaparts_lang") === "ru" ? "ru" : "uz"; } catch { return "uz"; } })();

  function el(tag, attrs = {}, children = []) {
    const svg = ["svg", "path", "rect", "circle", "line", "polyline"].includes(tag);
    const node = svg ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
    Object.entries(attrs).forEach(([key, value]) => {
      if (value === null || value === undefined || value === false) return;
      if (key === "class") node.setAttribute("class", value);
      else if (key === "text") node.textContent = value;
      else if (key.startsWith("on") && typeof value === "function") node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value === true ? "" : value);
    });
    node.append(...[].concat(children).filter((child) => child !== null && child !== undefined && child !== false));
    return node;
  }

  // Line icons, one stroke weight (Lucide-style paths).
  const ICONS = {
    home: "M3 10.5 12 3l9 7.5V20a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z",
    orders: "M6 2h12l2 4v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6zM4 6h16M9 10a3 3 0 0 0 6 0",
    sellers: "M3 9l1.5-5h15L21 9M3 9v11h18V9M3 9h18M9 20v-6h6v6",
    products: "M21 8 12 3 3 8v8l9 5 9-5zM3 8l9 5 9-5M12 13v8",
    customers: "M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2M9 11a4 4 0 1 0 0-8 4 4 0 0 0 0 8M22 21v-2a4 4 0 0 0-3-3.9M16 3.1a4 4 0 0 1 0 7.8",
    applications: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M9 13h6M9 17h4",
    tools: "M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.8-3.8a6 6 0 0 1-7.9 7.9l-6.9 6.9a2.1 2.1 0 0 1-3-3l6.9-6.9a6 6 0 0 1 7.9-7.9z",
    search: "M11 19a8 8 0 1 0 0-16 8 8 0 0 0 0 16M21 21l-4.3-4.3",
    alert: "M12 9v4M12 17h.01M10.3 3.9 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0",
    clock: "M12 22a10 10 0 1 0 0-20 10 10 0 0 0 0 20M12 6v6l4 2",
    check: "M20 6 9 17l-5-5",
    arrow: "M5 12h14M13 6l6 6-6 6",
    link: "M10 13a5 5 0 0 0 7.5.5l3-3a5 5 0 0 0-7-7l-1.7 1.7M14 11a5 5 0 0 0-7.5-.5l-3 3a5 5 0 0 0 7 7l1.7-1.7",
    copy: "M20 9h-9a2 2 0 0 0-2 2v9a2 2 0 0 0 2 2h9a2 2 0 0 0 2-2v-9a2 2 0 0 0-2-2M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1",
    edit: "M12 20h9M16.5 3.5a2.1 2.1 0 0 1 3 3L7 19l-4 1 1-4z",
    eyeOff: "M9.9 4.2A9 9 0 0 1 12 4c7 0 10 8 10 8a13 13 0 0 1-1.7 2.7M6.6 6.6A13 13 0 0 0 2 12s3 8 10 8a9 9 0 0 0 5.4-1.6M2 2l20 20M9.9 9.9a3 3 0 0 0 4.2 4.2",
    eye: "M2 12s3-8 10-8 10 8 10 8-3 8-10 8-10-8-10-8M12 15a3 3 0 1 0 0-6 3 3 0 0 0 0 6",
    plus: "M12 5v14M5 12h14",
    phone: "M22 16.9v3a2 2 0 0 1-2.2 2 19.8 19.8 0 0 1-8.6-3.1 19.5 19.5 0 0 1-6-6A19.8 19.8 0 0 1 2.1 4.2 2 2 0 0 1 4.1 2h3a2 2 0 0 1 2 1.7c.1 1 .4 1.9.7 2.8a2 2 0 0 1-.5 2.1L8 9.9a16 16 0 0 0 6 6l1.3-1.3a2 2 0 0 1 2.1-.4c.9.3 1.8.6 2.8.7a2 2 0 0 1 1.7 2z",
    out: "M18 6 6 18M6 6l12 12",
    external: "M15 3h6v6M10 14 21 3M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6",
    logout: "M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9",
    key: "M2.6 18.4A2 2 0 0 0 2 19.8V21a1 1 0 0 0 1 1h3a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h1a1 1 0 0 0 1-1v-1a1 1 0 0 1 1-1h.2a2 2 0 0 0 1.4-.6l.8-.8a6.5 6.5 0 1 0-4-4zM16.5 7.5h.01",
  };
  const icon = (name, cls = "icon") => el("svg", { class: cls, viewBox: "0 0 24 24", "aria-hidden": "true", fill: "none", stroke: "currentColor", "stroke-width": "1.9", "stroke-linecap": "round", "stroke-linejoin": "round" }, [el("path", { d: ICONS[name] })]);

  const asDate = (value) => new Date(String(value).length === 10 ? `${value}T00:00:00` : value);
  const day = (value) => {
    const date = asDate(value);
    return lang === "uz" ? `${date.getDate()}-${UZ_MONTHS[date.getMonth()]}` : date.toLocaleDateString("ru-RU", { day: "numeric", month: "long" });
  };
  const shortDay = (value) => {
    const date = asDate(value);
    return lang === "uz" ? `${date.getDate()} ${UZ_SHORT[date.getMonth()]}` : date.toLocaleDateString("ru-RU", { day: "numeric", month: "short" }).replace(".", "");
  };
  const when = (value) => `${day(value)}, ${asDate(value).toLocaleTimeString("ru-RU", { hour: "2-digit", minute: "2-digit" })}`;
  // "3 kun oldin" / "3 дня назад"
  const ago = (value) => {
    if (!value) return "—";
    const hours = (Date.now() - asDate(value).getTime()) / 36e5;
    const days = Math.floor(hours / 24);
    if (hours < 1) return lang === "uz" ? "hozirgina" : "только что";
    if (days < 1) return lang === "uz" ? `${Math.floor(hours)} soat oldin` : `${Math.floor(hours)} ч назад`;
    if (days === 1) return lang === "uz" ? "kecha" : "вчера";
    return lang === "uz" ? `${days} kun oldin` : `${days} дн. назад`;
  };

  const number = (value) => new Intl.NumberFormat("ru-RU").format(Number(value) || 0);
  const money = (value, currency = "UZS") => {
    if (value === null || value === undefined || value === "") return "—";
    const amount = Number(value);
    if (currency === "USD") return `$${new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(amount)}`;
    return `${new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 }).format(amount)} ${lang === "uz" ? "so‘m" : "сум"}`;
  };
  // { UZS: "1200", USD: "30" } -> ["1 200 so‘m", "$30"]
  const amounts = (map) => {
    const entries = Object.entries(map || {}).filter(([, value]) => Number(value) > 0);
    entries.sort(([a], [b]) => (a === "UZS" ? -1 : b === "UZS" ? 1 : a.localeCompare(b)));
    return entries.map(([currency, value]) => money(value, currency));
  };

  // A signed change against the previous period, or nothing when there is no base.
  const delta = (now, before) => {
    if (!before && !now) return null;
    if (!before) return { text: lang === "uz" ? "yangi" : "новое", tone: "up" };
    const change = Math.round(((now - before) / before) * 100);
    if (change === 0) return { text: "0%", tone: "flat" };
    return { text: `${change > 0 ? "+" : "−"}${Math.abs(change)}%`, tone: change > 0 ? "up" : "down" };
  };

  // Orders per day: thin columns from one baseline, a tooltip on hover and focus, and a
  // table for screen readers.
  function chart(days, { title, tooltip }) {
    const max = Math.max(1, ...days.map((entry) => entry.orders));
    const tip = el("div", { class: "chart-tip", role: "status", hidden: true });
    const show = (entry, column) => {
      tip.replaceChildren(el("strong", { text: day(entry.date) }), ...tooltip(entry).map((line) => el("span", { text: line })));
      tip.hidden = false;
      const box = column.parentElement.getBoundingClientRect();
      const at = column.getBoundingClientRect();
      tip.style.left = `${Math.min(Math.max(at.left - box.left + at.width / 2, 70), box.width - 70)}px`;
    };
    const hide = () => { tip.hidden = true; };
    const labelEvery = days.length <= 7 ? 1 : days.length <= 31 ? 7 : 15;
    const columns = days.map((entry, index) => {
      const height = entry.orders ? Math.max(6, (entry.orders / max) * 100) : 0;
      const column = el("div", {
        class: `chart-col${entry.orders ? "" : " is-zero"}`, tabindex: "0",
        "aria-label": `${day(entry.date)}: ${tooltip(entry).join(", ")}`,
        onpointerenter: (event) => show(entry, event.currentTarget), onpointerleave: hide,
        onfocus: (event) => show(entry, event.currentTarget), onblur: hide,
      }, [el("span", { class: "chart-bar", style: `height:${height}%` })]);
      return column;
    });
    const labels = days.map((entry, index) => el("span", {
      class: "chart-x",
      text: (days.length - 1 - index) % labelEvery === 0 ? (days.length <= 7 ? shortDay(entry.date).split(" ")[0] : shortDay(entry.date)) : "",
    }));
    return el("figure", { class: "chart" }, [
      el("figcaption", { class: "chart-title" }, [title, days.some((entry) => entry.orders) ? el("span", { class: "chart-max", text: `${lang === "uz" ? "eng ko‘p" : "максимум"}: ${max}` }) : null]),
      el("div", { class: "chart-plot", style: `--n:${days.length}` }, [...columns, tip]),
      el("div", { class: "chart-axis", style: `--n:${days.length}`, "aria-hidden": "true" }, labels),
      el("table", { class: "visually-hidden" }, [
        el("tbody", {}, days.map((entry) => el("tr", {}, [el("th", { text: day(entry.date) }), el("td", { text: tooltip(entry).join(", ") })]))),
      ]),
    ]);
  }

  async function api(url, options = {}) {
    const init = { ...options, headers: { ...(options.body ? { "Content-Type": "application/json" } : {}), ...(options.headers || {}) } };
    if (init.body && typeof init.body !== "string") init.body = JSON.stringify(init.body);
    const response = await fetch(url, init);
    let data = null;
    try { data = response.status === 204 ? null : await response.json(); } catch { data = null; }
    if (!response.ok) {
      const detail = data?.detail;
      const error = new Error(typeof detail === "string" ? detail : detail?.message || `HTTP ${response.status}`);
      error.status = response.status;
      error.code = detail?.code;
      throw error;
    }
    return data;
  }

  // A short note at the bottom of the screen after a save.
  let toastTimer = null;
  function toast(message, tone = "ok") {
    let node = document.querySelector(".panel-toast");
    if (!node) { node = el("div", { class: "panel-toast", role: "status", "aria-live": "polite" }); document.body.append(node); }
    node.className = `panel-toast is-${tone} is-shown`;
    node.textContent = message;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => node.classList.remove("is-shown"), 2600);
  }

  function debounce(fn, wait = 300) {
    let timer = null;
    return (...args) => { clearTimeout(timer); timer = setTimeout(() => fn(...args), wait); };
  }

  return {
    el, icon, day, shortDay, when, ago, number, money, amounts, delta, chart, api, toast, debounce,
    get lang() { return lang; },
    setLang(value) { lang = value; try { localStorage.setItem("megaparts_lang", value); } catch { /* private mode */ } },
  };
})();
