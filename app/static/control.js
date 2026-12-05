// The owner's control panel: the whole business on one page (app/panels.py plus the existing
// admin endpoints for orders, sellers, applications and customers).
const { el, icon } = Kit;
const STALE_DAYS = 14;

const TEXT = {
  uz: {
    sub: "Boshqaruv paneli",
    nav: { overview: "Bosh sahifa", orders: "Buyurtmalar", sellers: "Sotuvchilar", applications: "Arizalar", products: "Mahsulotlar", customers: "Mijozlar", tools: "Asboblar" },
    logout: "Chiqish", toSite: "Saytga o‘tish",
    period: { 1: "Bugun", 7: "7 kun", 30: "30 kun", 90: "90 kun" },
    overviewLead: "Bugungi holat va nimaga e’tibor berish kerakligi.",
    sales: "Sotuv", orders: "Buyurtmalar", openOrders: "Ochiq buyurtmalar", newCustomers: "Yangi mijozlar", vsPrev: "oldingi davrga nisbatan",
    late: (n) => `${n} tasi 2 kundan ortiq`, ofTotal: (n) => `jami ${Kit.number(n)}`,
    chartTitle: "Kunlik buyurtmalar", tipOrders: (n) => `${n} ta buyurtma`,
    topSellers: "Eng faol sotuvchilar", topProducts: "Ko‘p sotilgan mahsulotlar", noSales: "Bu davrda sotuv bo‘lmadi.",
    ordersN: (n) => `${n} ta buyurtma`, sold: (n) => `${n} dona`,
    site: "Sayt holati", sellersActive: "Faol sotuvchilar", productsOnSale: "Sotuvdagi mahsulotlar", productsOut: "Tugagan", productsHidden: "Yashirilgan", customers: "Mijozlar", searches: "Qidiruvlar", noResults: "natijasiz",
    changes: "Sotuvchilarning so‘nggi o‘zgarishlari", noChanges: "Hali hech kim narx yoki qoldiqni o‘zgartirmadi.",
    field: { price: "narx", stock_qty: "qoldiq", is_active: "saytda" }, by: { SELLER: "sotuvchi", STAFF: "jamoa" },
    yes: "ko‘rinadi", no: "yashirilgan", unknown: "bor (soni yo‘q)",
    attnLate: (n) => `${n} ta buyurtma 2 kundan beri kutmoqda`, attnLateSub: "Sotuvchiga qo‘ng‘iroq qiling",
    attnOpen: (n) => `${n} ta ochiq buyurtma`, attnOpenSub: "Sotuvchilar bajarmoqda",
    attnApps: (n) => `${n} ta yangi sotuvchi arizasi`, attnAppsSub: "Bog‘laning va saytga qo‘shing",
    attnStale: (names) => `Narxlari eskirgan: ${names}`, attnStaleSub: `${STALE_DAYS} kundan beri yangilanmagan`,
    attnRequests: (n) => `${n} ta detal so‘rovi`, attnRequestsSub: "Xaridorlar topa olmagan detallar",
    allClear: "Hammasi joyida: kutayotgan ish yo‘q.",
    // Orders
    ordersLead: "Barcha buyurtmalar, har bir sotuvchining qismi alohida.", deliverySettings: "Yetkazib berish sozlamalari",
    openTab: "Ochiq", allTab: "Hammasi", searchOrders: "Raqam, ism yoki telefon", noOrders: "Buyurtma topilmadi.",
    order: (n) => `Buyurtma ${n}`, PICKUP: "O‘zi olib ketadi", DELIVERY: "Yetkazib berish", total: "Jami", address: "Manzil",
    setStatus: "Holatni o‘zgartirish", apply: "Saqlash",
    status: { PREPARING: "Tayyorlanmoqda", READY_FOR_PICKUP: "Olib ketishga tayyor", COLLECTED: "Olib ketildi", PICKUP_DELAYED: "Kechikmoqda", CANCELLED: "Bekor qilindi", ORDER_PLACED: "Yangi", PROCESSING: "Qabul qilindi", PREPARING_SHIPMENT: "Tayyorlanmoqda", READY_FOR_COURIER: "Kuryerni kutmoqda", PICKED_UP: "Kuryer oldi", IN_TRANSIT: "Yo‘lda", ARRIVING: "Yetib bormoqda", DELIVERED: "Yetkazildi", DELIVERY_FAILED: "Yetkazilmadi", OPEN: "Ochiq", COMPLETED: "Yakunlangan" },
    // Sellers
    sellersLead: "Har bir sotuvchi: mahsulotlari, sotuvi va paneli.", addSeller: "Sotuvchi qo‘shish",
    colSeller: "Sotuvchi", colProducts: "Mahsulotlar", colPrices: "Narxlar", colSales: "Sotuv (30 kun)", colOpen: "Ochiq",
    active: "Faol", inactive: "O‘chirilgan", verified: "Tasdiqlangan", stale: "Eskirgan",
    outN: (n) => `${n} tugagan`, hiddenN: (n) => `${n} yashirilgan`,
    details: "Batafsil", close: "Yopish", productsOf: "Mahsulotlari",
    name: "Nomi", phone: "Telefon", telegram: "Telegram", city: "Shahar", addressField: "Manzil", hours: "Ish vaqti",
    save: "Saqlash", cancel: "Bekor qilish", saved: "Saqlandi",
    deactivate: "Saytdan o‘chirish", activate: "Saytda yoqish", deactivated: "Sotuvchi saytdan o‘chirildi", activated: "Sotuvchi yana saytda",
    access: "Panelga kirish", loginLabel: "Login", noAccess: "Kirish yo‘q", createLogin: "Kirish yaratish",
    lastLogin: "oxirgi kirish", neverLoggedIn: "hali kirmagan", resetPassword: "Parolni tiklash", removeAccess: "Kirishni o‘chirish",
    resetWarn: "Yangi vaqtinchalik parol yaratiladi, sotuvchining hozirgi kirishi tugaydi. Davom etasizmi?",
    removeWarn: "Sotuvchi panelga kira olmaydi. Davom etasizmi?", removed: "Kirish o‘chirildi",
    loginHint: "Lotin harflari, raqam, nuqta yoki chiziqcha (kamida 3 ta).",
    credentials: "Sotuvchiga yuboring", panelAddress: "Panel manzili", tempPasswordLabel: "Vaqtinchalik parol",
    credentialsNote: "Parol faqat hozir ko‘rinadi. Sotuvchi birinchi kirishda o‘z parolini o‘rnatadi — uni siz ham bilmaysiz.",
    copyMessage: "Xabarni nusxalash", copiedMessage: "Xabar nusxalandi",
    message: (url, login, password) => `MegaParts sotuvchi paneli\n${url}\nLogin: ${login}\nVaqtinchalik parol: ${password}\nBirinchi kirishda o‘z parolingizni o‘rnatasiz.`,
    loginTaken: "Bu login boshqa sotuvchida bor.", loginInvalid: "Login noto‘g‘ri: lotin harflari, raqam, nuqta yoki chiziqcha.",
    priceList: "Narx ro‘yxatini yuklash", sellerChanges: "So‘nggi o‘zgarishlar",
    newSellerName: "Do‘kon nomi", created: "Sotuvchi qo‘shildi",
    // Applications
    appsLead: "“Saytda soting” sahifasidan kelgan arizalar.", noApps: "Hozircha ariza yo‘q.", noAppsSub: "Yangi ariza kelsa, shu yerda ko‘rinadi.",
    appStatus: { NEW: "Yangi", CONTACTED: "Bog‘lanildi", ONBOARDED: "Sotuvchi bo‘ldi", DECLINED: "Rad etildi" },
    markContacted: "Bog‘landim", onboard: "Sotuvchi qilish", decline: "Rad etish", cars: "Mashinalar", note: "Izoh", contact: "Aloqa",
    onboarded: "Sotuvchi yaratildi: endi panel havolasini yuboring",
    // Products
    productsLead: "Saytdagi barcha mahsulotlar. Narx va qoldiqni shu yerda tuzatish mumkin.",
    allSellers: "Barcha sotuvchilar", search: "Nomi, artikul yoki kod",
    sortName: "Nomi bo‘yicha", sortPrice: "Narxi bo‘yicha", sortStock: "Qoldiq bo‘yicha", sortUpdated: "Yangilangan vaqti",
    all: "Hammasi", onSale: "Sotuvda", out: "Tugagan", hidden: "Yashirilgan",
    colProduct: "Mahsulot", colPrice: "Narx", colStock: "Qoldiq",
    inStock: "Bor", outChip: "Tugagan", qty: (n) => `${Kit.number(n)} dona`, hiddenChip: "Yashirilgan",
    edit: "O‘zgartirish", hide: "Yashirish", show: "Ko‘rsatish", priceLabel: "Narx", stockLabel: "Qoldiq (dona)", stockHint: "bo‘sh = bor", markOut: "Tugadi",
    hiddenDone: "Mahsulot saytdan yashirildi", shownDone: "Mahsulot yana saytda", updated: "yangilandi",
    noProducts: "Hech narsa topilmadi.", page: (p, n, t) => `${p}/${n}-sahifa · ${Kit.number(t)} ta`, prev: "Oldingi", next: "Keyingi",
    catalogEditor: "Katalogda ochish",
    // Customers
    customersLead: "Ro‘yxatdan o‘tgan xaridorlar.", searchCustomers: "Ism yoki telefon", noCustomers: "Mijoz topilmadi.",
    colCustomer: "Mijoz", colJoined: "Ro‘yxatdan o‘tgan", colLogin: "Oxirgi kirish", colOrders: "Buyurtma",
    phoneOk: "Tasdiqlangan", resetPassword: "Parolni tiklash", resetConfirm: "Mijozning barcha kirishlari tugaydi va vaqtinchalik parol beriladi. Davom etasizmi?",
    tempPassword: (p) => `Vaqtinchalik parol: ${p} — mijozga ayting`,
    // Tools
    toolsLead: "Katalog va qidiruv bilan ishlash uchun maxsus sahifalar.",
    tools: [
      ["/admin/catalog", "products", "Katalog muharriri", "Mahsulot kartochkalari, nomlar, mosliklar"],
      ["/admin/suppliers", "sellers", "Narx ro‘yxatlari importi", "Sotuvchi Excel faylini yuklash va tekshirish"],
      ["/admin/delivery", "orders", "Yetkazib berish", "Kunlar, vaqt oraliqlari, topshirish joylari, kuryer"],
      ["/admin/requests", "applications", "So‘rovlar", "Bronlar, detal so‘rovlari, moslik shikoyatlari"],
      ["/admin/search-analytics", "search", "Qidiruv analitikasi", "Nima qidirilyapti va nima topilmayapti"],
      ["/admin/oem", "tools", "OEM kodlar", "Original raqamlarni tekshirish"],
      ["/admin/crossref", "link", "Kross-referens", "Analoglar va almashtiriladigan detallar"],
      ["/admin/part-names", "edit", "Detal nomlari", "O‘zbekcha va ruscha nomlar lug‘ati"],
      ["/admin/vin", "search", "VIN", "VIN bo‘yicha mashina aniqlash"],
      ["/admin/customers", "customers", "Mijozlar (eski sahifa)", "Batafsil mijozlar ro‘yxati"],
    ],
    failed: "Saqlanmadi. Qayta urinib ko‘ring.", loadFailed: "Yuklanmadi. Sahifani yangilang.", badPrice: "Narxni to‘g‘ri kiriting.", duplicate: "Bu mahsulot yangiroq narx ro‘yxatida allaqachon bor.", exists: "Bunday nomli sotuvchi allaqachon bor.",
  },
  ru: {
    sub: "Панель управления",
    nav: { overview: "Главная", orders: "Заказы", sellers: "Продавцы", applications: "Заявки", products: "Товары", customers: "Клиенты", tools: "Инструменты" },
    logout: "Выйти", toSite: "Открыть сайт",
    period: { 1: "Сегодня", 7: "7 дней", 30: "30 дней", 90: "90 дней" },
    overviewLead: "Что происходит сейчас и на что обратить внимание.",
    sales: "Продажи", orders: "Заказы", openOrders: "Открытые заказы", newCustomers: "Новые клиенты", vsPrev: "к прошлому периоду",
    late: (n) => `из них ${n} дольше 2 дней`, ofTotal: (n) => `всего ${Kit.number(n)}`,
    chartTitle: "Заказы по дням", tipOrders: (n) => `заказов: ${n}`,
    topSellers: "Самые активные продавцы", topProducts: "Хиты продаж", noSales: "За этот период продаж не было.",
    ordersN: (n) => `заказов: ${n}`, sold: (n) => `${n} шт`,
    site: "Состояние сайта", sellersActive: "Активные продавцы", productsOnSale: "Товары в продаже", productsOut: "Нет в наличии", productsHidden: "Скрыто", customers: "Клиенты", searches: "Поиски", noResults: "без результата",
    changes: "Последние изменения продавцов", noChanges: "Пока никто не менял цены или остатки.",
    field: { price: "цена", stock_qty: "остаток", is_active: "на сайте" }, by: { SELLER: "продавец", STAFF: "команда" },
    yes: "виден", no: "скрыт", unknown: "есть (без количества)",
    attnLate: (n) => `Заказы ждут больше 2 дней: ${n}`, attnLateSub: "Позвоните продавцу",
    attnOpen: (n) => `Открытые заказы: ${n}`, attnOpenSub: "Продавцы выполняют",
    attnApps: (n) => `Новые заявки продавцов: ${n}`, attnAppsSub: "Свяжитесь и добавьте на сайт",
    attnStale: (names) => `Устаревшие цены: ${names}`, attnStaleSub: `Не обновлялись больше ${STALE_DAYS} дней`,
    attnRequests: (n) => `Запросы деталей: ${n}`, attnRequestsSub: "Детали, которые покупатели не нашли",
    allClear: "Всё в порядке: ожидающих дел нет.",
    ordersLead: "Все заказы, часть каждого продавца отдельно.", deliverySettings: "Настройки доставки",
    openTab: "Открытые", allTab: "Все", searchOrders: "Номер, имя или телефон", noOrders: "Заказы не найдены.",
    order: (n) => `Заказ ${n}`, PICKUP: "Самовывоз", DELIVERY: "Доставка", total: "Итого", address: "Адрес",
    setStatus: "Изменить статус", apply: "Сохранить",
    status: { PREPARING: "Готовится", READY_FOR_PICKUP: "Готово к выдаче", COLLECTED: "Выдано", PICKUP_DELAYED: "Задерживается", CANCELLED: "Отменён", ORDER_PLACED: "Новый", PROCESSING: "Принят", PREPARING_SHIPMENT: "Готовится", READY_FOR_COURIER: "Ждёт курьера", PICKED_UP: "У курьера", IN_TRANSIT: "В пути", ARRIVING: "Прибывает", DELIVERED: "Доставлен", DELIVERY_FAILED: "Не доставлен", OPEN: "Открыт", COMPLETED: "Завершён" },
    sellersLead: "Каждый продавец: товары, продажи и его панель.", addSeller: "Добавить продавца",
    colSeller: "Продавец", colProducts: "Товары", colPrices: "Цены", colSales: "Продажи (30 дн.)", colOpen: "Открыто",
    active: "Активен", inactive: "Отключён", verified: "Проверен", stale: "Устарели",
    outN: (n) => `${n} нет в наличии`, hiddenN: (n) => `${n} скрыто`,
    details: "Подробнее", close: "Закрыть", productsOf: "Товары",
    name: "Название", phone: "Телефон", telegram: "Telegram", city: "Город", addressField: "Адрес", hours: "Часы работы",
    save: "Сохранить", cancel: "Отмена", saved: "Сохранено",
    deactivate: "Отключить на сайте", activate: "Включить на сайте", deactivated: "Продавец отключён", activated: "Продавец снова на сайте",
    access: "Вход в панель", loginLabel: "Логин", noAccess: "Нет входа", createLogin: "Создать вход",
    lastLogin: "последний вход", neverLoggedIn: "ещё не входил", resetPassword: "Сбросить пароль", removeAccess: "Отключить вход",
    resetWarn: "Будет создан новый временный пароль, текущий вход продавца завершится. Продолжить?",
    removeWarn: "Продавец не сможет войти в панель. Продолжить?", removed: "Вход отключён",
    loginHint: "Латинские буквы, цифры, точка или дефис (не меньше 3).",
    credentials: "Отправьте продавцу", panelAddress: "Адрес панели", tempPasswordLabel: "Временный пароль",
    credentialsNote: "Пароль виден только сейчас. При первом входе продавец установит свой пароль — его не будете знать даже вы.",
    copyMessage: "Скопировать сообщение", copiedMessage: "Сообщение скопировано",
    message: (url, login, password) => `Панель продавца MegaParts\n${url}\nЛогин: ${login}\nВременный пароль: ${password}\nПри первом входе вы установите свой пароль.`,
    loginTaken: "Этот логин уже у другого продавца.", loginInvalid: "Неверный логин: латинские буквы, цифры, точка или дефис.",
    priceList: "Загрузить прайс-лист", sellerChanges: "Последние изменения",
    newSellerName: "Название магазина", created: "Продавец добавлен",
    appsLead: "Заявки со страницы «Продавайте у нас».", noApps: "Заявок пока нет.", noAppsSub: "Новые заявки появятся здесь.",
    appStatus: { NEW: "Новая", CONTACTED: "Связались", ONBOARDED: "Стал продавцом", DECLINED: "Отклонена" },
    markContacted: "Связался", onboard: "Сделать продавцом", decline: "Отклонить", cars: "Машины", note: "Комментарий", contact: "Контакт",
    onboarded: "Продавец создан: теперь отправьте ему ссылку на панель",
    productsLead: "Все товары на сайте. Цену и остаток можно поправить здесь.",
    allSellers: "Все продавцы", search: "Название, артикул или код",
    sortName: "По названию", sortPrice: "По цене", sortStock: "По остатку", sortUpdated: "По дате обновления",
    all: "Все", onSale: "В продаже", out: "Нет в наличии", hidden: "Скрыто",
    colProduct: "Товар", colPrice: "Цена", colStock: "Остаток",
    inStock: "Есть", outChip: "Нет в наличии", qty: (n) => `${Kit.number(n)} шт`, hiddenChip: "Скрыт",
    edit: "Изменить", hide: "Скрыть", show: "Показать", priceLabel: "Цена", stockLabel: "Остаток (шт)", stockHint: "пусто = есть", markOut: "Закончился",
    hiddenDone: "Товар скрыт с сайта", shownDone: "Товар снова на сайте", updated: "обновлено",
    noProducts: "Ничего не найдено.", page: (p, n, t) => `Стр. ${p} из ${n} · ${Kit.number(t)}`, prev: "Назад", next: "Дальше",
    catalogEditor: "Открыть в каталоге",
    customersLead: "Зарегистрированные покупатели.", searchCustomers: "Имя или телефон", noCustomers: "Клиенты не найдены.",
    colCustomer: "Клиент", colJoined: "Регистрация", colLogin: "Последний вход", colOrders: "Заказы",
    phoneOk: "Подтверждён", resetPassword: "Сбросить пароль", resetConfirm: "Все входы клиента завершатся, будет выдан временный пароль. Продолжить?",
    tempPassword: (p) => `Временный пароль: ${p} — сообщите клиенту`,
    toolsLead: "Специальные страницы для работы с каталогом и поиском.",
    tools: [
      ["/admin/catalog", "products", "Редактор каталога", "Карточки товаров, названия, применимость"],
      ["/admin/suppliers", "sellers", "Импорт прайс-листов", "Загрузка и проверка Excel-файлов продавцов"],
      ["/admin/delivery", "orders", "Доставка", "Дни, интервалы, точки выдачи, курьер"],
      ["/admin/requests", "applications", "Запросы", "Брони, запросы деталей, жалобы на применимость"],
      ["/admin/search-analytics", "search", "Аналитика поиска", "Что ищут и что не находят"],
      ["/admin/oem", "tools", "OEM-коды", "Проверка оригинальных номеров"],
      ["/admin/crossref", "link", "Кросс-референс", "Аналоги и взаимозаменяемые детали"],
      ["/admin/part-names", "edit", "Названия деталей", "Словарь узбекских и русских названий"],
      ["/admin/vin", "search", "VIN", "Определение машины по VIN"],
      ["/admin/customers", "customers", "Клиенты (старая страница)", "Подробный список клиентов"],
    ],
    failed: "Не сохранилось. Попробуйте ещё раз.", loadFailed: "Не загрузилось. Обновите страницу.", badPrice: "Введите правильную цену.", duplicate: "Этот товар уже есть в более новом прайс-листе.", exists: "Продавец с таким названием уже есть.",
  },
};
const T = () => TEXT[Kit.lang];
const SECTIONS = ["overview", "orders", "sellers", "applications", "products", "customers", "tools"];
const NAV_ICON = { overview: "home", orders: "orders", sellers: "sellers", applications: "applications", products: "products", customers: "customers", tools: "tools" };
const GROUP_STATUSES = {
  PICKUP: ["PREPARING", "READY_FOR_PICKUP", "PICKUP_DELAYED", "COLLECTED", "CANCELLED"],
  DELIVERY: ["ORDER_PLACED", "PROCESSING", "PREPARING_SHIPMENT", "READY_FOR_COURIER", "PICKED_UP", "IN_TRANSIT", "ARRIVING", "DELIVERED", "DELIVERY_FAILED", "CANCELLED"],
};
const FINISHED = ["COLLECTED", "DELIVERED", "CANCELLED"];
const tone = (status) => (["CANCELLED", "PICKUP_DELAYED", "DELIVERY_FAILED", "DECLINED"].includes(status) ? "is-bad" : ["COLLECTED", "DELIVERED", "COMPLETED", "ONBOARDED"].includes(status) ? "is-done" : ["READY_FOR_PICKUP", "READY_FOR_COURIER", "ARRIVING"].includes(status) ? "is-good" : status === "NEW" ? "is-warn" : "");

const sectionFromHash = () => { const hash = location.hash.slice(1); return SECTIONS.includes(hash) ? hash : "overview"; };
const state = {
  section: sectionFromHash(), days: 7, overview: null, error: null,
  orders: null, orderTab: "open", orderQ: "",
  sellers: null, openSeller: null, sellerChanges: {}, addingSeller: false, credentials: {},
  applications: null,
  products: null, productQuery: { supplier_id: "", q: "", state: "all", sort: "name", page: 1 }, editing: null,
  customers: null, customerQ: "",
};
const $ = (selector) => document.querySelector(selector);
const go = (section) => { if (section === "overview") { history.replaceState(null, "", location.pathname); onRoute(); } else location.hash = section; };
const productName = (row) => (Kit.lang === "ru" && row.name_ru ? row.name_ru : row.name);
const failed = (error) => (error.code === "duplicate" ? T().duplicate : error.status === 409 ? T().exists : error.status === 422 ? T().badPrice : T().failed);

// ---------- Loading ----------

async function load(key, url, after = null) {
  try {
    state[key] = await Kit.api(url);
    state.error = null;
    after?.();
  } catch (error) {
    if (error.status !== 401) state.error = T().loadFailed;
  }
  renderNav();
  if (["overview", "orders", "sellers", "applications", "products", "customers"].includes(state.section)) renderMain();
}
const loadOverview = () => load("overview", `/api/admin/panel/overview?days=${state.days}`);
const loadOrders = () => load("orders", `/api/admin/fulfillment/orders?limit=200${state.orderQ.trim() ? `&q=${encodeURIComponent(state.orderQ.trim())}` : ""}`);
const loadSellers = () => load("sellers", "/api/admin/panel/sellers?days=30");
const loadApplications = () => load("applications", "/api/admin/seller-applications");
const loadCustomers = () => load("customers", `/api/admin/customers${state.customerQ.trim() ? `?q=${encodeURIComponent(state.customerQ.trim())}` : ""}`);
function loadProducts() {
  const query = state.productQuery;
  const params = new URLSearchParams({ state: query.state, sort: query.sort, page: String(query.page) });
  if (query.supplier_id) params.set("supplier_id", query.supplier_id);
  if (query.q.trim()) params.set("q", query.q.trim());
  return load("products", `/api/admin/panel/products?${params}`);
}

function onRoute() {
  state.section = sectionFromHash();
  state.editing = null;
  if (state.section === "orders" && !state.orders) loadOrders();
  if ((state.section === "sellers" || state.section === "products") && !state.sellers) loadSellers();
  if (state.section === "applications" && !state.applications) loadApplications();
  if (state.section === "products" && !state.products) loadProducts();
  if (state.section === "customers" && !state.customers) loadCustomers();
  render();
  window.scrollTo(0, 0);
}

// ---------- Shared pieces ----------

function head(title, lead, actions = []) {
  return el("header", { class: "panel-head" }, [
    el("div", {}, [el("h1", { text: title }), lead ? el("p", { text: lead }) : null]),
    actions.length ? el("div", { class: "panel-head-actions" }, actions) : null,
  ]);
}
function stat(label, value, extra = null, onclick = null) {
  return el(onclick ? "button" : "div", { class: "stat", type: onclick ? "button" : null, onclick }, [el("span", { class: "stat-label", text: label }), value, extra]);
}
const moneyValue = (map) => {
  const list = Kit.amounts(map);
  return el("span", { class: "stat-value" }, list.length ? [list[0], ...list.slice(1).map((m) => el("small", { text: m }))] : "—");
};
const skeleton = () => [el("div", { class: "skeleton", style: "height:4.5rem;margin-bottom:1rem" }), el("div", { class: "skeleton", style: "height:6rem;margin-bottom:1rem" }), el("div", { class: "skeleton", style: "height:16rem" })];
const empty = (title, sub = null) => el("p", { class: "empty" }, [el("strong", { text: title }), sub]);
const isStale = (value) => !value || (Date.now() - new Date(value).getTime()) / 864e5 > STALE_DAYS;

function changeText(change) {
  const value = (raw) => {
    if (change.field === "is_active") return raw === "True" ? T().yes : T().no;
    if (raw === null) return change.field === "stock_qty" ? T().unknown : "—";
    return change.field === "price" ? Kit.number(raw) : raw;
  };
  return `${T().field[change.field]}: ${value(change.old_value)} → ${value(change.new_value)}`;
}
function changeRow(change, withSeller = true) {
  return el("div", { class: "row change-row" }, [
    el("div", { class: "name" }, [
      el("strong", { text: change.product_name }),
      el("small", { text: [withSeller ? change.supplier_name : null, changeText(change)].filter(Boolean).join(" · ") }),
    ]),
    el("span", { class: "muted", style: "font-size:.85rem", text: `${Kit.ago(change.at)} · ${T().by[change.actor]}` }),
  ]);
}

// ---------- Overview ----------

function attention(o) {
  const rows = [];
  if (o.late_orders) rows.push(["is-bad", "clock", T().attnLate(o.late_orders), T().attnLateSub, () => go("orders")]);
  else if (o.open_orders) rows.push(["is-info", "orders", T().attnOpen(o.open_orders), T().attnOpenSub, () => go("orders")]);
  if (o.new_applications) rows.push(["is-warn", "applications", T().attnApps(o.new_applications), T().attnAppsSub, () => go("applications")]);
  if (o.stale_sellers.length) rows.push(["is-warn", "alert", T().attnStale(o.stale_sellers.join(", ")), T().attnStaleSub, () => go("sellers")]);
  if (o.open_part_requests) rows.push(["is-info", "search", T().attnRequests(o.open_part_requests), T().attnRequestsSub, () => { location.href = "/admin/requests"; }]);
  if (!rows.length) return el("p", { class: "all-clear" }, [icon("check"), T().allClear]);
  return el("div", { class: "attention" }, rows.map(([cls, ic, title, sub, onclick]) => el("button", { type: "button", class: `attention-row ${cls}`, onclick }, [
    el("span", { class: "tone" }, [icon(ic)]), el("span", {}, [el("strong", { text: title }), el("span", { class: "muted", text: sub })]), icon("arrow"),
  ])));
}

function overview() {
  const o = state.overview;
  const period = el("div", { class: "seg", role: "group" }, [1, 7, 30, 90].map((d) => el("button", {
    type: "button", "aria-pressed": String(state.days === d), text: T().period[d], onclick: () => { state.days = d; loadOverview(); },
  })));
  if (!o) return [head(T().nav.overview, T().overviewLead, [period]), ...skeleton()];
  const change = Kit.delta(o.totals.orders, o.previous.orders);
  const healthRow = (label, value, extra, onclick) => el(onclick ? "button" : "div", { class: "row", type: onclick ? "button" : null, onclick, style: `--cols: minmax(0,1fr) auto;${onclick ? "width:100%;border-left:0;border-right:0;border-bottom:0;background:none;text-align:left;font:inherit;color:inherit;cursor:pointer" : ""}` }, [
    el("span", { text: label }), el("span", {}, [el("strong", { text: Kit.number(value) }), extra ? el("span", { class: "muted", text: ` · ${extra}` }) : null]),
  ]);
  const toProducts = (filter) => () => { state.productQuery = { ...state.productQuery, state: filter, page: 1, supplier_id: "", q: "" }; state.products = null; go("products"); };
  return [
    head(T().nav.overview, T().overviewLead, [period]),
    attention(o),
    el("section", { class: "stat-strip", style: "--cells:4" }, [
      stat(T().sales, moneyValue(o.totals.amounts)),
      stat(T().orders, el("span", { class: "stat-value", text: Kit.number(o.totals.orders) }), change ? el("span", { class: `delta ${change.tone}`, title: T().vsPrev, text: change.text }) : null),
      stat(T().openOrders, el("span", { class: "stat-value", text: Kit.number(o.open_orders) }), o.late_orders ? el("span", { class: "stat-sub", style: "color:var(--red-dark)", text: T().late(o.late_orders) }) : null, () => go("orders")),
      stat(T().newCustomers, el("span", { class: "stat-value", text: Kit.number(o.new_customers) }), el("span", { class: "stat-sub", text: T().ofTotal(o.customers) }), () => go("customers")),
    ]),
    el("div", { class: "grid-2" }, [
      el("section", { class: "card" }, [Kit.chart(o.daily, { title: T().chartTitle, tooltip: (day) => [T().tipOrders(day.orders), ...Kit.amounts(day.amounts)] })]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [el("h2", { text: T().topSellers }), el("a", { href: "#sellers", text: `${T().nav.sellers} →` })]),
        o.top_sellers.length ? el("div", { class: "rows" }, o.top_sellers.map((seller, index) => el("div", { class: "row rank-row", style: "--cols: auto minmax(0,1fr) auto" }, [
          el("span", { class: "rank", text: String(index + 1) }),
          el("span", { class: "name" }, [el("strong", { text: seller.name }), el("small", { text: T().ordersN(seller.totals.orders) })]),
          el("strong", { class: "num", text: Kit.amounts(seller.totals.amounts).join(" + ") || "—" }),
        ]))) : el("p", { class: "empty", text: T().noSales }),
      ]),
    ]),
    el("div", { class: "grid-2" }, [
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [el("h2", { text: T().topProducts })]),
        o.top_products.length ? el("div", { class: "rows" }, o.top_products.map((product, index) => el("div", { class: "row rank-row", style: "--cols: auto minmax(0,1fr) auto" }, [
          el("span", { class: "rank", text: String(index + 1) }),
          el("span", { class: "name" }, [el("strong", { text: productName(product) })]),
          el("strong", { class: "num", text: T().sold(product.quantity) }),
        ]))) : el("p", { class: "empty", text: T().noSales }),
      ]),
      el("section", { class: "card" }, [
        el("div", { class: "card-head" }, [el("h2", { text: T().site })]),
        el("div", { class: "rows" }, [
          healthRow(T().sellersActive, o.sellers.active, `${T().verified.toLowerCase()} ${o.sellers.verified}`, () => go("sellers")),
          healthRow(T().productsOnSale, o.products.in_stock, null, toProducts("in_stock")),
          healthRow(T().productsOut, o.products.out, null, toProducts("out")),
          healthRow(T().productsHidden, o.products.hidden, null, toProducts("hidden")),
          healthRow(T().customers, o.customers, null, () => go("customers")),
          healthRow(T().searches, o.searches, `${Kit.number(o.searches_without_results)} ${T().noResults}`, () => { location.href = "/admin/search-analytics"; }),
        ]),
      ]),
    ]),
    el("section", { class: "card" }, [
      el("div", { class: "card-head" }, [el("h2", { text: T().changes })]),
      o.recent_changes.length ? el("div", { class: "rows" }, o.recent_changes.map((change) => changeRow(change))) : el("p", { class: "empty", text: T().noChanges }),
    ]),
  ];
}

// ---------- Orders ----------

async function setGroupStatus(group, status, button) {
  button.disabled = true;
  try {
    await Kit.api(`/api/admin/fulfillment/groups/${group.id}/status`, { method: "POST", body: { status } });
    Kit.toast(T().saved);
    await loadOrders();
    loadOverview();
  } catch (error) {
    Kit.toast(error.message && error.status === 422 ? error.message : T().failed, "bad");
    button.disabled = false;
  }
}

function orderGroup(group) {
  const select = el("select", { "aria-label": T().setStatus }, GROUP_STATUSES[group.method].map((status) => el("option", { value: status, selected: status === group.status, text: T().status[status] || status })));
  const totals = {};
  group.items.filter((item) => item.status !== "CANCELLED" && item.price != null).forEach((item) => { totals[item.currency || "UZS"] = (totals[item.currency || "UZS"] || 0) + Number(item.price) * item.quantity; });
  return el("div", { class: "order-group" }, [
    el("header", {}, [
      el("div", {}, [el("strong", { text: group.supplier_name }), el("span", { class: "muted", text: ` · ${T()[group.method]}${group.preferred_date ? ` · ${Kit.day(group.preferred_date)}${group.time_slot_label ? `, ${group.time_slot_label}` : ""}` : ""}` })]),
      el("span", { class: `chip ${tone(group.status)}`, text: T().status[group.status] || group.status }),
    ]),
    el("ul", { class: "order-group-items" }, group.items.map((item) => el("li", { style: item.status === "CANCELLED" ? "text-decoration:line-through" : "" }, [
      `${productName(item)} × ${item.quantity}`, item.price != null ? el("span", { class: "muted", text: ` · ${Kit.money(Number(item.price) * item.quantity, item.currency)}` }) : null,
    ]))),
    el("div", { class: "order-actions" }, [
      Kit.amounts(totals).length ? el("strong", { text: `${T().total}: ${Kit.amounts(totals).join(" + ")}`, style: "margin-right:auto" }) : el("span", { style: "margin-right:auto" }),
      select,
      el("button", { type: "button", class: "small-button", text: T().apply, onclick: (event) => { if (select.value !== group.status) setGroupStatus(group, select.value, event.currentTarget); } }),
    ]),
  ]);
}

function orderCard(order) {
  const address = order.address ? [order.address.region, order.address.district, order.address.street, order.address.building, order.address.apartment].filter(Boolean).join(", ") : null;
  return el("article", { class: "order-card" }, [
    el("header", {}, [
      el("div", {}, [el("h3", { text: T().order(order.number) }), el("p", { class: "muted" }, [`${Kit.when(order.created_at)} · ${order.customer_name} · `, el("a", { href: `tel:${order.phone}`, text: order.phone })])]),
      el("span", { class: `chip ${tone(order.status)}`, text: T().status[order.status] || order.status }),
    ]),
    address ? el("p", { class: "muted", style: "font-size:.93rem", text: `${T().address}: ${address}` }) : null,
    ...order.groups.map(orderGroup),
  ]);
}

const searchOrders = Kit.debounce(() => loadOrders(), 350);

function orders() {
  const list = state.orders;
  const open = (list || []).filter((order) => order.status === "OPEN");
  const shown = state.orderTab === "open" ? open : list || [];
  const search = el("input", { type: "search", value: state.orderQ, placeholder: T().searchOrders, "aria-label": T().searchOrders, oninput: (event) => { state.orderQ = event.target.value; searchOrders(); } });
  return [
    head(T().nav.orders, T().ordersLead, [el("a", { class: "small-button", href: "/admin/delivery" }, [icon("orders"), T().deliverySettings])]),
    el("div", { class: "toolbar" }, [
      el("label", { class: "search-field" }, [icon("search"), search]),
      el("div", { class: "seg", role: "group" }, [["open", T().openTab, open.length], ["all", T().allTab, (list || []).length]].map(([key, label, count]) => el("button", {
        type: "button", "aria-pressed": String(state.orderTab === key), text: `${label} · ${count}`, onclick: () => { state.orderTab = key; renderMain(); },
      }))),
    ]),
    !list ? el("div", { class: "skeleton", style: "height:16rem" }) : shown.length ? el("div", {}, shown.map(orderCard)) : empty(T().noOrders),
  ];
}

// ---------- Sellers ----------

async function patchSeller(seller, body, message = T().saved) {
  try {
    await Kit.api(`/api/admin/suppliers/${seller.id}`, { method: "PATCH", body });
    Kit.toast(message);
    await loadSellers();
    loadOverview();
    return true;
  } catch (error) {
    Kit.toast(failed(error), "bad");
    return false;
  }
}

// A login suggestion from the shop name: "IRIZON (distribyutor)" -> "irizon-distribyutor".
const suggestLogin = (seller) => {
  const slug = seller.name.toLowerCase().replace(/[‘’ʻ']/g, "").replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 40);
  return slug.length >= 3 ? slug : `seller${seller.id}`;
};

async function setCredentials(seller, login, button) {
  button.disabled = true;
  try {
    const made = await Kit.api(`/api/admin/panel/sellers/${seller.id}/login`, { method: "POST", body: { login } });
    state.credentials[seller.id] = made;
    await loadSellers();
  } catch (error) {
    Kit.toast(error.code === "login_taken" ? T().loginTaken : error.code === "login_invalid" ? T().loginInvalid : T().failed, "bad");
    button.disabled = false;
  }
}

async function removeCredentials(seller) {
  if (!confirm(T().removeWarn)) return;
  try {
    await Kit.api(`/api/admin/panel/sellers/${seller.id}/login`, { method: "DELETE" });
    delete state.credentials[seller.id];
    Kit.toast(T().removed);
    await loadSellers();
  } catch { Kit.toast(T().failed, "bad"); }
}

function accessBox(seller) {
  const url = `${location.origin}/seller`;
  const made = state.credentials[seller.id];
  if (made) {
    const message = T().message(url, made.login, made.temporary_password);
    return el("div", {}, [
      el("strong", { text: T().credentials }),
      el("div", { class: "link-box", style: "display:grid;gap:.25rem" }, [
        el("span", {}, [`${T().panelAddress}: `, el("code", { text: url })]),
        el("span", {}, [`${T().loginLabel}: `, el("code", { text: made.login })]),
        el("span", {}, [`${T().tempPasswordLabel}: `, el("code", { text: made.temporary_password })]),
        el("div", { style: "margin-top:.3rem" }, [el("button", { type: "button", class: "small-button", onclick: async () => {
          try { await navigator.clipboard.writeText(message); Kit.toast(T().copiedMessage); } catch { prompt(T().copyMessage, message); }
        } }, [icon("copy"), T().copyMessage])]),
      ]),
      el("p", { class: "muted", style: "margin:.4rem 0 0;font-size:.88rem", text: T().credentialsNote }),
    ]);
  }
  if (seller.can_log_in) {
    return el("div", {}, [
      el("strong", { text: T().access }),
      el("div", { class: "link-box" }, [
        el("span", { style: "flex:1 1 14rem" }, [`${T().loginLabel}: `, el("code", { text: seller.login }),
          el("span", { class: "muted", text: ` · ${T().lastLogin}: ${seller.last_login_at ? Kit.ago(seller.last_login_at) : T().neverLoggedIn}` })]),
        el("button", { type: "button", class: "small-button", onclick: (event) => { if (confirm(T().resetWarn)) setCredentials(seller, seller.login, event.currentTarget); } }, [icon("key"), T().resetPassword]),
        el("button", { type: "button", class: "small-button is-danger", text: T().removeAccess, onclick: () => removeCredentials(seller) }),
      ]),
    ]);
  }
  const login = el("input", { type: "text", value: seller.login || suggestLogin(seller), autocapitalize: "none", spellcheck: "false", maxlength: "64", "aria-label": T().loginLabel, style: "flex:1 1 12rem" });
  return el("div", {}, [
    el("strong", { text: T().access }),
    el("form", { class: "link-box", onsubmit: (event) => { event.preventDefault(); setCredentials(seller, login.value.trim().toLowerCase(), event.submitter); } }, [
      login,
      el("button", { type: "submit", class: "small-button" }, [icon("key"), T().createLogin]),
    ]),
    el("p", { class: "muted", style: "margin:.4rem 0 0;font-size:.88rem", text: T().loginHint }),
  ]);
}

function sellerDetail(seller) {
  const fields = [["name", T().name], ["phone", T().phone], ["telegram", T().telegram], ["city", T().city], ["address", T().addressField], ["work_hours", T().hours]];
  const inputs = Object.fromEntries(fields.map(([key]) => [key, el("input", { type: key === "phone" ? "tel" : "text", value: seller[key] || "" })]));
  const changes = state.sellerChanges[seller.id];
  if (!changes) Kit.api(`/api/admin/panel/changes?supplier_id=${seller.id}&limit=8`).then((rows) => { state.sellerChanges[seller.id] = rows; renderMain(); }).catch(() => {});
  return el("div", { class: "edit-row", style: "display:grid;gap:1rem;align-items:start" }, [
    el("form", {
      onsubmit: async (event) => {
        event.preventDefault();
        const body = {};
        fields.forEach(([key]) => { const value = inputs[key].value.trim(); if (value !== (seller[key] || "")) body[key] = key === "name" ? value : value || null; });
        if (!Object.keys(body).length) return;
        event.submitter.disabled = true;
        if (!(await patchSeller(seller, body))) event.submitter.disabled = false;
      },
    }, [
      el("div", { class: "form-grid" }, fields.map(([key, label]) => el("label", {}, [label, inputs[key]]))),
      el("div", { class: "form-actions" }, [
        el("button", { type: "submit", class: "primary-button", text: T().save }),
        el("button", { type: "button", class: "secondary-button", text: seller.is_active ? T().deactivate : T().activate, onclick: () => patchSeller(seller, { is_active: !seller.is_active }, seller.is_active ? T().deactivated : T().activated) }),
        el("a", { class: "secondary-button", href: "/admin/suppliers", style: "display:inline-flex;align-items:center;text-decoration:none" }, [T().priceList]),
      ]),
    ]),
    accessBox(seller),
    changes?.length ? el("div", {}, [el("strong", { text: T().sellerChanges }), el("div", { class: "rows" }, changes.map((change) => changeRow(change, false)))]) : null,
  ]);
}

function sellerRow(seller) {
  const open = state.openSeller === seller.id;
  return el("div", { class: "row seller-row" }, [
    el("div", { class: "name" }, [
      el("strong", {}, [seller.name, " ", seller.verified ? el("span", { class: "chip is-good", title: T().verified }, [icon("check")]) : null]),
      el("div", { class: "facts-inline" }, [
        el("span", { class: `chip ${seller.is_active ? "is-good" : "is-off"}`, text: seller.is_active ? T().active : T().inactive }),
        seller.can_log_in ? null : el("span", { class: "chip is-warn", text: T().noAccess }),
        seller.phone ? el("a", { href: `tel:${seller.phone}`, text: seller.phone }) : null,
        seller.city ? el("span", { text: seller.city }) : null,
      ]),
    ]),
    el("div", { class: "num" }, [el("strong", { text: Kit.number(seller.products.all) }),
      el("small", { class: "muted", style: "display:block;font-size:.8rem", text: [seller.products.out ? T().outN(seller.products.out) : null, seller.products.hidden ? T().hiddenN(seller.products.hidden) : null].filter(Boolean).join(", ") })]),
    el("div", { class: "num" }, [seller.stale ? el("span", { class: "chip is-warn", text: T().stale }) : null, el("small", { class: "muted", style: "display:block;font-size:.8rem", text: Kit.ago(seller.last_price_update) })]),
    el("div", { class: "num hide-md" }, [el("strong", { text: Kit.amounts(seller.totals.amounts).join(" + ") || "—" }), el("small", { class: "muted", style: "display:block;font-size:.8rem", text: T().ordersN(seller.totals.orders) })]),
    el("div", { class: "num hide-md" }, [seller.late_orders ? el("span", { class: "chip is-bad", text: String(seller.open_orders) }) : el("strong", { text: String(seller.open_orders) })]),
    el("div", { class: "actions", style: "display:flex;gap:.35rem;justify-content:flex-end" }, [
      el("button", { type: "button", class: "small-button", text: T().productsOf, onclick: () => { state.productQuery = { supplier_id: String(seller.id), q: "", state: "all", sort: "name", page: 1 }; state.products = null; go("products"); } }),
      el("button", { type: "button", class: "small-button", "aria-expanded": String(open), text: open ? T().close : T().details, onclick: () => { state.openSeller = open ? null : seller.id; renderMain(); } }),
    ]),
    open ? sellerDetail(seller) : null,
  ]);
}

function addSellerForm() {
  const fields = [["name", T().newSellerName], ["phone", T().phone], ["telegram", T().telegram], ["city", T().city]];
  const inputs = Object.fromEntries(fields.map(([key]) => [key, el("input", { type: key === "phone" ? "tel" : "text", required: key === "name", minlength: key === "name" ? "2" : null })]));
  return el("form", {
    class: "card", style: "margin-bottom:1rem",
    onsubmit: async (event) => {
      event.preventDefault();
      const body = Object.fromEntries(fields.map(([key]) => [key, inputs[key].value.trim() || null]));
      event.submitter.disabled = true;
      try {
        const created = await Kit.api("/api/admin/suppliers", { method: "POST", body });
        state.addingSeller = false;
        state.openSeller = created.id;
        Kit.toast(T().created);
        await loadSellers();
        loadOverview();
      } catch (error) { Kit.toast(failed(error), "bad"); event.submitter.disabled = false; }
    },
  }, [
    el("div", { class: "card-head" }, [el("h2", { text: T().addSeller })]),
    el("div", { class: "form-grid" }, fields.map(([key, label]) => el("label", {}, [label, inputs[key]]))),
    el("div", { class: "form-actions" }, [
      el("button", { type: "submit", class: "primary-button", text: T().save }),
      el("button", { type: "button", class: "secondary-button", text: T().cancel, onclick: () => { state.addingSeller = false; renderMain(); } }),
    ]),
  ]);
}

function sellers() {
  const list = state.sellers;
  return [
    head(T().nav.sellers, T().sellersLead, [el("button", { type: "button", class: "primary-button", onclick: () => { state.addingSeller = true; renderMain(); } }, [icon("plus"), T().addSeller])]),
    state.addingSeller ? addSellerForm() : null,
    !list ? el("div", { class: "skeleton", style: "height:16rem" }) : el("section", { class: "card" }, [el("div", { class: "rows" }, [
      el("div", { class: "row row-head seller-row" }, [T().colSeller, el("span", { class: "num", text: T().colProducts }), el("span", { class: "num", text: T().colPrices }), el("span", { class: "num hide-md", text: T().colSales }), el("span", { class: "num hide-md", text: T().colOpen }), el("span")]),
      ...list.map(sellerRow),
    ])]),
  ];
}

// ---------- Applications ----------

async function setApplication(application, status, button) {
  button.disabled = true;
  try {
    if (status === "ONBOARDED") {
      const created = await Kit.api("/api/admin/suppliers", { method: "POST", body: { name: application.business_name, phone: application.phone, telegram: application.telegram, city: application.city } });
      if (application.address) await Kit.api(`/api/admin/suppliers/${created.id}`, { method: "PATCH", body: { address: application.address } });
      state.openSeller = created.id;
      state.sellers = null;
    }
    await Kit.api(`/api/admin/seller-applications/${application.id}`, { method: "PATCH", body: { status } });
    Kit.toast(status === "ONBOARDED" ? T().onboarded : T().saved);
    loadOverview();
    if (status === "ONBOARDED") { go("sellers"); return; }
    await loadApplications();
  } catch (error) { Kit.toast(failed(error), "bad"); button.disabled = false; }
}

function applications() {
  const list = state.applications;
  return [
    head(T().nav.applications, T().appsLead),
    !list ? el("div", { class: "skeleton", style: "height:12rem" }) : !list.length ? empty(T().noApps, T().noAppsSub) : el("div", {}, list.map((application) => el("article", { class: "order-card" }, [
      el("header", {}, [
        el("div", {}, [el("h3", { text: application.business_name }), el("p", { class: "muted", text: [Kit.when(application.created_at), application.city].filter(Boolean).join(" · ") })]),
        el("span", { class: `chip ${tone(application.status)}`, text: T().appStatus[application.status] || application.status }),
      ]),
      el("dl", { class: "order-facts" }, [
        el("dt", { text: T().contact }), el("dd", {}, [[application.contact_name, ""].filter(Boolean).join(""), application.contact_name ? " · " : "", el("a", { href: `tel:${application.phone}`, text: application.phone }), application.telegram ? ` · ${application.telegram}` : ""]),
        application.address ? el("dt", { text: T().addressField }) : null, application.address ? el("dd", { text: application.address }) : null,
        application.cars ? el("dt", { text: T().cars }) : null, application.cars ? el("dd", { text: application.cars }) : null,
        application.note ? el("dt", { text: T().note }) : null, application.note ? el("dd", { text: application.note }) : null,
      ]),
      ["NEW", "CONTACTED"].includes(application.status) ? el("div", { class: "order-actions" }, [
        el("button", { type: "button", class: "primary-button", text: T().onboard, onclick: (event) => setApplication(application, "ONBOARDED", event.currentTarget) }),
        application.status === "NEW" ? el("button", { type: "button", class: "secondary-button", text: T().markContacted, onclick: (event) => setApplication(application, "CONTACTED", event.currentTarget) }) : null,
        el("button", { type: "button", class: "secondary-button", text: T().decline, onclick: (event) => setApplication(application, "DECLINED", event.currentTarget) }),
      ]) : null,
    ]))),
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
    const updated = await Kit.api(`/api/admin/panel/products/${row.offer_id}`, { method: "PATCH", body });
    state.products.items = state.products.items.map((item) => (item.offer_id === updated.offer_id ? updated : item));
    state.editing = null;
    Kit.toast(message);
    renderMain();
    return null;
  } catch (error) { return failed(error); }
}

function editForm(row) {
  const price = el("input", { type: "number", inputmode: "decimal", min: "0", step: "any", value: row.price != null ? String(Number(row.price)) : "", "aria-label": T().priceLabel });
  const stock = el("input", { type: "number", inputmode: "numeric", min: "0", step: "1", value: row.stock_qty != null ? String(row.stock_qty) : "", placeholder: T().stockHint, "aria-label": T().stockLabel });
  const error = el("p", { class: "edit-error", role: "alert", hidden: true });
  const form = el("form", {
    class: "edit-row",
    onsubmit: async (event) => {
      event.preventDefault();
      const body = {};
      if (price.value.trim()) {
        const value = Number(price.value.replace(",", "."));
        if (!(value > 0)) { error.textContent = T().badPrice; error.hidden = false; return; }
        body.price = value;
      }
      if (stock.value.trim()) body.stock_qty = Math.max(0, Math.round(Number(stock.value)));
      else if (row.stock_qty != null) body.clear_stock = true;
      event.submitter.disabled = true;
      const problem = await saveProduct(row, body);
      if (problem) { error.textContent = problem; error.hidden = false; event.submitter.disabled = false; }
    },
  }, [
    el("label", {}, [`${T().priceLabel} (${row.currency === "USD" ? "$" : Kit.lang === "uz" ? "so‘m" : "сум"})`, price]),
    el("label", {}, [T().stockLabel, stock]),
    el("button", { type: "button", class: "small-button", onclick: () => { stock.value = "0"; stock.focus(); } }, [icon("out"), T().markOut]),
    el("a", { class: "small-button", href: `/admin/catalog?product=${encodeURIComponent(row.product_id)}`, target: "_blank", rel: "noopener", style: "text-decoration:none" }, [icon("external"), T().catalogEditor]),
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
  const name = productName(row);
  return el("div", { class: `row product-row${row.is_active ? "" : " is-hidden-offer"}` }, [
    el("div", { class: "name" }, [
      el("strong", {}, [el("a", { href: `/part/${encodeURIComponent(row.product_id)}`, target: "_blank", rel: "noopener", text: name, style: "text-decoration:none" })]),
      el("small", { text: [row.supplier_name, row.brand, row.sku || row.article, row.updated_at ? `${T().updated} ${Kit.ago(row.updated_at)}` : null].filter(Boolean).join(" · ") }),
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

const searchProducts = Kit.debounce(() => { state.productQuery.page = 1; loadProducts(); }, 300);

function products() {
  const page = state.products;
  const query = state.productQuery;
  const counts = page?.counts || {};
  return [
    head(T().nav.products, T().productsLead),
    el("div", { class: "toolbar" }, [
      el("label", { class: "search-field" }, [icon("search"), el("input", { type: "search", value: query.q, placeholder: T().search, "aria-label": T().search, oninput: (event) => { query.q = event.target.value; searchProducts(); } })]),
      el("select", { "aria-label": T().colSeller, onchange: (event) => { query.supplier_id = event.target.value; query.page = 1; loadProducts(); } }, [
        el("option", { value: "", text: T().allSellers }),
        ...(state.sellers || []).map((seller) => el("option", { value: String(seller.id), selected: query.supplier_id === String(seller.id), text: seller.name })),
      ]),
      el("div", { class: "seg", role: "group" }, [["all", T().all], ["in_stock", T().onSale], ["out", T().out], ["hidden", T().hidden]].map(([key, label]) => el("button", {
        type: "button", "aria-pressed": String(query.state === key), text: counts[key] != null ? `${label} · ${Kit.number(counts[key])}` : label,
        onclick: () => { query.state = key; query.page = 1; loadProducts(); },
      }))),
      el("select", { "aria-label": "Sort", onchange: (event) => { query.sort = event.target.value; query.page = 1; loadProducts(); } },
        [["name", T().sortName], ["price", T().sortPrice], ["stock", T().sortStock], ["updated", T().sortUpdated]].map(([key, label]) => el("option", { value: key, selected: query.sort === key, text: label }))),
    ]),
    !page ? el("div", { class: "skeleton", style: "height:20rem" }) : page.items.length ? el("section", { class: "card" }, [
      el("div", { class: "rows" }, [
        el("div", { class: "row row-head product-row" }, [el("span", { text: T().colProduct }), el("span", { class: "num", text: T().colPrice }), el("span", { class: "num", text: T().colStock }), el("span")]),
        ...page.items.map(productRow),
      ]),
      page.pages > 1 ? el("div", { class: "pager" }, [
        el("span", { text: T().page(page.page, page.pages, page.total) }),
        el("div", {}, [
          el("button", { type: "button", class: "small-button", disabled: page.page <= 1, text: T().prev, onclick: () => { query.page = page.page - 1; loadProducts(); window.scrollTo(0, 0); } }),
          el("button", { type: "button", class: "small-button", disabled: page.page >= page.pages, text: T().next, onclick: () => { query.page = page.page + 1; loadProducts(); window.scrollTo(0, 0); } }),
        ]),
      ]) : null,
    ]) : empty(T().noProducts),
  ];
}

// ---------- Customers ----------

const searchCustomers = Kit.debounce(() => loadCustomers(), 350);

function customers() {
  const list = state.customers;
  return [
    head(T().nav.customers, T().customersLead),
    el("div", { class: "toolbar" }, [el("label", { class: "search-field" }, [icon("search"), el("input", { type: "search", value: state.customerQ, placeholder: T().searchCustomers, "aria-label": T().searchCustomers, oninput: (event) => { state.customerQ = event.target.value; searchCustomers(); } })])]),
    !list ? el("div", { class: "skeleton", style: "height:12rem" }) : !list.length ? empty(T().noCustomers) : el("section", { class: "card" }, [el("div", { class: "rows" }, [
      el("div", { class: "row row-head customer-row" }, [T().colCustomer, T().phone, el("span", { class: "wide-only", text: T().colJoined }), el("span", { class: "wide-only", text: T().colLogin }), el("span", { class: "num", text: T().colOrders }), el("span")]),
      ...list.map((customer) => el("div", { class: "row customer-row" }, [
        el("div", { class: "name" }, [el("strong", { text: customer.name }), customer.telegram_username ? el("small", { text: `@${customer.telegram_username}` }) : null]),
        el("div", {}, [el("a", { href: `tel:${customer.phone}`, text: customer.phone }), customer.phone_verified ? el("span", { class: "chip is-good", title: T().phoneOk, style: "margin-left:.35rem" }, [icon("check")]) : null]),
        el("span", { class: "muted wide-only", text: Kit.day(customer.created_at) }),
        el("span", { class: "muted wide-only", text: customer.last_login_at ? Kit.ago(customer.last_login_at) : "—" }),
        el("strong", { class: "num", text: String(customer.orders) }),
        el("div", { class: "actions", style: "display:flex;justify-content:flex-end" }, [el("button", {
          type: "button", class: "small-button", text: T().resetPassword,
          onclick: async (event) => {
            if (!confirm(T().resetConfirm)) return;
            event.currentTarget.disabled = true;
            try {
              const result = await Kit.api(`/api/admin/customers/${customer.id}/reset-password`, { method: "POST" });
              event.currentTarget.replaceWith(el("span", { class: "link-box", style: "margin:0", text: T().tempPassword(result.temporary_password) }));
            } catch { Kit.toast(T().failed, "bad"); event.currentTarget.disabled = false; }
          },
        })]),
      ])),
    ])]),
  ];
}

// ---------- Tools ----------

function tools() {
  return [
    head(T().nav.tools, T().toolsLead),
    el("section", { class: "card" }, [el("div", { class: "tools" }, T().tools.map(([href, ic, title, sub]) => el("a", { class: "tool-link", href }, [icon(ic), el("strong", { text: title }), el("span", { text: sub })])))]),
  ];
}

// ---------- Page ----------

function renderNav() {
  const o = state.overview;
  const badges = { orders: o?.open_orders, applications: o?.new_applications };
  $("#panel-nav").replaceChildren(...SECTIONS.map((section) => el("a", {
    href: section === "overview" ? "#" : `#${section}`, "aria-current": state.section === section ? "page" : null,
    onclick: section === "overview" ? (event) => { event.preventDefault(); go("overview"); } : null,
  }, [icon(NAV_ICON[section]), T().nav[section], badges[section] ? el("span", { class: "nav-badge", text: String(badges[section]) }) : null])));
}

function renderMain() {
  const main = $("#panel-main");
  const active = document.activeElement;
  const refocus = active?.type === "search" ? active.getAttribute("aria-label") : null;
  const view = { overview, orders, sellers, applications, products, customers, tools }[state.section];
  main.replaceChildren(...[state.error ? el("p", { class: "panel-error", role: "alert", text: state.error }) : null, ...[].concat(view())].filter(Boolean));
  if (refocus) {
    const input = main.querySelector(`input[type=search][aria-label="${refocus}"]`);
    input?.focus();
    input?.setSelectionRange(input.value.length, input.value.length);
  }
}

function render() {
  document.documentElement.lang = Kit.lang;
  document.title = `${T().nav[state.section]} · MegaParts`;
  $("#panel-sub").textContent = T().sub;
  document.querySelectorAll("[data-lang]").forEach((button) => button.setAttribute("aria-pressed", String(button.dataset.lang === Kit.lang)));
  document.querySelectorAll("[data-t]").forEach((node) => { node.lastChild.textContent = T()[node.dataset.t]; });
  renderNav();
  renderMain();
}

document.querySelectorAll("[data-lang]").forEach((button) => button.addEventListener("click", () => { Kit.setLang(button.dataset.lang); render(); }));
window.addEventListener("hashchange", onRoute);
onRoute();
loadOverview();
setInterval(() => { if (document.visibilityState === "visible" && state.editing === null && !state.addingSeller) loadOverview(); }, 120000);
