// Delivery and self-pickup: checkout, order tracking per seller, the pickup route and map.
// Loaded after app.js and uses its helpers (el, fill, t, postJson, field, cancelControl…).

Object.assign(STRINGS.uz, {
  ffHowTitle: "Qanday olasiz?",
  ffPICKUP: "O‘zim olib ketaman",
  ffPICKUPHint: "Har bir sotuvchidan o‘zingiz olasiz: manzillar va yo‘nalishni beramiz",
  ffDELIVERY: "Yetkazib berish",
  ffDELIVERYHint: "Noor kuryeri eshigingizgacha olib keladi",
  ffDeliveryOff: "Yetkazib berish hozircha mavjud emas",
  ffPerSeller: "Har bir sotuvchi uchun alohida tanlash",
  ffContact: "Kim oladi",
  ffName: "Ismingiz",
  ffPhone: "Telefon raqamingiz",
  ffAddress: "Yetkazish manzili",
  ffRegion: "Viloyat",
  ffDistrict: "Tuman",
  ffStreet: "Ko‘cha",
  ffBuilding: "Uy",
  ffApartment: "Xonadon (ixtiyoriy)",
  ffDetails: "Mo‘ljal, podyezd, qavat (ixtiyoriy)",
  ffCourierNote: "Kuryerga izoh (ixtiyoriy)",
  ffDay: "Yetkazish kuni",
  ffSlot: "Vaqt oralig‘i",
  ffDayNote: "Bu sizning xohishingiz: aniq kun va vaqtni kuryer xizmati tasdiqlaydi.",
  ffFee: "Yetkazish",
  ffFeeEach: (price, n) => (n > 1 ? `${price} × ${n} sotuvchi` : price),
  ffFeeLater: "narxini kuryer xizmati aytadi",
  ffPlace: "Qayerdan olasiz",
  ffSubmit: (n) => `Buyurtma berish (${n})`,
  ffSending: "Yuborilmoqda…",
  ffErrName: "Ismingizni yozing",
  ffErrPhone: "Telefon raqamini to‘liq yozing",
  ffErraddress: "Yetkazish manzilini to‘ldiring",
  ffErraddress_required: "Yetkazish manzilini to‘ldiring",
  ffErrdate_required: "Yetkazish kunini tanlang",
  ffErrdate_unavailable: "Bu kun endi bo‘sh emas: boshqa kunni tanlang",
  ffErrslot_unavailable: "Vaqt oralig‘ini tanlang",
  ffErrdelivery_off: "Yetkazib berish hozircha mavjud emas",
  ffErrlocation_unknown: "Olib ketish joyini qayta tanlang",
  ffOrder: (n) => `Buyurtma ${n}`,
  ffPlacedOn: (date) => `${date} da berilgan`,
  ffDone: (done, total) => `${total} tadan ${done} qismi yakunlandi`,
  ffOrderOPEN: "Jarayonda",
  ffOrderCOMPLETED: "Yakunlandi",
  ffOrderCANCELLED: "Bekor qilingan",
  ffStatusPREPARING: "Tayyorlanmoqda",
  ffStatusREADY_FOR_PICKUP: "Olib ketishga tayyor",
  ffStatusCOLLECTED: "Olib ketildi",
  ffStatusPICKUP_DELAYED: "Kechikmoqda",
  ffStatusCANCELLED: "Bekor qilindi",
  ffStatusORDER_PLACED: "Qabul qilindi",
  ffStatusPROCESSING: "Ko‘rib chiqilmoqda",
  ffStatusPREPARING_SHIPMENT: "Jo‘natishga tayyorlanmoqda",
  ffStatusREADY_FOR_COURIER: "Kuryerni kutmoqda",
  ffStatusPICKED_UP: "Kuryer oldi",
  ffStatusIN_TRANSIT: "Yo‘lda",
  ffStatusARRIVING: "Tez orada yetib keladi",
  ffStatusDELIVERED: "Yetkazildi",
  ffStatusDELIVERY_FAILED: "Yetkazib bo‘lmadi",
  ffStepsPICKUP: ["Yig‘ilmoqda", "Tayyor", "Olib ketildi"],
  ffStepsDELIVERY: ["Qabul qilindi", "Yig‘ilmoqda", "Kuryerga tayyor", "Kuryerda", "Yo‘lda", "Yetkazildi"],
  ffDelayedNote: "Sotuvchi kechikayotganini bildirdi. Aniq vaqtni sotuvchidan so‘rang.",
  ffFailedNote: "Kuryer yetkaza olmadi. MegaParts siz bilan bog‘lanadi.",
  ffPickupAt: "Olib ketish joyi",
  ffHours: "Ish vaqti",
  ffDirections: "Yo‘nalish",
  ffFromSeller: "Aniq joyni sotuvchi tasdiqlaydi",
  ffProvider: "Kuryer xizmati",
  ffTracking: "Kuzatuv raqami",
  ffWanted: "Siz tanlagan kun",
  ffConfirmed: "Tasdiqlangan kun",
  ffAwaiting: "kuryer xizmati tasdiqlashini kutmoqda",
  ffNotBooked: "So‘rov kuryer xizmatiga yuborilmoqda",
  ffHistory: "Tarix",
  ffActorBUYER: "Siz",
  ffActorSELLER: "Sotuvchi",
  ffActorSTAFF: "MegaParts",
  ffActorPROVIDER: "Kuryer xizmati",
  ffActorSYSTEM: "MegaParts",
  ffCancelPart: "Bu qismni bekor qilish",
  ffCancelPartQ: "Bu sotuvchidan olishni bekor qilasizmi?",
  ffChange: "O‘zgartirish",
  ffSave: "Saqlash",
  ffCancel: "Bekor",
  ffChangeLate: "Kuryer qismlarni olgan: manzilni endi kuryer xizmati orqali o‘zgartiring.",
  ffRoute: "Olib ketish yo‘nalishi",
  ffRouteLead: "Taklif qilingan tartib: eng qisqa yo‘l bo‘yicha.",
  ffRouteStart: "Joylashuvimdan boshlash",
  ffRouteGoogle: "Butun yo‘nalishni Google Maps’da ochish",
  ffStraight: (km) => `≈${km} km to‘g‘ri chiziqda`,
  ffNoCoords: "Xaritada belgilanmagan: manzil bo‘yicha boring",
  ffLocating: "Joylashuv aniqlanmoqda…",
  ffLocateFail: "Joylashuvni aniqlab bo‘lmadi: tartib joylar orasidagi masofa bo‘yicha",
  ffMapFail: "Xarita yuklanmadi; ro‘yxat va Google Maps havolalari ishlaydi.",
  ffMyOrders: "Buyurtmalarim",
  ffOpenOrder: "Buyurtmani ochish",
  ffNews: "Yangiliklar",
  ffItems: (n) => `${n} ta detal`,
  ffOtherReservations: "Alohida bronlar",
  ffMethodPICKUP: "O‘zim olaman",
  ffMethodDELIVERY: "Yetkazish",
  ffMessageSeller: "Sotuvchiga yozish",
  ffTg: (number, lines) => `Assalomu alaykum! MegaParts buyurtmasi ${number}:\n${lines}`,
  ffOrderNotFound: "Buyurtma topilmadi. Uni shu brauzerda berganmisiz?",
  ffPlacedTitle: "Buyurtma qabul qilindi",
});

Object.assign(STRINGS.ru, {
  ffHowTitle: "Как получить?",
  ffPICKUP: "Заберу сам",
  ffPICKUPHint: "Заберёте у каждого продавца: дадим адреса и маршрут",
  ffDELIVERY: "Доставка",
  ffDELIVERYHint: "Курьер Noor привезёт до двери",
  ffDeliveryOff: "Доставка сейчас недоступна",
  ffPerSeller: "Выбрать отдельно для каждого продавца",
  ffContact: "Кто получит",
  ffName: "Ваше имя",
  ffPhone: "Ваш телефон",
  ffAddress: "Адрес доставки",
  ffRegion: "Область",
  ffDistrict: "Район",
  ffStreet: "Улица",
  ffBuilding: "Дом",
  ffApartment: "Квартира (необязательно)",
  ffDetails: "Ориентир, подъезд, этаж (необязательно)",
  ffCourierNote: "Комментарий курьеру (необязательно)",
  ffDay: "День доставки",
  ffSlot: "Время",
  ffDayNote: "Это ваше пожелание: точный день и время подтвердит служба доставки.",
  ffFee: "Доставка",
  ffFeeEach: (price, n) => (n > 1 ? `${price} × ${n} продавца` : price),
  ffFeeLater: "цену назовёт служба доставки",
  ffPlace: "Где заберёте",
  ffSubmit: (n) => `Оформить заказ (${n})`,
  ffSending: "Отправляем…",
  ffErrName: "Напишите ваше имя",
  ffErrPhone: "Напишите номер телефона полностью",
  ffErraddress: "Заполните адрес доставки",
  ffErraddress_required: "Заполните адрес доставки",
  ffErrdate_required: "Выберите день доставки",
  ffErrdate_unavailable: "Этот день уже недоступен: выберите другой",
  ffErrslot_unavailable: "Выберите время",
  ffErrdelivery_off: "Доставка сейчас недоступна",
  ffErrlocation_unknown: "Выберите место получения ещё раз",
  ffOrder: (n) => `Заказ ${n}`,
  ffPlacedOn: (date) => `оформлен ${date}`,
  ffDone: (done, total) => `готово ${done} из ${total} частей`,
  ffOrderOPEN: "В работе",
  ffOrderCOMPLETED: "Выполнен",
  ffOrderCANCELLED: "Отменён",
  ffStatusPREPARING: "Готовится",
  ffStatusREADY_FOR_PICKUP: "Можно забирать",
  ffStatusCOLLECTED: "Получено",
  ffStatusPICKUP_DELAYED: "Задерживается",
  ffStatusCANCELLED: "Отменено",
  ffStatusORDER_PLACED: "Принят",
  ffStatusPROCESSING: "В обработке",
  ffStatusPREPARING_SHIPMENT: "Готовится к отправке",
  ffStatusREADY_FOR_COURIER: "Ждёт курьера",
  ffStatusPICKED_UP: "У курьера",
  ffStatusIN_TRANSIT: "В пути",
  ffStatusARRIVING: "Скоро прибудет",
  ffStatusDELIVERED: "Доставлено",
  ffStatusDELIVERY_FAILED: "Не удалось доставить",
  ffStepsPICKUP: ["Готовится", "Готово", "Получено"],
  ffStepsDELIVERY: ["Принят", "Готовится", "Ждёт курьера", "У курьера", "В пути", "Доставлено"],
  ffDelayedNote: "Продавец сообщил о задержке. Уточните время у продавца.",
  ffFailedNote: "Курьер не смог доставить. MegaParts свяжется с вами.",
  ffPickupAt: "Где забрать",
  ffHours: "Часы работы",
  ffDirections: "Маршрут",
  ffFromSeller: "Точное место подтвердит продавец",
  ffProvider: "Служба доставки",
  ffTracking: "Номер отслеживания",
  ffWanted: "Выбранный вами день",
  ffConfirmed: "Подтверждённый день",
  ffAwaiting: "ждём подтверждения службы доставки",
  ffNotBooked: "Заявка передаётся службе доставки",
  ffHistory: "История",
  ffActorBUYER: "Вы",
  ffActorSELLER: "Продавец",
  ffActorSTAFF: "MegaParts",
  ffActorPROVIDER: "Служба доставки",
  ffActorSYSTEM: "MegaParts",
  ffCancelPart: "Отменить эту часть",
  ffCancelPartQ: "Отменить получение у этого продавца?",
  ffChange: "Изменить",
  ffSave: "Сохранить",
  ffCancel: "Отмена",
  ffChangeLate: "Курьер уже забрал детали: адрес меняется через службу доставки.",
  ffRoute: "Маршрут получения",
  ffRouteLead: "Предлагаемый порядок: по самому короткому пути.",
  ffRouteStart: "Начать от меня",
  ffRouteGoogle: "Открыть весь маршрут в Google Maps",
  ffStraight: (km) => `≈${km} км по прямой`,
  ffNoCoords: "Нет на карте: ориентируйтесь по адресу",
  ffLocating: "Определяем местоположение…",
  ffLocateFail: "Не удалось определить местоположение: порядок по расстоянию между точками",
  ffMapFail: "Карта не загрузилась; список и ссылки Google Maps работают.",
  ffMyOrders: "Мои заказы",
  ffOpenOrder: "Открыть заказ",
  ffNews: "Новости",
  ffItems: (n) => `${n} ${ruPlural(n, "деталь", "детали", "деталей")}`,
  ffOtherReservations: "Отдельные брони",
  ffMethodPICKUP: "Заберу сам",
  ffMethodDELIVERY: "Доставка",
  ffMessageSeller: "Написать продавцу",
  ffTg: (number, lines) => `Здравствуйте! Заказ MegaParts ${number}:\n${lines}`,
  ffOrderNotFound: "Заказ не найден. Вы оформляли его в этом браузере?",
  ffPlacedTitle: "Заказ принят",
});

Object.assign(STRINGS.en, {
  ffHowTitle: "How do you get it?",
  ffPICKUP: "I’ll collect it",
  ffPICKUPHint: "Collect from each seller: you get the addresses and a route",
  ffDELIVERY: "Delivery",
  ffDELIVERYHint: "A Noor courier brings it to your door",
  ffDeliveryOff: "Delivery is not available right now",
  ffPerSeller: "Choose separately for each seller",
  ffContact: "Who receives it",
  ffName: "Your name",
  ffPhone: "Your phone",
  ffAddress: "Delivery address",
  ffRegion: "Region",
  ffDistrict: "District",
  ffStreet: "Street",
  ffBuilding: "Building",
  ffApartment: "Apartment (optional)",
  ffDetails: "Landmark, entrance, floor (optional)",
  ffCourierNote: "Note for the courier (optional)",
  ffDay: "Delivery day",
  ffSlot: "Time window",
  ffDayNote: "This is your preference: the courier service confirms the exact day and time.",
  ffFee: "Delivery",
  ffFeeEach: (price, n) => (n > 1 ? `${price} × ${n} sellers` : price),
  ffFeeLater: "priced by the courier service",
  ffPlace: "Collect from",
  ffSubmit: (n) => `Place order (${n})`,
  ffSending: "Sending…",
  ffErrName: "Write your name",
  ffErrPhone: "Write the whole phone number",
  ffErraddress: "Fill in the delivery address",
  ffErraddress_required: "Fill in the delivery address",
  ffErrdate_required: "Choose a delivery day",
  ffErrdate_unavailable: "That day is no longer open: choose another",
  ffErrslot_unavailable: "Choose a time window",
  ffErrdelivery_off: "Delivery is not available right now",
  ffErrlocation_unknown: "Choose the pickup place again",
  ffOrder: (n) => `Order ${n}`,
  ffPlacedOn: (date) => `placed ${date}`,
  ffDone: (done, total) => `${done} of ${total} parts done`,
  ffOrderOPEN: "In progress",
  ffOrderCOMPLETED: "Completed",
  ffOrderCANCELLED: "Cancelled",
  ffStatusPREPARING: "Preparing",
  ffStatusREADY_FOR_PICKUP: "Ready to collect",
  ffStatusCOLLECTED: "Collected",
  ffStatusPICKUP_DELAYED: "Delayed",
  ffStatusCANCELLED: "Cancelled",
  ffStatusORDER_PLACED: "Received",
  ffStatusPROCESSING: "Processing",
  ffStatusPREPARING_SHIPMENT: "Preparing to ship",
  ffStatusREADY_FOR_COURIER: "Waiting for the courier",
  ffStatusPICKED_UP: "With the courier",
  ffStatusIN_TRANSIT: "On the way",
  ffStatusARRIVING: "Arriving soon",
  ffStatusDELIVERED: "Delivered",
  ffStatusDELIVERY_FAILED: "Could not deliver",
  ffStepsPICKUP: ["Preparing", "Ready", "Collected"],
  ffStepsDELIVERY: ["Received", "Preparing", "Ready for courier", "With courier", "On the way", "Delivered"],
  ffDelayedNote: "The seller reported a delay. Ask the seller for the time.",
  ffFailedNote: "The courier could not deliver. MegaParts will contact you.",
  ffPickupAt: "Collect at",
  ffHours: "Opening hours",
  ffDirections: "Directions",
  ffFromSeller: "The seller confirms the exact place",
  ffProvider: "Courier service",
  ffTracking: "Tracking number",
  ffWanted: "Day you chose",
  ffConfirmed: "Confirmed day",
  ffAwaiting: "waiting for the courier service to confirm",
  ffNotBooked: "Sending the request to the courier service",
  ffHistory: "History",
  ffActorBUYER: "You",
  ffActorSELLER: "Seller",
  ffActorSTAFF: "MegaParts",
  ffActorPROVIDER: "Courier service",
  ffActorSYSTEM: "MegaParts",
  ffCancelPart: "Cancel this part",
  ffCancelPartQ: "Cancel collecting from this seller?",
  ffChange: "Change",
  ffSave: "Save",
  ffCancel: "Cancel",
  ffChangeLate: "A courier has the parts: change the address with the courier service.",
  ffRoute: "Pickup route",
  ffRouteLead: "Suggested order: the shortest path.",
  ffRouteStart: "Start from my location",
  ffRouteGoogle: "Open the whole route in Google Maps",
  ffStraight: (km) => `≈${km} km in a straight line`,
  ffNoCoords: "Not on the map: go by the address",
  ffLocating: "Finding your location…",
  ffLocateFail: "Could not find your location: ordered by distance between the places",
  ffMapFail: "The map did not load; the list and Google Maps links still work.",
  ffMyOrders: "My orders",
  ffOpenOrder: "Open order",
  ffNews: "Updates",
  ffItems: (n) => `${n} part${n === 1 ? "" : "s"}`,
  ffOtherReservations: "Separate reservations",
  ffMethodPICKUP: "Collect",
  ffMethodDELIVERY: "Delivery",
  ffMessageSeller: "Message the seller",
  ffTg: (number, lines) => `Hello! MegaParts order ${number}:\n${lines}`,
  ffOrderNotFound: "Order not found. Was it placed in this browser?",
  ffPlacedTitle: "Order received",
});

const orderView = $("#order-view");
const DELIVERY_STEPS = { ORDER_PLACED: 0, PROCESSING: 1, PREPARING_SHIPMENT: 1, READY_FOR_COURIER: 2, PICKED_UP: 3, IN_TRANSIT: 4, ARRIVING: 4, DELIVERED: 5 };
const PICKUP_STEPS = { PREPARING: 0, READY_FOR_PICKUP: 1, COLLECTED: 2 };
const DONE_STATUSES = ["COLLECTED", "DELIVERED"];
const GOOD_STATUSES = ["READY_FOR_PICKUP", "ARRIVING", ...DONE_STATUSES];
const BAD_STATUSES = ["PICKUP_DELAYED", "DELIVERY_FAILED", "CANCELLED"];
const dateLocale = () => (lang === "en" ? "en-GB" : `${lang}-UZ`);
// Browsers often have no Uzbek day and month names (they print "M12"), so the site has its own.
const UZ_MONTHS = ["yanvar", "fevral", "mart", "aprel", "may", "iyun", "iyul", "avgust", "sentabr", "oktabr", "noyabr", "dekabr"];
const UZ_DAYS = ["yakshanba", "dushanba", "seshanba", "chorshanba", "payshanba", "juma", "shanba"];
const UZ_DAYS_SHORT = ["Ya", "Du", "Se", "Ch", "Pa", "Ju", "Sh"];
const asDate = (value) => (value instanceof Date ? value : new Date(String(value).length === 10 ? `${value}T00:00:00` : value));
function formatDay(value, { weekday = "short", month = "long", year = false } = {}) {
  const date = asDate(value);
  if (lang === "uz") {
    const day = weekday ? `${weekday === "long" ? UZ_DAYS[date.getDay()] : UZ_DAYS_SHORT[date.getDay()]}, ` : "";
    return `${day}${date.getDate()}-${UZ_MONTHS[date.getMonth()]}${year ? ` ${date.getFullYear()}` : ""}`;
  }
  return date.toLocaleDateString(dateLocale(), { ...(weekday ? { weekday } : {}), day: "numeric", month, ...(year ? { year: "numeric" } : {}) });
}
const formatTime = (value) => asDate(value).toLocaleTimeString(dateLocale(), { hour: "2-digit", minute: "2-digit", hour12: false });
const weekdayShort = (date) => (lang === "uz" ? UZ_DAYS_SHORT[date.getDay()] : date.toLocaleDateString(dateLocale(), { weekday: "short" }));
const monthShort = (date) => (lang === "uz" ? UZ_MONTHS[date.getMonth()].slice(0, 3) : date.toLocaleDateString(dateLocale(), { month: "short" }));
const dayLabel = (iso) => formatDay(iso, { weekday: "short", month: lang === "uz" ? "long" : "short" });
const statusTone = (status) => (BAD_STATUSES.includes(status) ? "is-bad" : DONE_STATUSES.includes(status) ? "is-done" : GOOD_STATUSES.includes(status) ? "is-good" : "");
const statusPill = (status) => el("span", { class: `ff-status ${statusTone(status)}`, text: t(`ffStatus${status}`) || status });

// ---------- Checkout ----------

// What the buyer typed stays while the basket redraws (quantity, language).
const checkoutDraft = { method: "PICKUP", perSeller: false, seller: {}, places: {}, name: "", phone: "", address: {}, date: null, slot: null };
let deliveryOptions = null;
let deliveryOptionsKey = "";

async function loadDeliveryOptions(entries) {
  const key = entries.map((entry) => entry.offer_id).join(",");
  if (deliveryOptions && deliveryOptionsKey === key) return deliveryOptions;
  const response = await fetch(`/api/v1/delivery/options?offers=${key}`);
  if (!response.ok) throw new Error(t("searchUnavailable"));
  deliveryOptions = await response.json();
  deliveryOptionsKey = key;
  return deliveryOptions;
}

const sellerMethod = (supplierId) => (checkoutDraft.perSeller ? checkoutDraft.seller[supplierId] || checkoutDraft.method : checkoutDraft.method);

function methodChoice(current, onPick, { compact = false, deliveryOff = false } = {}) {
  const group = el("div", { class: `ff-methods${compact ? " is-compact" : ""}`, role: "radiogroup" });
  ["PICKUP", "DELIVERY"].forEach((method) => {
    const off = method === "DELIVERY" && deliveryOff;
    group.append(el("button", {
      type: "button",
      role: "radio",
      class: `ff-method${current === method ? " is-active" : ""}`,
      "aria-checked": String(current === method),
      disabled: off,
      onclick: () => onPick(method),
    }, [
      compact ? null : el("span", { class: "ff-method-icon", "aria-hidden": "true", html: method === "PICKUP" ? ICON_STORE : ICON_TRUCK }),
      el("span", { class: "ff-method-text" }, [
        el("strong", { text: compact ? t(`ffMethod${method}`) : t(`ff${method}`) }),
        compact ? null : el("span", { text: off ? t("ffDeliveryOff") : t(`ff${method}Hint`) }),
      ]),
    ]));
  });
  return group;
}

const ICON_STORE = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9.5 4.6 4h14.8L21 9.5"/><path d="M3 9.5h18v1.2a3 3 0 0 1-6 0 3 3 0 0 1-6 0 3 3 0 0 1-6 0Z"/><path d="M4.5 13.4V20h15v-6.6"/><path d="M10 20v-4.5h4V20"/></svg>';
const ICON_TRUCK = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M2.5 6h11v10h-11z"/><path d="M13.5 9.5h4.2l3.3 3.6V16h-7.5"/><circle cx="6.5" cy="17.5" r="1.8"/><circle cx="17" cy="17.5" r="1.8"/></svg>';

function textInput(key, label, { required = false, max = 300, autocomplete = null, inputmode = null, store = checkoutDraft.address } = {}) {
  const input = el("input", { maxlength: String(max), value: store[key] || "", autocomplete, inputmode, required });
  input.addEventListener("input", () => { store[key] = input.value; });
  return field(label, input);
}

function calendar(days, onPick) {
  if (!days.length) return el("p", { class: "muted", text: t("ffDeliveryOff") });
  const open = new Map(days.map((day) => [day.date, day]));
  const first = new Date(`${days[0].date}T00:00:00`);
  const last = new Date(`${days[days.length - 1].date}T00:00:00`);
  const start = new Date(first);
  start.setDate(start.getDate() - ((start.getDay() + 6) % 7));  // from Monday
  const grid = el("div", { class: "ff-calendar", role: "grid", "aria-label": t("ffDay") });
  for (let i = 0; i < 7; i += 1) {
    const sample = new Date(start);
    sample.setDate(start.getDate() + i);
    grid.append(el("span", { class: "ff-weekday", "aria-hidden": "true", text: weekdayShort(sample) }));
  }
  for (let cursor = new Date(start); cursor <= last; cursor.setDate(cursor.getDate() + 1)) {
    const iso = `${cursor.getFullYear()}-${String(cursor.getMonth() + 1).padStart(2, "0")}-${String(cursor.getDate()).padStart(2, "0")}`;
    const available = open.has(iso);
    grid.append(el("button", {
      type: "button",
      class: `ff-day${checkoutDraft.date === iso ? " is-active" : ""}`,
      disabled: !available,
      "aria-pressed": String(checkoutDraft.date === iso),
      "aria-label": formatDay(iso, { weekday: "long" }),
      onclick: () => onPick(iso),
    }, [
      el("span", { class: "ff-day-num", text: String(cursor.getDate()) }),
      cursor.getDate() === 1 || cursor.getTime() === start.getTime() ? el("span", { class: "ff-day-month", text: monthShort(cursor) }) : null,
    ]));
  }
  return grid;
}

function checkoutForm(entries) {
  const slot = el("div", { class: "ff-checkout" }, [el("p", { class: "muted", text: t("loading") || "…" })]);
  loadDeliveryOptions(entries).then((options) => renderCheckout(slot, entries, options))
    .catch(() => fill(slot, basketReserveForm(entries)));  // the plain reservation still works
  return slot;
}

function renderCheckout(slot, entries, options) {
  const available = entries.filter((entry) => basketOffers.has(entry.offer_id));
  const sellers = options.sellers.filter((seller) => available.some((entry) => basketOffers.get(entry.offer_id).offer.supplier.id === seller.supplier_id));
  const deliveryOff = !options.delivery_available;
  if (deliveryOff) checkoutDraft.method = "PICKUP";
  const redraw = () => renderCheckout(slot, entries, options);
  // A logged-in buyer's details and saved address are filled in.
  const account = typeof currentAccount !== "undefined" ? currentAccount : null;
  if (account) {
    if (!checkoutDraft.name) checkoutDraft.name = account.name;
    if (!checkoutDraft.phone) checkoutDraft.phone = account.phone;
  }
  const ADDRESS_KEYS = ["region", "district", "street", "building", "apartment", "details", "courier_note"];
  const useSaved = (address) => {
    checkoutDraft.address = address ? Object.fromEntries(ADDRESS_KEYS.map((key) => [key, address[key] || ""])) : {};
    checkoutDraft.savedAddress = address ? address.id : null;
  };
  if (account?.addresses.length && checkoutDraft.savedAddress === undefined && !checkoutDraft.address.region) {
    useSaved(account.addresses.find((address) => address.is_default) || account.addresses[0]);
  }
  const deliverySellers = sellers.filter((seller) => sellerMethod(seller.supplier_id) === "DELIVERY");
  const pickupSellers = sellers.filter((seller) => sellerMethod(seller.supplier_id) === "PICKUP");
  const status = el("p", { class: "reserve-status", role: "status" });
  const vin = vinField("basket");
  const note = el("input", { maxlength: "1000", placeholder: t("reserveNoteHint") });

  const perSeller = sellers.length > 1 && !deliveryOff ? el("label", { class: "ff-check" }, [
    el("input", { type: "checkbox", checked: checkoutDraft.perSeller, onclick: (event) => { checkoutDraft.perSeller = event.currentTarget.checked; redraw(); } }),
    el("span", { text: t("ffPerSeller") }),
  ]) : null;
  const sellerRows = checkoutDraft.perSeller ? el("div", { class: "ff-seller-methods" }, sellers.map((seller) => el("div", { class: "ff-seller-row" }, [
    el("strong", { text: seller.supplier_name }),
    methodChoice(sellerMethod(seller.supplier_id), (method) => { checkoutDraft.seller[seller.supplier_id] = method; redraw(); }, { compact: true, deliveryOff }),
  ]))) : null;

  // A seller with several places: the buyer picks where to collect.
  const places = pickupSellers.filter((seller) => seller.locations.length > 1).map((seller) => {
    const select = el("select", {}, seller.locations.map((location) => el("option", { value: String(location.id), text: `${location.name} · ${location.address}` })));
    select.value = String(checkoutDraft.places[seller.supplier_id] || seller.locations[0].id);
    checkoutDraft.places[seller.supplier_id] = Number(select.value);
    select.addEventListener("change", () => { checkoutDraft.places[seller.supplier_id] = Number(select.value); });
    return field(`${t("ffPlace")}: ${seller.supplier_name}`, select);
  });

  let deliveryBlock = null;
  if (deliverySellers.length) {
    const day = options.days.find((entry) => entry.date === checkoutDraft.date) || null;
    if (!day) checkoutDraft.date = null;
    if (day && !day.slots.some((entry) => entry.id === checkoutDraft.slot)) checkoutDraft.slot = day.slots[0]?.id ?? null;
    const region = el("select", { required: true }, [el("option", { value: "", text: "—" }), ...options.regions.map((name) => el("option", { value: name, text: name }))]);
    region.value = checkoutDraft.address.region || "";
    region.addEventListener("change", () => { checkoutDraft.address.region = region.value; });
    const courierNote = el("textarea", { maxlength: "1000" });
    courierNote.value = checkoutDraft.address.courier_note || "";
    courierNote.addEventListener("input", () => { checkoutDraft.address.courier_note = courierNote.value; });
    const fee = options.fee != null
      ? t("ffFeeEach", formatPrice(options.fee, options.currency), deliverySellers.length)
      : t("ffFeeLater");
    let savedPicker = null;
    if (account?.addresses.length) {
      savedPicker = el("select", {}, [
        ...account.addresses.map((address) => el("option", { value: String(address.id), text: address.label ? `${address.label}: ${address.street}, ${address.building}` : `${address.district}, ${address.street}, ${address.building}` })),
        el("option", { value: "", text: t("acNewAddress") }),
      ]);
      savedPicker.value = checkoutDraft.savedAddress ? String(checkoutDraft.savedAddress) : "";
      savedPicker.addEventListener("change", () => {
        useSaved(account.addresses.find((address) => String(address.id) === savedPicker.value) || null);
        redraw();
      });
    }
    const saveBox = account && !checkoutDraft.savedAddress ? el("label", { class: "ff-check" }, [
      el("input", { type: "checkbox", checked: checkoutDraft.saveAddress !== false, onclick: (event) => { checkoutDraft.saveAddress = event.currentTarget.checked; } }),
      el("span", { text: t("acSaveAddress") }),
    ]) : null;
    deliveryBlock = el("fieldset", { class: "ff-block" }, [
      el("legend", { text: t("ffAddress") }),
      savedPicker ? field(t("acSavedAddress"), savedPicker) : null,
      el("div", { class: "ff-address" }, [
        field(t("ffRegion"), region),
        textInput("district", t("ffDistrict"), { required: true, max: 150 }),
        textInput("street", t("ffStreet"), { required: true, autocomplete: "street-address" }),
        textInput("building", t("ffBuilding"), { required: true, max: 50 }),
        textInput("apartment", t("ffApartment"), { max: 50 }),
        textInput("details", t("ffDetails"), { max: 1000 }),
      ]),
      el("div", { class: "ff-when" }, [
        el("span", { class: "field-label", text: t("ffDay") }),
        calendar(options.days, (iso) => { checkoutDraft.date = iso; redraw(); }),
        day && day.slots.length ? el("div", { class: "ff-slots" }, [
          el("span", { class: "field-label", text: t("ffSlot") }),
          el("div", { class: "pill-row", role: "radiogroup" }, day.slots.map((entry) => el("button", {
            type: "button",
            role: "radio",
            class: `type-pill${checkoutDraft.slot === entry.id ? " is-active" : ""}`,
            "aria-checked": String(checkoutDraft.slot === entry.id),
            text: entry.label,
            onclick: () => { checkoutDraft.slot = entry.id; redraw(); },
          }))),
        ]) : null,
        el("p", { class: "ff-note", text: t("ffDayNote") }),
      ]),
      field(t("ffCourierNote"), courierNote),
      saveBox,
      el("div", { class: "ff-fee" }, [el("span", { text: t("ffFee") }), el("strong", { text: fee })]),
    ]);
  }

  const formNode = el("form", { class: "reserve-form basket-form ff-form", novalidate: true }, [
    el("h3", { class: "ff-title", text: t("ffHowTitle") }),
    methodChoice(checkoutDraft.method, (method) => { checkoutDraft.method = method; checkoutDraft.perSeller = false; redraw(); }, { deliveryOff }),
    perSeller,
    sellerRows,
    ...places,
    !account && typeof showAccount === "function" ? el("p", { class: "ff-note ac-hint" }, [
      `${t("acCheckoutHint")} `,
      el("button", { type: "button", class: "link-button", text: t("acLogin"), onclick: () => showAccount(true, () => showBasket()) }),
    ]) : null,
    el("fieldset", { class: "ff-block" }, [
      el("legend", { text: t("ffContact") }),
      el("div", { class: "ff-address" }, [
        textInput("name", t("ffName"), { required: true, max: 200, autocomplete: "name", store: checkoutDraft }),
        textInput("phone", t("ffPhone"), { required: true, max: 50, autocomplete: "tel", inputmode: "tel", store: checkoutDraft }),
      ]),
    ]),
    deliveryBlock,
    hasCar() ? el("p", { class: "reserve-car" }, [`${t("reserveCar")}: `, el("strong", { text: carLabel() })]) : null,
    vin.node,
    field(t("reserveNote"), note),
    el("button", { type: "submit", class: "primary-button", text: t("ffSubmit", available.length) }),
    status,
  ]);

  formNode.addEventListener("submit", async (event) => {
    event.preventDefault();
    const problem = (key) => { status.textContent = t(key); status.className = "reserve-status is-error"; };
    if ((checkoutDraft.name || "").trim().length < 2) return problem("ffErrName");
    if ((checkoutDraft.phone || "").replace(/\D/g, "").length < 7) return problem("ffErrPhone");
    const address = checkoutDraft.address;
    if (deliverySellers.length) {
      if (!address.region || !(address.district || "").trim() || !(address.street || "").trim() || !(address.building || "").trim()) return problem("ffErraddress");
      if (!checkoutDraft.date) return problem("ffErrdate_required");
    }
    const vinResult = await vin.check();
    if (vinResult && !vinResult.valid) { vin.input.focus(); return undefined; }
    const vinValue = vinResult?.vin || cleanVin(vin.input.value);
    const submit = formNode.querySelector("button[type=submit]");
    submit.disabled = true;
    status.textContent = t("ffSending");
    status.className = "reserve-status";
    let response = null;
    try {
      response = await postJson("/api/v1/reservations/basket", {
        session_id: pilotSessionId,
        items: available.map((entry) => ({ product_id: basketOffers.get(entry.offer_id).product_id, supplier_offer_id: entry.offer_id, quantity: entry.quantity })),
        phone: checkoutDraft.phone.trim(),
        vehicle_id: car.vehicle_id || null,
        vehicle_label: hasCar() ? carLabel() : null,
        vin: vinValue || null,
        note: note.value.trim() || null,
        fulfillment: {
          method: checkoutDraft.method,
          customer_name: checkoutDraft.name.trim(),
          phone: checkoutDraft.phone.trim(),
          seller_methods: Object.fromEntries(sellers.map((seller) => [seller.supplier_id, sellerMethod(seller.supplier_id)])),
          pickup_locations: Object.fromEntries(pickupSellers.filter((seller) => checkoutDraft.places[seller.supplier_id]).map((seller) => [seller.supplier_id, checkoutDraft.places[seller.supplier_id]])),
          address: deliverySellers.length ? {
            region: address.region, district: address.district, street: address.street, building: address.building,
            apartment: address.apartment || null, details: address.details || null, courier_note: address.courier_note || null,
          } : null,
          preferred_date: deliverySellers.length ? checkoutDraft.date : null,
          time_slot_id: deliverySellers.length ? checkoutDraft.slot : null,
        },
      });
    } catch { /* reported below */ }
    submit.disabled = false;
    const result = response && response.ok ? await response.json() : null;
    if (!result) {
      let code = null;
      try { code = (await response.json()).detail?.code; } catch { /* no details */ }
      if (code === "date_unavailable") { deliveryOptions = null; checkoutDraft.date = null; }
      return problem(code && STRINGS.en[`ffErr${code}`] ? `ffErr${code}` : "reserveError");
    }
    basket = basket.filter((entry) => !available.some((sent) => sent.offer_id === entry.offer_id));
    saveBasket();
    deliveryOptions = null;
    // A new address the buyer chose to keep goes to their account.
    if (account && deliverySellers.length && !checkoutDraft.savedAddress && checkoutDraft.saveAddress !== false) {
      const body = Object.fromEntries(ADDRESS_KEYS.map((key) => [key, (address[key] || "").trim() || null]));
      fetch("/api/v1/account/addresses", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })
        .then(() => loadAccount()).catch(() => {});
    }
    showOrder(result.order_number, true, true);
    return undefined;
  });
  fill(slot, formNode);
}

// ---------- One order ----------

let currentOrder = null;
let routeFrom = null;  // the buyer's position for this page only; never stored

async function showOrder(number, push = true, justPlaced = false) {
  if (push) history.pushState(null, "", `/?view=order&number=${encodeURIComponent(number)}`);
  showOnly(loading);
  scrollToContent();
  try {
    const response = await fetch(`/api/v1/orders/${encodeURIComponent(number)}?session_id=${encodeURIComponent(pilotSessionId)}`);
    if (response.status === 404) throw new Error(t("ffOrderNotFound"));
    if (!response.ok) throw new Error(t("searchUnavailable"));
    currentOrder = await response.json();
    currentOrder.justPlaced = justPlaced;
    renderOrder();
    markNoticesRead();
  } catch (error) {
    errorBox.textContent = error.message;
    showOnly(errorBox);
  }
}

function steps(group) {
  const map = group.method === "PICKUP" ? PICKUP_STEPS : DELIVERY_STEPS;
  const labels = t(`ffSteps${group.method}`);
  const reached = map[group.status];
  if (reached === undefined) return null;  // delayed, failed or cancelled: said in words instead
  return el("ol", { class: `status-steps ff-steps is-${labels.length}`, "aria-label": t(`ffStatus${group.status}`) }, labels.map((label, index) => el("li", {
    class: index < reached || (index === reached && DONE_STATUSES.includes(group.status)) ? "is-done" : index === reached ? "is-current" : "",
    "aria-current": index === reached ? "step" : null,
    text: label,
  })));
}

const itemLine = (item) => el("li", { class: item.status === "CANCELLED" ? "is-cancelled" : "" }, [
  el("button", { type: "button", class: "link-button", text: productName(item), onclick: () => openProduct(item.product_id) }),
  el("span", { class: "muted", text: [`× ${item.quantity}`, item.price != null ? formatPrice(Number(item.price) * item.quantity, item.currency) : null].filter(Boolean).join(" · ") }),
]);

function locationBlock(location) {
  return el("div", { class: "ff-place" }, [
    el("span", { class: "field-label", text: t("ffPickupAt") }),
    el("strong", { text: location.from_seller ? location.name : location.name }),
    location.address ? el("span", { text: [location.address, location.district, location.city].filter(Boolean).join(", ") }) : null,
    location.work_hours ? el("span", { class: "muted", text: `${t("ffHours")}: ${location.work_hours}` }) : null,
    location.instructions ? el("span", { class: "muted", text: location.instructions }) : null,
    location.from_seller ? el("span", { class: "ff-note", text: t("ffFromSeller") }) : null,
    el("div", { class: "ask-actions" }, [
      location.directions_url ? el("a", { class: "secondary-button", href: location.directions_url, target: "_blank", rel: "noopener", text: t("ffDirections") }) : null,
      location.phone ? el("a", { class: "secondary-button", href: `tel:${location.phone}`, text: t("call") }) : null,
    ]),
  ]);
}

function deliveryBlockOut(group) {
  const delivery = group.delivery;
  const rows = [
    [t("ffProvider"), delivery.provider === "mock" ? "Noor (test)" : delivery.provider === "noor" ? "Noor" : delivery.provider],
    delivery.tracking_number ? [t("ffTracking"), delivery.tracking_number] : null,
    group.preferred_date ? [t("ffWanted"), [dayLabel(group.preferred_date), group.time_slot_label].filter(Boolean).join(", ")] : null,
    delivery.confirmed_date
      ? [t("ffConfirmed"), [dayLabel(delivery.confirmed_date), delivery.confirmed_slot].filter(Boolean).join(", ")]
      : [t("ffConfirmed"), t("ffAwaiting")],
    delivery.fee != null ? [t("ffFee"), formatPrice(delivery.fee, delivery.currency)] : null,
  ].filter(Boolean);
  return el("div", { class: "ff-delivery" }, [
    el("dl", { class: "ff-facts" }, rows.flatMap(([label, value]) => [el("dt", { text: label }), el("dd", { text: value })])),
    delivery.booked ? null : el("p", { class: "ff-note", text: t("ffNotBooked") }),
  ]);
}

function historyBlock(group) {
  return el("details", { class: "ff-history" }, [
    el("summary", { text: t("ffHistory") }),
    el("ol", {}, [...group.history].reverse().map((event) => el("li", {}, [
      el("strong", { text: t(`ffStatus${event.status}`) || event.status }),
      el("span", { class: "muted", text: [`${formatDay(event.at, { weekday: false })}, ${formatTime(event.at)}`, t(`ffActor${event.actor}`)].join(" · ") }),
      event.note ? el("span", { class: "muted", text: event.note }) : null,
    ]))),
  ]);
}

function groupCard(group, order) {
  const lines = group.items.map((item) => `${productName(item)} × ${item.quantity}`).join("\n");
  const card = el("article", { class: `ff-group ${statusTone(group.status)}`, id: `part-${group.id}` }, [
    el("header", { class: "ff-group-head" }, [
      el("div", {}, [
        el("h3", { text: group.supplier_name }),
        el("span", { class: "ff-method-tag", text: t(`ffMethod${group.method}`) }),
      ]),
      statusPill(group.status),
    ]),
    steps(group),
    group.status === "PICKUP_DELAYED" ? el("p", { class: "ff-alert", text: t("ffDelayedNote") }) : null,
    group.status === "DELIVERY_FAILED" ? el("p", { class: "ff-alert", text: t("ffFailedNote") }) : null,
    el("ul", { class: "ff-items" }, group.items.map(itemLine)),
    group.method === "PICKUP" && group.location ? locationBlock(group.location) : null,
    group.method === "DELIVERY" && group.delivery ? deliveryBlockOut(group) : null,
    el("div", { class: "ask-actions" }, [
      group.supplier_telegram && !DONE_STATUSES.includes(group.status) && group.status !== "CANCELLED"
        ? el("a", { class: "secondary-button", href: telegramLink(group.supplier_telegram, t("ffTg", order.number, lines)), target: "_blank", rel: "noopener", text: t("ffMessageSeller") }) : null,
      group.can_cancel ? cancelControl(t("ffCancelPart"), t("ffCancelPartQ"), () => cancelPart(order.number, group.id)) : null,
    ]),
    historyBlock(group),
  ]);
  return card;
}

async function cancelPart(number, groupId) {
  try {
    const response = await postJson(`/api/v1/orders/${encodeURIComponent(number)}/cancel`, { session_id: pilotSessionId, group_id: groupId });
    if (!response.ok) return false;
    currentOrder = await response.json();
    renderOrder();
    return true;
  } catch { return false; }
}

function addressCard(order) {
  const address = order.address;
  const text = [address.region, address.district, address.street, address.building, address.apartment ? `kv. ${address.apartment}` : null].filter(Boolean).join(", ");
  const box = el("section", { class: "ff-card ff-address-card" });
  const view = () => fill(box,
    el("h3", { text: t("ffAddress") }),
    el("p", { text: text }),
    address.details ? el("p", { class: "muted", text: address.details }) : null,
    address.courier_note ? el("p", { class: "muted", text: address.courier_note }) : null,
    order.can_change_address
      ? el("button", { type: "button", class: "secondary-button", text: t("ffChange"), onclick: edit })
      : el("p", { class: "ff-note", text: t("ffChangeLate") }));
  const edit = () => {
    const store = { ...address };
    const status = el("p", { class: "reserve-status", role: "status" });
    const region = el("select", {}, (deliveryRegions || [address.region]).map((name) => el("option", { value: name, text: name })));
    region.value = address.region;
    const form = el("form", { class: "ff-address" }, [
      field(t("ffRegion"), region),
      textInput("district", t("ffDistrict"), { required: true, max: 150, store }),
      textInput("street", t("ffStreet"), { required: true, store }),
      textInput("building", t("ffBuilding"), { required: true, max: 50, store }),
      textInput("apartment", t("ffApartment"), { max: 50, store }),
      textInput("details", t("ffDetails"), { max: 1000, store }),
      textInput("courier_note", t("ffCourierNote"), { max: 1000, store }),
      el("div", { class: "ask-actions" }, [
        el("button", { type: "submit", class: "primary-button", text: t("ffSave") }),
        el("button", { type: "button", class: "secondary-button", text: t("ffCancel"), onclick: view }),
      ]),
      status,
    ]);
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      store.region = region.value;
      try {
        const response = await fetch(`/api/v1/orders/${encodeURIComponent(order.number)}/delivery`, {
          method: "PUT", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ session_id: pilotSessionId, address: {
            region: store.region, district: store.district, street: store.street, building: store.building,
            apartment: store.apartment || null, details: store.details || null, courier_note: store.courier_note || null,
          } }),
        });
        if (!response.ok) throw new Error();
        currentOrder = await response.json();
        renderOrder();
      } catch {
        status.textContent = t("ffErraddress");
        status.className = "reserve-status is-error";
      }
    });
    fill(box, el("h3", { text: t("ffAddress") }), form);
  };
  view();
  return box;
}
let deliveryRegions = null;
fetch("/api/v1/delivery/options").then((response) => response.json()).then((data) => { deliveryRegions = data.regions; }).catch(() => {});

function renderOrder() {
  const order = currentOrder;
  const total = order.groups.length;
  const pickups = order.groups.filter((group) => group.method === "PICKUP" && !DONE_STATUSES.includes(group.status) && group.status !== "CANCELLED");
  fill(
    orderView,
    el("button", { type: "button", class: "back secondary-button", text: t("back"), onclick: () => showReservations() }),
    order.justPlaced ? el("p", { class: "reserve-status is-ok", role: "status", text: t("ffPlacedTitle") }) : null,
    el("header", { class: "ff-order-head" }, [
      el("div", {}, [
        el("h2", { class: "page-title", text: t("ffOrder", order.number) }),
        el("p", { class: "muted", text: [t("ffPlacedOn", formatDay(order.created_at, { weekday: false })), order.customer_name, order.phone].join(" · ") }),
      ]),
      el("span", { class: `ff-status ${order.status === "COMPLETED" ? "is-done" : order.status === "CANCELLED" ? "is-bad" : ""}`, text: t(`ffOrder${order.status}`) }),
    ]),
    // Every seller's part at a glance: what is ready, what is still coming.
    el("section", { class: "ff-overview", "aria-label": t("ffDone", order.groups_done, total) }, [
      el("p", { class: "ff-progress-text", text: t("ffDone", order.groups_done, total) }),
      el("div", { class: "ff-progress", role: "presentation" }, order.groups.map((group) => el("span", { class: statusTone(group.status) }))),
      el("ul", { class: "ff-overview-list" }, order.groups.map((group) => el("li", {}, [
        el("a", { href: `#part-${group.id}`, text: group.supplier_name }),
        el("span", { class: "muted", text: t(`ffMethod${group.method}`) }),
        statusPill(group.status),
      ]))),
    ]),
    pickups.length ? routeSection(order) : null,
    order.address ? addressCard(order) : null,
    el("div", { class: "ff-groups" }, order.groups.map((group) => groupCard(group, order))),
  );
  showOnly(orderView);
}

// ---------- Pickup route and map ----------

function routeSection(order) {
  const section = el("section", { class: "ff-card ff-route" });
  const mapBox = el("div", { class: "ff-map", role: "region", "aria-label": t("ffRoute") });
  const list = el("ol", { class: "ff-stops" });
  const status = el("p", { class: "ff-note", role: "status" });
  const google = el("a", { class: "primary-button", target: "_blank", rel: "noopener", hidden: true, text: t("ffRouteGoogle") });
  const locate = el("button", {
    type: "button",
    class: "secondary-button",
    text: t("ffRouteStart"),
    onclick: () => {
      if (!navigator.geolocation) { status.textContent = t("ffLocateFail"); return; }
      status.textContent = t("ffLocating");
      navigator.geolocation.getCurrentPosition(
        (position) => { routeFrom = [position.coords.latitude, position.coords.longitude]; status.textContent = ""; load(); },
        () => { status.textContent = t("ffLocateFail"); },
        { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 },
      );
    },
  });
  fill(section,
    el("h3", { text: t("ffRoute") }),
    el("p", { class: "muted", text: t("ffRouteLead") }),
    mapBox,
    list,
    el("div", { class: "ask-actions" }, [google, locate]),
    status);
  const load = async () => {
    const params = new URLSearchParams({ session_id: pilotSessionId });
    if (routeFrom) { params.set("lat", routeFrom[0]); params.set("lng", routeFrom[1]); }
    let route;
    try {
      const response = await fetch(`/api/v1/orders/${encodeURIComponent(order.number)}/route?${params}`);
      if (!response.ok) throw new Error();
      route = await response.json();
    } catch { return; }
    fill(list, ...route.stops.map((stop, index) => el("li", {}, [
      el("span", { class: "ff-stop-num", "aria-hidden": "true", text: String(index + 1) }),
      el("div", { class: "ff-stop-text" }, [
        el("strong", { text: stop.supplier_name }),
        statusPill(stop.status),
        el("span", { class: "muted", text: [stop.location.address, stop.location.city].filter(Boolean).join(", ") }),
        el("span", { class: "ff-note", text: stop.location.latitude == null ? t("ffNoCoords") : stop.straight_km != null ? t("ffStraight", stop.straight_km) : "" }),
      ]),
      stop.location.directions_url ? el("a", { class: "secondary-button ff-go", href: stop.location.directions_url, target: "_blank", rel: "noopener", text: t("ffDirections") }) : null,
    ])));
    google.hidden = !route.google_maps_url;
    if (route.google_maps_url) google.href = route.google_maps_url;
    drawMap(mapBox, route.stops, status);
  };
  load();
  return section;
}

// Leaflet and OpenStreetMap, loaded only when an order has places to visit.
let leafletLoading = null;
function loadLeaflet() {
  if (window.L) return Promise.resolve(window.L);
  if (!leafletLoading) {
    leafletLoading = new Promise((resolve, reject) => {
      const css = el("link", { rel: "stylesheet", href: "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css", integrity: "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=", crossorigin: "" });
      const script = el("script", { src: "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js", integrity: "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=", crossorigin: "" });
      script.addEventListener("load", () => resolve(window.L));
      script.addEventListener("error", () => { leafletLoading = null; reject(new Error("map")); });
      document.head.append(css, script);
    });
  }
  return leafletLoading;
}

async function drawMap(box, stops, status) {
  const placed = stops.map((stop, index) => ({ stop, index })).filter(({ stop }) => stop.location.latitude != null);
  if (!placed.length) { box.hidden = true; return; }
  let L;
  try { L = await loadLeaflet(); } catch { box.hidden = true; status.textContent = t("ffMapFail"); return; }
  box.replaceChildren();
  const map = L.map(box, { scrollWheelZoom: false, tap: true });
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
  }).addTo(map);
  const points = [];
  placed.forEach(({ stop, index }) => {
    const point = [stop.location.latitude, stop.location.longitude];
    points.push(point);
    const icon = L.divIcon({ className: `ff-pin ${statusTone(stop.status)}`, html: `<span>${index + 1}</span>`, iconSize: [34, 34], iconAnchor: [17, 34], popupAnchor: [0, -30] });
    const popup = el("div", { class: "ff-popup" }, [
      el("strong", { text: stop.supplier_name }),
      el("span", { text: stop.location.address || "" }),
      stop.location.work_hours ? el("span", { text: `${t("ffHours")}: ${stop.location.work_hours}` }) : null,
      stop.location.directions_url ? el("a", { href: stop.location.directions_url, target: "_blank", rel: "noopener", text: t("ffDirections") }) : null,
    ]);
    L.marker(point, { icon, title: stop.supplier_name, alt: stop.supplier_name }).addTo(map).bindPopup(popup);
  });
  if (routeFrom) {
    points.unshift(routeFrom);
    L.circleMarker(routeFrom, { radius: 8, color: "#2f6fe0", weight: 3, fillColor: "#fff", fillOpacity: 1 }).addTo(map);
  }
  if (points.length > 1) L.polyline(points, { color: "#0f1521", weight: 3, opacity: 0.55, dashArray: "6 8" }).addTo(map);
  if (points.length === 1) map.setView(points[0], 15);
  else map.fitBounds(points, { padding: [36, 36] });
}

// ---------- My orders, and updates ----------

let myOrders = [];
let notices = [];

async function loadOrders() {
  try {
    const [orders, news] = await Promise.all([
      fetch(`/api/v1/orders?session_id=${encodeURIComponent(pilotSessionId)}`).then((response) => (response.ok ? response.json() : [])),
      fetch(`/api/v1/notifications?session_id=${encodeURIComponent(pilotSessionId)}`).then((response) => (response.ok ? response.json() : [])),
    ]);
    myOrders = orders;
    notices = news;
  } catch { /* the reservations still show */ }
  renderNoticeBadge();
  return myOrders;
}

function renderNoticeBadge() {
  const button = $("#my-reservations");
  if (!button) return;
  const unread = notices.filter((notice) => !notice.read).length;
  let dot = button.querySelector(".notice-dot");
  if (!dot) { dot = el("span", { class: "notice-dot", "aria-hidden": "true" }); button.append(dot); }
  dot.hidden = !unread;
  dot.textContent = unread ? String(unread) : "";
}

async function markNoticesRead() {
  if (!notices.some((notice) => !notice.read)) return;
  try {
    await postJson("/api/v1/notifications/read", { session_id: pilotSessionId });
    notices.forEach((notice) => { notice.read = true; });
    renderNoticeBadge();
  } catch { /* shown again next time */ }
}

// Placed above the reservations list in "My orders".
function ordersSection() {
  if (!myOrders.length) return null;
  const unread = notices.filter((notice) => !notice.read);
  return el("section", { class: "ff-orders" }, [
    el("h3", { class: "ff-section-title", text: t("ffMyOrders") }),
    unread.length ? el("ul", { class: "ff-news", "aria-label": t("ffNews") }, unread.slice(0, 5).map((notice) => el("li", {}, [
      el("button", { type: "button", class: "link-button", text: `${notice.order_number} · ${notice.supplier_name || ""}`, onclick: () => showOrder(notice.order_number) }),
      statusPill(notice.status),
    ]))) : null,
    ...myOrders.map((order) => el("article", { class: "reservation-card ff-order-card" }, [
      el("div", { class: "ff-order-card-head" }, [
        el("h3", {}, [el("button", { type: "button", class: "link-button", text: t("ffOrder", order.number), onclick: () => showOrder(order.number) })]),
        el("span", { class: `ff-status ${order.status === "COMPLETED" ? "is-done" : order.status === "CANCELLED" ? "is-bad" : ""}`, text: t(`ffOrder${order.status}`) }),
      ]),
      el("p", { class: "muted", text: [formatDay(order.created_at, { weekday: false }), t("ffDone", order.groups_done, order.groups.length)].join(" · ") }),
      el("div", { class: "ff-progress", role: "presentation" }, order.groups.map((group) => el("span", { class: statusTone(group.status) }))),
      el("ul", { class: "ff-overview-list" }, order.groups.map((group) => el("li", {}, [
        el("span", { text: group.supplier_name }),
        el("span", { class: "muted", text: `${t(`ffMethod${group.method}`)} · ${t("ffItems", group.items.length)}` }),
        statusPill(group.status),
      ]))),
      el("button", { type: "button", class: "secondary-button", text: t("ffOpenOrder"), onclick: () => showOrder(order.number) }),
    ])),
    el("h3", { class: "ff-section-title", text: t("ffOtherReservations") }),
  ]);
}

// Reservations that belong to an order are shown in it, not again below.
function orderedReservationIds() {
  return new Set(myOrders.flatMap((order) => order.groups.flatMap((group) => group.items.map((item) => item.reservation_id))));
}

document.addEventListener("megaparts:language", () => {
  if (!orderView.hidden && currentOrder) renderOrder();
});
loadOrders();
