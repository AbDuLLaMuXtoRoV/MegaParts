// The seller's panel: their own sales, orders and products only (app/panels.py, app/fulfillment.py).
const { el, icon } = Kit;
const BASE = "/api/v1/seller-portal";
const AUTH = "/api/v1/seller";
const STALE_DAYS = 14;

const TEXT = {
  uz: {
    tabs: { overview: "Umumiy", orders: "Buyurtmalar", products: "Mahsulotlar" },
    lead: "Faqat sizning savdo, buyurtma va mahsulotlaringiz. Parolingizni hech kimga bermang.",
    period: (d) => `${d} kun`,
    sales: "Sotuv", ordersStat: "Buyurtmalar", items: "Sotilgan dona", cancelled: "Bekor qilingan",
    vsPrev: "oldingi davrga nisbatan", noSales: "—",
    chartTitle: "Kunlik buyurtmalar", tipOrders: (n) => `${n} ta buyurtma`,
    top: "Ko‘p sotilganlar", topEmpty: "Bu davrda sotuv bo‘lmadi.", sold: (n) => `${n} dona`,
    health: "Mahsulotlaringiz", onSale: "Sotuvda", out: "Tugagan", hidden: "Yashirilgan", all: "Hammasi",
    lastUpdate: "Narxlar oxirgi marta yangilangan",
    shop: "Xaridorlar sizni shunday ko‘radi", phone: "Telefon", telegram: "Telegram", address: "Manzil", hours: "Ish vaqti", verified: "Tasdiqlangan sotuvchi", notVerified: "Hali tasdiqlanmagan",
    shopNote: "Ma’lumotni o‘zgartirish uchun MegaParts bilan bog‘laning.",
    attnOrders: (n) => `${n} ta buyurtma sizni kutmoqda`, attnOrdersSub: "Qabul qiling yoki tayyor deb belgilang",
    attnLate: (n) => `${n} ta buyurtma 2 kundan beri kutmoqda`, attnLateSub: "Xaridor kutib qolmasin",
    attnStale: "Narxlar eskirgan", attnStaleSub: (ago) => `Oxirgi yangilanish: ${ago}. Narx va qoldiqlarni tekshiring.`,
    attnOut: (n) => `${n} ta mahsulot tugagan`, attnOutSub: "Kelgan bo‘lsa, sonini kiriting",
    allClear: "Hammasi joyida: kutayotgan buyurtma yo‘q.",
    // Orders
    active: "Bajarilishi kerak", allOrders: "Hammasi", none: "Hozircha buyurtma yo‘q.", noneActive: "Bajarilishi kerak bo‘lgan buyurtma yo‘q.",
    order: (n) => `Buyurtma ${n}`, PICKUP: "Xaridor o‘zi olib ketadi", DELIVERY: "Kuryer olib ketadi",
    buyer: "Xaridor", place: "Topshirish joyi", day: "Kuryer kuni", tracking: "Kuzatuv raqami", total: "Jami",
    places: "Topshirish joylaringiz", noPlaces: "Joy hali kiritilmagan: MegaParts bilan bog‘laning.",
    confirm: "Xaridor detallarni oldimi?", yes: "Ha, oldi", no: "Yo‘q",
    act: { PREPARING: "Tayyorlashni davom ettirish", READY_FOR_PICKUP: "Olib ketishga tayyor", COLLECTED: "Xaridor olib ketdi", PICKUP_DELAYED: "Kechikadi", PROCESSING: "Qabul qildim", PREPARING_SHIPMENT: "Jo‘natishga tayyorlayapman", READY_FOR_COURIER: "Kuryerga tayyor" },
    status: { PREPARING: "Tayyorlanmoqda", READY_FOR_PICKUP: "Olib ketishga tayyor", COLLECTED: "Olib ketildi", PICKUP_DELAYED: "Kechikmoqda", CANCELLED: "Bekor qilindi", ORDER_PLACED: "Yangi", PROCESSING: "Qabul qilindi", PREPARING_SHIPMENT: "Tayyorlanmoqda", READY_FOR_COURIER: "Kuryerni kutmoqda", PICKED_UP: "Kuryer oldi", IN_TRANSIT: "Yo‘lda", ARRIVING: "Yetib bormoqda", DELIVERED: "Yetkazildi", DELIVERY_FAILED: "Yetkazilmadi" },
    // Products
    search: "Nomi, artikul yoki kod", sortName: "Nomi bo‘yicha", sortPrice: "Narxi bo‘yicha", sortStock: "Qoldiq bo‘yicha", sortUpdated: "Yangilangan vaqti",
    colProduct: "Mahsulot", colPrice: "Narx", colStock: "Qoldiq",
    inStock: "Bor", outChip: "Tugagan", qty: (n) => `${Kit.number(n)} dona`, hiddenChip: "Saytda ko‘rinmaydi",
    edit: "O‘zgartirish", hide: "Yashirish", show: "Ko‘rsatish",
    price: "Narx", stock: "Qoldiq (dona)", stockHint: "bo‘sh = bor", markOut: "Tugadi",
    save: "Saqlash", cancel: "Bekor qilish", saved: "Saqlandi", hiddenDone: "Mahsulot saytdan yashirildi", shownDone: "Mahsulot yana saytda",
    noProducts: "Hech narsa topilmadi.", noProductsSub: "Boshqa so‘z bilan qidirib ko‘ring.",
    page: (p, n, t) => `${p}/${n}-sahifa · ${Kit.number(t)} ta`, prev: "Oldingi", next: "Keyingi",
    newProducts: "Yangi mahsulot qo‘shish uchun narx ro‘yxatingizni MegaParts’ga yuboring.",
    updated: "yangilandi",
    failed: "Saqlanmadi. Qayta urinib ko‘ring.", badPrice: "Narxni to‘g‘ri kiriting.", duplicate: "Bu mahsulot yangi narx ro‘yxatingizda allaqachon bor.",
    panelTitle: "Sotuvchi paneli", loginLead: "Login va parolni MegaParts jamoasi beradi.", loginLabel: "Login", passwordLabel: "Parol",
    signIn: "Kirish", wrongLogin: "Login yoki parol noto‘g‘ri.", tooMany: "Juda ko‘p xato urinish. Birozdan keyin qayta urining.",
    showPassword: "Parolni ko‘rsatish", logout: "Chiqish", changePassword: "Parolni o‘zgartirish",
    firstTitle: "O‘z parolingizni o‘rnating", firstLead: "Bu vaqtinchalik parol edi. Faqat siz biladigan yangi parol o‘ylab toping.",
    changeLead: "Yangi parol kamida 8 belgidan iborat bo‘lsin.", currentPassword: "Hozirgi parol", newPassword: "Yangi parol", repeatPassword: "Yangi parolni takrorlang",
    savePassword: "Parolni saqlash", passwordSaved: "Parol o‘zgartirildi", mismatch: "Parollar bir xil emas.", short: "Parol kamida 8 belgi bo‘lsin.",
    same: "Yangi parol eskisidan farq qilsin.", wrongCurrent: "Hozirgi parol noto‘g‘ri.", back: "Orqaga",
    offSite: "Do‘koningiz hozir saytda ko‘rinmayapti. Sababini MegaParts jamoasidan so‘rang.",
    loadFailed: "Yuklanmadi. Internetni tekshirib, sahifani yangilang.",
  },
  ru: {
    tabs: { overview: "Обзор", orders: "Заказы", products: "Товары" },
    lead: "Только ваши продажи, заказы и товары. Никому не сообщайте свой пароль.",
    period: (d) => `${d} дн.`,
    sales: "Продажи", ordersStat: "Заказы", items: "Продано, шт", cancelled: "Отменено",
    vsPrev: "к прошлому периоду", noSales: "—",
    chartTitle: "Заказы по дням", tipOrders: (n) => `заказов: ${n}`,
    top: "Хиты продаж", topEmpty: "За этот период продаж не было.", sold: (n) => `${n} шт`,
    health: "Ваши товары", onSale: "В продаже", out: "Нет в наличии", hidden: "Скрыто", all: "Все",
    lastUpdate: "Цены последний раз обновлялись",
    shop: "Так вас видят покупатели", phone: "Телефон", telegram: "Telegram", address: "Адрес", hours: "Часы работы", verified: "Проверенный продавец", notVerified: "Ещё не проверен",
    shopNote: "Чтобы изменить данные, свяжитесь с MegaParts.",
    attnOrders: (n) => `Вас ждут заказы: ${n}`, attnOrdersSub: "Примите или отметьте готовность",
    attnLate: (n) => `Заказы ждут больше 2 дней: ${n}`, attnLateSub: "Не заставляйте покупателя ждать",
    attnStale: "Цены устарели", attnStaleSub: (ago) => `Последнее обновление: ${ago}. Проверьте цены и остатки.`,
    attnOut: (n) => `Нет в наличии: ${n}`, attnOutSub: "Если товар пришёл, укажите количество",
    allClear: "Всё в порядке: ожидающих заказов нет.",
    active: "Нужно сделать", allOrders: "Все", none: "Пока заказов нет.", noneActive: "Нет заказов, которые нужно выполнить.",
    order: (n) => `Заказ ${n}`, PICKUP: "Покупатель заберёт сам", DELIVERY: "Заберёт курьер",
    buyer: "Покупатель", place: "Место выдачи", day: "День курьера", tracking: "Номер отслеживания", total: "Итого",
    places: "Ваши точки выдачи", noPlaces: "Точка ещё не добавлена: свяжитесь с MegaParts.",
    confirm: "Покупатель забрал детали?", yes: "Да, забрал", no: "Нет",
    act: { PREPARING: "Продолжить подготовку", READY_FOR_PICKUP: "Готово к выдаче", COLLECTED: "Покупатель забрал", PICKUP_DELAYED: "Задерживается", PROCESSING: "Принял", PREPARING_SHIPMENT: "Готовлю к отправке", READY_FOR_COURIER: "Готово для курьера" },
    status: { PREPARING: "Готовится", READY_FOR_PICKUP: "Готово к выдаче", COLLECTED: "Выдано", PICKUP_DELAYED: "Задерживается", CANCELLED: "Отменён", ORDER_PLACED: "Новый", PROCESSING: "Принят", PREPARING_SHIPMENT: "Готовится", READY_FOR_COURIER: "Ждёт курьера", PICKED_UP: "У курьера", IN_TRANSIT: "В пути", ARRIVING: "Прибывает", DELIVERED: "Доставлен", DELIVERY_FAILED: "Не доставлен" },
    search: "Название, артикул или код", sortName: "По названию", sortPrice: "По цене", sortStock: "По остатку", sortUpdated: "По дате обновления",
    colProduct: "Товар", colPrice: "Цена", colStock: "Остаток",
    inStock: "Есть", outChip: "Нет в наличии", qty: (n) => `${Kit.number(n)} шт`, hiddenChip: "Скрыт с сайта",
    edit: "Изменить", hide: "Скрыть", show: "Показать",
    price: "Цена", stock: "Остаток (шт)", stockHint: "пусто = есть", markOut: "Закончился",
    save: "Сохранить", cancel: "Отмена", saved: "Сохранено", hiddenDone: "Товар скрыт с сайта", shownDone: "Товар снова на сайте",
    noProducts: "Ничего не найдено.", noProductsSub: "Попробуйте другое слово.",
    page: (p, n, t) => `Стр. ${p} из ${n} · ${Kit.number(t)}`, prev: "Назад", next: "Дальше",
    newProducts: "Чтобы добавить новые товары, отправьте прайс-лист в MegaParts.",
    updated: "обновлено",
    failed: "Не сохранилось. Попробуйте ещё раз.", badPrice: "Введите правильную цену.", duplicate: "Этот товар уже есть в вашем новом прайс-листе.",
    panelTitle: "Панель продавца", loginLead: "Логин и пароль выдаёт команда MegaParts.", loginLabel: "Логин", passwordLabel: "Пароль",
    signIn: "Войти", wrongLogin: "Неверный логин или пароль.", tooMany: "Слишком много неудачных попыток. Попробуйте чуть позже.",
    showPassword: "Показать пароль", logout: "Выйти", changePassword: "Сменить пароль",
    firstTitle: "Установите свой пароль", firstLead: "Это был временный пароль. Придумайте новый, который знаете только вы.",
    changeLead: "Новый пароль — не меньше 8 символов.", currentPassword: "Текущий пароль", newPassword: "Новый пароль", repeatPassword: "Повторите новый пароль",
    savePassword: "Сохранить пароль", passwordSaved: "Пароль изменён", mismatch: "Пароли не совпадают.", short: "Пароль должен быть не короче 8 символов.",
    same: "Новый пароль должен отличаться от старого.", wrongCurrent: "Текущий пароль неверный.", back: "Назад",
    offSite: "Ваш магазин сейчас не показывается на сайте. Уточните причину у команды MegaParts.",
    loadFailed: "Не загрузилось. Проверьте интернет и обновите страницу.",
  },
};
const T = () => TEXT[Kit.lang];
const FINISHED = ["COLLECTED", "DELIVERED", "CANCELLED", "PICKED_UP", "IN_TRANSIT", "ARRIVING"];
const MAIN = ["READY_FOR_PICKUP", "COLLECTED", "READY_FOR_COURIER", "PROCESSING"];
const tone = (status) => (["CANCELLED", "PICKUP_DELAYED", "DELIVERY_FAILED"].includes(status) ? "is-bad" : FINISHED.includes(status) ? "is-done" : ["READY_FOR_PICKUP", "READY_FOR_COURIER"].includes(status) ? "is-good" : "");

const state = {
  // checking -> login -> change (temporary password) -> in; "password" is a voluntary change.
  auth: "checking", me: null, lastPassword: null,
  tab: ["overview", "orders", "products"].includes(location.hash.slice(1)) ? location.hash.slice(1) : "overview",
  days: 30, summary: null, portal: null, error: null,
  orderTab: "active",
  products: null, query: { q: "", state: "all", sort: "name", page: 1 }, editing: null,
};
const $ = (selector) => document.querySelector(selector);

function failedLoad(error) {
  if (error.status === 401) { state.auth = "login"; state.me = null; }
  else if (error.status === 403 && error.code === "change_password") state.auth = "change";
  else state.error = T().loadFailed;
}

// Any request that finds the login gone (ended by a reset or a logout elsewhere) shows the login.
const nativeFetch = window.fetch.bind(window);
window.fetch = async (...args) => {
  const response = await nativeFetch(...args);
  if (response.status === 401 && state.auth === "in" && !String(args[0]).startsWith(AUTH)) { state.auth = "login"; state.me = null; render(); }
  return response;
};

async function loadSummary() {
  try {
    state.summary = await Kit.api(`${BASE}/summary?days=${state.days}`);
    state.error = null;
  } catch (error) {
    failedLoad(error);
  }
  render();
}

async function loadOrders() {
  try {
    state.portal = await Kit.api(BASE);
  } catch (error) {
    failedLoad(error);
  }
  render();
}

async function loadProducts() {
  const { q, state: filter, sort, page } = state.query;
  const params = new URLSearchParams({ state: filter, sort, page: String(page) });
  if (q.trim()) params.set("q", q.trim());
  try {
    state.products = await Kit.api(`${BASE}/products?${params}`);
  } catch (error) {
    failedLoad(error);
  }
  if (state.tab === "products") renderMain();
}

function setTab(tab) {
  state.tab = tab;
  history.replaceState(null, "", tab === "overview" ? location.pathname : `#${tab}`);
  if (tab === "products" && !state.products) loadProducts();
  render();
  window.scrollTo(0, 0);
}

// ---------- Overview ----------

function attention() {
  const s = state.summary;
  const rows = [];
  const go = (tab, filter) => () => { if (filter) { state.query = { ...state.query, state: filter, page: 1 }; state.products = null; } setTab(tab); };
  if (s.late_orders) rows.push(["is-bad", "clock", T().attnLate(s.late_orders), T().attnLateSub, go("orders")]);
  else if (s.open_orders) rows.push(["is-info", "orders", T().attnOrders(s.open_orders), T().attnOrdersSub, go("orders")]);
  const stale = !s.last_price_update || (Date.now() - new Date(s.last_price_update).getTime()) / 864e5 > STALE_DAYS;
  if (stale && s.products.all) rows.push(["is-warn", "alert", T().attnStale, T().attnStaleSub(Kit.ago(s.last_price_update)), go("products")]);
  if (s.products.out) rows.push(["is-warn", "out", T().attnOut(s.products.out), T().attnOutSub, go("products", "out")]);
  if (!rows.length) return el("p", { class: "all-clear" }, [icon("check"), T().allClear]);
  return el("div", { class: "attention" }, rows.map(([cls, ic, title, sub, onclick]) => el("button", { type: "button", class: `attention-row ${cls}`, onclick }, [
    el("span", { class: "tone" }, [icon(ic)]),
    el("span", {}, [el("strong", { text: title }), el("span", { class: "muted", text: sub })]),
    icon("arrow"),
  ])));
}

function stat(label, value, extra = null, onclick = null) {
  return el(onclick ? "button" : "div", { class: "stat", type: onclick ? "button" : null, onclick }, [
    el("span", { class: "stat-label", text: label }), value, extra,
  ]);
}

function overview() {
  const s = state.summary;
  if (!s) return skeleton();
  const money = Kit.amounts(s.totals.amounts);
  const change = Kit.delta(s.totals.orders, s.previous.orders);
  const stale = !s.last_price_update || (Date.now() - new Date(s.last_price_update).getTime()) / 864e5 > STALE_DAYS;
  const filterTo = (filter) => () => { state.query = { ...state.query, state: filter, page: 1, q: "" }; state.products = null; setTab("products"); };
  return [
    el("header", { class: "panel-head" }, [
      el("div", {}, [el("h1", { text: s.shop.name }), el("p", { text: T().lead })]),
      el("div", { class: "seg", role: "group" }, [7, 30, 90].map((d) => el("button", {
        type: "button", "aria-pressed": String(state.days === d), text: T().period(d),
        onclick: () => { state.days = d; loadSummary(); },
      }))),
    ]),
    attention(),
    el("section", { class: "stat-strip", style: "--cells:4" }, [
      stat(T().sales, el("span", { class: "stat-value" }, money.length ? [money[0], ...money.slice(1).map((m) => el("small", { text: m }))] : T().noSales)),
      stat(T().ordersStat, el("span", { class: "stat-value", text: Kit.number(s.totals.orders) }),
        change ? el("span", { class: `delta ${change.tone}`, title: T().vsPrev, text: change.text }) : null),
      stat(T().items, el("span", { class: "stat-value", text: Kit.number(s.totals.items) })),
      stat(T().cancelled, el("span", { class: "stat-value", text: Kit.number(s.totals.cancelled) })),
    ]),
    el("div", { class: "grid-2" }, [
      el("section", { class: "card" }, [Kit.chart(s.daily, {
        title: T().chartTitle,
        tooltip: (day) => [T().tipOrders(day.orders), ...Kit.amounts(day.amounts)],
      })]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [el("h2", { text: T().top })]),
        s.top_products.length ? el("div", { class: "rows" }, s.top_products.map((product, index) => el("div", { class: "row rank-row", style: "--cols: auto minmax(0,1fr) auto" }, [
          el("span", { class: "rank", text: String(index + 1) }),
          el("span", { class: "name" }, [el("strong", { text: Kit.lang === "ru" && product.name_ru ? product.name_ru : product.name })]),
          el("strong", { class: "num", text: T().sold(product.quantity) }),
        ]))) : el("p", { class: "empty", text: T().topEmpty }),
      ]),
    ]),
    el("div", { class: "grid-2" }, [
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [el("h2", { text: T().health }), el("button", { type: "button", class: "link", text: `${T().tabs.products} →`, onclick: filterTo("all") })]),
        el("div", { class: "stat-strip is-three", style: "--cells:3; box-shadow:none; background:var(--surface-2)" }, [
          stat(T().onSale, el("span", { class: "stat-value", text: Kit.number(s.products.in_stock) }), null, filterTo("in_stock")),
          stat(T().out, el("span", { class: "stat-value", text: Kit.number(s.products.out) }), null, filterTo("out")),
          stat(T().hidden, el("span", { class: "stat-value", text: Kit.number(s.products.hidden) }), null, filterTo("hidden")),
        ]),
        el("p", { class: "muted", style: "margin:.8rem 0 0" }, [
          `${T().lastUpdate}: `, el("strong", { class: stale ? "" : "", style: stale ? "color:var(--amber)" : "", text: Kit.ago(s.last_price_update) }),
        ]),
      ]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [el("h2", { text: T().shop }),
          el("span", { class: `chip ${s.shop.verified ? "is-good" : "is-off"}` }, [s.shop.verified ? icon("check") : null, s.shop.verified ? T().verified : T().notVerified])]),
        el("dl", { class: "shop-facts" }, [
          ...[[T().phone, s.shop.phone], [T().telegram, s.shop.telegram], [T().address, [s.shop.city, s.shop.address].filter(Boolean).join(", ")], [T().hours, s.shop.work_hours]]
            .flatMap(([label, value]) => [el("dt", { text: label }), el("dd", { text: value || "—" })]),
        ]),
        el("p", { class: "muted", style: "margin:.8rem 0 0; font-size:.9rem", text: T().shopNote }),
      ]),
    ]),
  ];
}

function skeleton() {
  return [el("div", { class: "skeleton", style: "height:4.5rem;margin-bottom:1rem" }), el("div", { class: "skeleton", style: "height:6rem;margin-bottom:1rem" }), el("div", { class: "skeleton", style: "height:14rem" })];
}

// ---------- Orders ----------

async function move(group, status, button) {
  button.disabled = true;
  try {
    const updated = await Kit.api(`${BASE}/groups/${group.id}/status`, { method: "POST", body: { status } });
    state.portal.groups = state.portal.groups.map((entry) => (entry.id === updated.id ? updated : entry));
    Kit.toast(T().saved);
    loadSummary();
  } catch {
    button.disabled = false;
    Kit.toast(T().failed, "bad");
  }
  renderMain();
}

function orderActions(group) {
  const box = el("div", { class: "order-actions" });
  const draw = () => box.replaceChildren(...group.next_statuses.map((status) => el("button", {
    type: "button", class: MAIN.includes(status) ? "primary-button" : "secondary-button", text: T().act[status] || status,
    onclick: (event) => {
      // Handing the parts over cannot be undone by the seller: ask once more.
      if (status !== "COLLECTED") { move(group, status, event.currentTarget); return; }
      box.replaceChildren(
        el("strong", { text: T().confirm }),
        el("button", { type: "button", class: "primary-button", text: T().yes, onclick: (inner) => move(group, status, inner.currentTarget) }),
        el("button", { type: "button", class: "secondary-button", text: T().no, onclick: draw }),
      );
    },
  })));
  draw();
  return box;
}

function orderCard(group) {
  const location = group.location;
  const totals = {};
  group.items.filter((item) => item.status !== "CANCELLED" && item.price != null).forEach((item) => {
    totals[item.currency || "UZS"] = (totals[item.currency || "UZS"] || 0) + Number(item.price) * item.quantity;
  });
  const sum = Kit.amounts(totals);
  return el("article", { class: "order-card" }, [
    el("header", {}, [
      el("div", {}, [el("h3", { text: T().order(group.order_number) }), el("p", { class: "muted", text: `${Kit.when(group.created_at)} · ${T()[group.method]}` })]),
      el("span", { class: `chip ${tone(group.status)}`, text: T().status[group.status] || group.status }),
    ]),
    el("ul", { class: "order-items" }, [
      ...group.items.map((item) => el("li", { class: item.status === "CANCELLED" ? "is-cancelled" : "" }, [
        el("span", { text: `${Kit.lang === "ru" && item.name_ru ? item.name_ru : item.name} × ${item.quantity}` }),
        el("span", { text: item.price != null ? Kit.money(Number(item.price) * item.quantity, item.currency) : "" }),
      ])),
      sum.length ? el("li", { class: "total" }, [el("span", { text: T().total }), el("span", { text: sum.join(" + ") })]) : null,
    ]),
    el("dl", { class: "order-facts" }, [
      el("dt", { text: T().buyer }), el("dd", {}, [group.customer_name, group.customer_phone ? el("a", { href: `tel:${group.customer_phone}`, text: ` · ${group.customer_phone}` }) : null]),
      location ? el("dt", { text: T().place }) : null,
      location ? el("dd", { text: [location.name, location.address].filter(Boolean).join(", ") }) : null,
      group.preferred_date ? el("dt", { text: T().day }) : null,
      group.preferred_date ? el("dd", { text: [Kit.day(group.delivery?.confirmed_date || group.preferred_date), group.delivery?.confirmed_slot || group.time_slot_label].filter(Boolean).join(", ") }) : null,
      group.delivery?.tracking_number ? el("dt", { text: T().tracking }) : null,
      group.delivery?.tracking_number ? el("dd", { text: group.delivery.tracking_number }) : null,
    ]),
    group.next_statuses.length ? orderActions(group) : null,
  ]);
}

function orders() {
  const p = state.portal;
  if (!p) return skeleton();
  const active = p.groups.filter((group) => !FINISHED.includes(group.status));
  const shown = state.orderTab === "active" ? active : p.groups;
  return [
    el("header", { class: "panel-head" }, [
      el("div", {}, [el("h1", { text: T().tabs.orders })]),
      el("div", { class: "seg", role: "group" }, [["active", T().active, active.length], ["all", T().allOrders, p.groups.length]].map(([key, label, count]) => el("button", {
        type: "button", "aria-pressed": String(state.orderTab === key), text: `${label} · ${count}`,
        onclick: () => { state.orderTab = key; renderMain(); },
      }))),
    ]),
    shown.length ? el("div", {}, shown.map(orderCard)) : el("p", { class: "empty", text: state.orderTab === "active" && p.groups.length ? T().noneActive : T().none }),
    el("section", { class: "card", style: "margin-top:1.4rem" }, [
      el("div", { class: "card-head" }, [el("h2", { text: T().places })]),
      ...(p.locations.length ? p.locations.map((location) => el("p", { style: "margin:.3rem 0" }, [
        el("strong", { text: location.name }), ` · ${location.address}`,
        location.work_hours ? el("span", { class: "muted", text: ` · ${T().hours}: ${location.work_hours}` }) : null,
      ])) : [el("p", { class: "muted", text: T().noPlaces })]),
    ]),
  ];
}

// ---------- Products ----------

function stockChip(row) {
  if (!row.is_active) return el("span", { class: "chip is-off" }, [icon("eyeOff"), T().hiddenChip]);
  if (row.stock_qty === 0) return el("span", { class: "chip is-bad", text: T().outChip });
  if (row.stock_qty == null) return el("span", { class: "chip is-good", text: T().inStock });
  return el("span", { class: "chip is-good", text: T().qty(row.stock_qty) });
}

async function saveProduct(row, body, message = T().saved) {
  try {
    const updated = await Kit.api(`${BASE}/products/${row.offer_id}`, { method: "PATCH", body });
    state.products.items = state.products.items.map((item) => (item.offer_id === updated.offer_id ? updated : item));
    state.editing = null;
    Kit.toast(message);
    loadSummary();
    renderMain();
    return null;
  } catch (error) {
    return error.code === "duplicate" ? T().duplicate : error.status === 422 ? T().badPrice : T().failed;
  }
}

function editForm(row) {
  const price = el("input", { type: "number", inputmode: "decimal", min: "0", step: "any", value: row.price != null ? String(Number(row.price)) : "", "aria-label": T().price });
  const stock = el("input", { type: "number", inputmode: "numeric", min: "0", step: "1", value: row.stock_qty != null ? String(row.stock_qty) : "", placeholder: T().stockHint, "aria-label": T().stock });
  const error = el("p", { class: "edit-error", role: "alert", hidden: true });
  const save = async (event) => {
    event.preventDefault();
    const body = {};
    if (price.value.trim()) {
      const value = Number(price.value.replace(",", "."));
      if (!(value > 0)) { error.textContent = T().badPrice; error.hidden = false; return; }
      body.price = value;
    }
    if (stock.value.trim()) body.stock_qty = Math.max(0, Math.round(Number(stock.value)));
    else if (row.stock_qty != null) body.clear_stock = true;
    const button = event.submitter || form.querySelector("[type=submit]");
    button.disabled = true;
    const problem = await saveProduct(row, body);
    if (problem) { error.textContent = problem; error.hidden = false; button.disabled = false; }
  };
  const form = el("form", { class: "edit-row", onsubmit: save }, [
    el("label", {}, [`${T().price} (${row.currency === "USD" ? "$" : Kit.lang === "uz" ? "so‘m" : "сум"})`, price]),
    el("label", {}, [T().stock, stock]),
    el("button", { type: "button", class: "small-button", onclick: () => { stock.value = "0"; stock.focus(); } }, [icon("out"), T().markOut]),
    el("div", { class: "edit-actions" }, [
      el("button", { type: "button", class: "secondary-button", text: T().cancel, onclick: () => { state.editing = null; renderMain(); } }),
      el("button", { type: "submit", class: "primary-button", text: T().save }),
    ]),
    error,
  ]);
  setTimeout(() => price.focus(), 0);
  return form;
}

function productRow(row) {
  const name = Kit.lang === "ru" && row.name_ru ? row.name_ru : row.name;
  const codes = [row.brand, row.sku || row.article].filter(Boolean).join(" · ");
  return el("div", { class: `row product-row${row.is_active ? "" : " is-hidden-offer"}` }, [
    el("div", { class: "name" }, [
      el("strong", {}, [el("a", { href: `/part/${encodeURIComponent(row.product_id)}`, target: "_blank", rel: "noopener", text: name, style: "text-decoration:none" })]),
      el("small", { text: [codes, row.updated_at ? `${T().updated} ${Kit.ago(row.updated_at)}` : null].filter(Boolean).join(" · ") }),
    ]),
    el("span", { class: "num price", text: Kit.money(row.price, row.currency) }),
    el("span", { class: "num stock-cell" }, [stockChip(row)]),
    el("div", { class: "actions" }, [
      el("button", { type: "button", class: "small-button", onclick: () => { state.editing = row.offer_id; renderMain(); } }, [icon("edit"), T().edit]),
      el("button", {
        type: "button", class: "icon-button", title: row.is_active ? T().hide : T().show, "aria-label": `${row.is_active ? T().hide : T().show}: ${name}`,
        onclick: async (event) => {
          event.currentTarget.disabled = true;
          const problem = await saveProduct(row, { is_active: !row.is_active }, row.is_active ? T().hiddenDone : T().shownDone);
          if (problem) { Kit.toast(problem, "bad"); event.currentTarget.disabled = false; }
        },
      }, [icon(row.is_active ? "eyeOff" : "eye")]),
    ]),
    state.editing === row.offer_id ? editForm(row) : null,
  ]);
}

const refreshProducts = Kit.debounce(() => { state.query.page = 1; loadProducts(); }, 300);

function products() {
  const page = state.products;
  const counts = page?.counts || state.summary?.products || {};
  const search = el("input", { type: "search", value: state.query.q, placeholder: T().search, "aria-label": T().search, oninput: (event) => { state.query.q = event.target.value; refreshProducts(); } });
  const head = [
    el("header", { class: "panel-head" }, [
      el("div", {}, [el("h1", { text: T().tabs.products }), el("p", { text: T().newProducts })]),
    ]),
    el("div", { class: "toolbar" }, [
      el("label", { class: "search-field" }, [icon("search"), search]),
      el("div", { class: "seg", role: "group" }, [["all", T().all], ["in_stock", T().onSale], ["out", T().out], ["hidden", T().hidden]].map(([key, label]) => el("button", {
        type: "button", "aria-pressed": String(state.query.state === key), text: counts[key] != null ? `${label} · ${Kit.number(counts[key])}` : label,
        onclick: () => { state.query.state = key; state.query.page = 1; loadProducts(); },
      }))),
      el("select", { "aria-label": "Sort", onchange: (event) => { state.query.sort = event.target.value; state.query.page = 1; loadProducts(); } },
        [["name", T().sortName], ["price", T().sortPrice], ["stock", T().sortStock], ["updated", T().sortUpdated]].map(([key, label]) => el("option", { value: key, selected: state.query.sort === key, text: label }))),
    ]),
  ];
  if (!page) return [...head, el("div", { class: "skeleton", style: "height:20rem" })];
  const list = page.items.length ? el("section", { class: "card" }, [
    el("div", { class: "rows" }, [
      el("div", { class: "row row-head product-row" }, [el("span", { text: T().colProduct }), el("span", { class: "num", text: T().colPrice }), el("span", { class: "num", text: T().colStock }), el("span", {})]),
      ...page.items.map(productRow),
    ]),
    page.pages > 1 ? el("div", { class: "pager" }, [
      el("span", { text: T().page(page.page, page.pages, page.total) }),
      el("div", {}, [
        el("button", { type: "button", class: "small-button", disabled: page.page <= 1, text: T().prev, onclick: () => { state.query.page = page.page - 1; loadProducts(); window.scrollTo(0, 0); } }),
        el("button", { type: "button", class: "small-button", disabled: page.page >= page.pages, text: T().next, onclick: () => { state.query.page = page.page + 1; loadProducts(); window.scrollTo(0, 0); } }),
      ]),
    ]) : null,
  ]) : el("p", { class: "empty" }, [el("strong", { text: T().noProducts }), T().noProductsSub]);
  return [...head, list];
}

// ---------- Logging in ----------

function field(label, input) { return el("label", { class: "auth-field" }, [el("span", { text: label }), input]); }
function passwordInput(attrs) {
  const input = el("input", { type: "password", maxlength: "200", required: true, ...attrs });
  const toggle = el("button", { type: "button", class: "icon-button auth-eye", "aria-label": T().showPassword, "aria-pressed": "false", onclick: () => {
    const shown = input.type === "text";
    input.type = shown ? "password" : "text";
    toggle.setAttribute("aria-pressed", String(!shown));
    toggle.replaceChildren(icon(shown ? "eye" : "eyeOff"));
  } }, [icon("eye")]);
  return [input, el("span", { class: "auth-password" }, [input, toggle])];
}

function loginView() {
  const login = el("input", { type: "text", autocomplete: "username", autocapitalize: "none", spellcheck: "false", maxlength: "64", required: true });
  const [password, passwordBox] = passwordInput({ autocomplete: "current-password" });
  const error = el("p", { class: "edit-error", role: "alert", hidden: true });
  setTimeout(() => login.focus(), 0);
  return el("form", {
    class: "auth-card",
    onsubmit: async (event) => {
      event.preventDefault();
      const button = event.submitter;
      button.disabled = true;
      error.hidden = true;
      try {
        state.me = await Kit.api(`${AUTH}/login`, { method: "POST", body: { login: login.value.trim(), password: password.value } });
        state.lastPassword = state.me.must_change_password ? password.value : null;
        start();
      } catch (problem) {
        error.textContent = problem.status === 429 ? T().tooMany : problem.status === 401 ? T().wrongLogin : T().loadFailed;
        error.hidden = false;
        button.disabled = false;
        password.select();
      }
    },
  }, [
    el("h1", { text: T().panelTitle }),
    el("p", { class: "muted", text: T().loginLead }),
    field(T().loginLabel, login),
    field(T().passwordLabel, passwordBox),
    error,
    el("button", { type: "submit", class: "primary-button", text: T().signIn }),
  ]);
}

function passwordView(first) {
  const knowCurrent = first && state.lastPassword;
  const [current, currentBox] = passwordInput({ autocomplete: "current-password" });
  const [fresh, freshBox] = passwordInput({ autocomplete: "new-password", minlength: "8" });
  const [repeat, repeatBox] = passwordInput({ autocomplete: "new-password", minlength: "8" });
  if (knowCurrent) current.required = false;
  const error = el("p", { class: "edit-error", role: "alert", hidden: true });
  setTimeout(() => (knowCurrent ? fresh : current).focus(), 0);
  return el("form", {
    class: "auth-card",
    onsubmit: async (event) => {
      event.preventDefault();
      const fail = (message) => { error.textContent = message; error.hidden = false; };
      if (fresh.value.length < 8) return fail(T().short);
      if (fresh.value !== repeat.value) return fail(T().mismatch);
      const button = event.submitter;
      button.disabled = true;
      try {
        state.me = await Kit.api(`${AUTH}/password`, { method: "POST", body: { current_password: knowCurrent ? state.lastPassword : current.value, new_password: fresh.value } });
        state.lastPassword = null;
        Kit.toast(T().passwordSaved);
        start();
      } catch (problem) {
        button.disabled = false;
        fail(problem.code === "password_same" ? T().same : problem.code === "password_short" ? T().short
          : problem.status === 401 ? T().wrongCurrent : problem.status === 429 ? T().tooMany : T().failed);
      }
    },
  }, [
    el("h1", { text: first ? T().firstTitle : T().changePassword }),
    el("p", { class: "muted", text: first ? T().firstLead : T().changeLead }),
    knowCurrent ? null : field(T().currentPassword, currentBox),
    field(T().newPassword, freshBox),
    field(T().repeatPassword, repeatBox),
    error,
    el("button", { type: "submit", class: "primary-button", text: T().savePassword }),
    first ? null : el("button", { type: "button", class: "secondary-button", text: T().back, onclick: () => { state.auth = "in"; render(); } }),
  ]);
}

async function logout() {
  await nativeFetch(`${AUTH}/logout`, { method: "POST" });
  Object.assign(state, { auth: "login", me: null, summary: null, portal: null, products: null, editing: null, error: null });
  render();
}

// ---------- Page ----------

function renderMain() {
  const main = $("#seller-content");
  if (state.auth !== "in") {
    main.replaceChildren(state.auth === "login" ? loginView() : state.auth === "change" ? passwordView(true)
      : state.auth === "password" ? passwordView(false) : el("div", { class: "skeleton", style: "height:16rem;max-width:26rem;margin:2rem auto" }));
    return;
  }
  const focused = document.activeElement?.type === "search";
  const content = [].concat(state.error && !state.summary ? [el("p", { class: "panel-error", role: "alert", text: state.error })]
    : state.tab === "orders" ? orders() : state.tab === "products" ? products() : overview());
  if (state.summary && !state.summary.on_site) content.unshift(el("p", { class: "panel-error", role: "status", text: T().offSite }));
  main.replaceChildren(...[].concat(content));
  if (focused) { const input = main.querySelector("input[type=search]"); input?.focus(); input?.setSelectionRange(input.value.length, input.value.length); }
}

function render() {
  document.documentElement.lang = Kit.lang;
  document.querySelectorAll("[data-lang]").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.lang === Kit.lang)));
  const signedIn = state.auth === "in";
  $("#seller-tabs").hidden = !signedIn;
  $("#seller-account").replaceChildren(...(signedIn || state.auth === "password" ? [
    el("button", { type: "button", class: "text-button", title: T().changePassword, onclick: () => { state.auth = "password"; render(); } }, [icon("edit"), el("span", { class: "hide-phone", text: T().changePassword })]),
    el("button", { type: "button", class: "text-button", onclick: logout }, [icon("logout"), el("span", { text: T().logout })]),
  ] : []));
  if (!signedIn) { document.title = `${T().panelTitle} · MegaParts`; renderMain(); return; }
  document.title = `${state.summary?.shop.name || "MegaParts"} · ${T().tabs[state.tab]}`;
  const open = state.portal ? state.portal.groups.filter((group) => !FINISHED.includes(group.status)).length : state.summary?.open_orders || 0;
  $("#seller-tabs").replaceChildren(...["overview", "orders", "products"].map((tab) => el("button", {
    type: "button", role: "tab", "aria-selected": String(state.tab === tab), onclick: () => setTab(tab),
  }, [icon(tab === "overview" ? "home" : tab), T().tabs[tab], tab === "orders" && open ? el("span", { class: "nav-badge", text: String(open) }) : null])));
  renderMain();
}

document.querySelectorAll("[data-lang]").forEach((button) => button.addEventListener("click", () => { Kit.setLang(button.dataset.lang); render(); }));
window.addEventListener("hashchange", () => { const tab = location.hash.slice(1); if (["orders", "products"].includes(tab) && tab !== state.tab) setTab(tab); });
async function start() {
  try {
    state.me = state.me || await Kit.api(`${AUTH}/me`);
    state.auth = state.me.must_change_password ? "change" : "in";
  } catch (error) {
    state.auth = error.status === 401 ? "login" : "in";
  }
  render();
  if (state.auth !== "in") return;
  loadSummary();
  loadOrders();
  if (state.tab === "products") loadProducts();
}

start();
// New orders arrive while the page is open on the counter.
setInterval(() => { if (state.auth === "in" && document.visibilityState === "visible" && state.editing === null) { loadOrders(); loadSummary(); } }, 60000);
