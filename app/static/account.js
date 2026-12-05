// Customer accounts: log in with phone and password; the profile page; the account keeps
// orders on every device, addresses for checkout, cars and favourite sellers.
// Loaded after app.js and orders.js and uses their helpers.

Object.assign(STRINGS.uz, {
  acOrSms: "yoki SMS kod bilan",
  acGetCode: "Kod olish",
  acCodeSent: (phone) => `Kod ${phone} raqamiga yuborildi`,
  acCodeLabel: "SMS’dagi 6 xonali kod",
  acResend: "Kodni qayta yuborish",
  acResendIn: (time) => `Qayta yuborish: ${time}`,
  acOtherNumber: "Boshqa raqam",
  acWithPassword: "Parol bilan kirish",
  acWithSms: "SMS kod bilan kirish",
  acNameTitle: "Raqam tasdiqlandi",
  acNameLead: "Siz MegaParts’da birinchi marta ekansiz. Ismingizni yozing — akkaunt yaratiladi.",
  acSmsTestNote: "Sinov rejimi: SMS hali yuborilmaydi. Kodni MegaParts xodimlaridan so‘rang.",
  acSendCode: "Yangi raqamga kod yuborish",
  acConfirm: "Tasdiqlash",
  acPhoneChanged: "Raqam o‘zgartirildi va tasdiqlandi",
  acVerified: "tasdiqlangan",
  acErrcode_wrong_sms: "Kod noto‘g‘ri. SMS’dagi kodni tekshiring.",
  acErrcode_expired_sms: "Kod eskirdi. Yangi kod oling.",
  acErrsms_wait: "Kod hozirgina yuborildi. Bir daqiqadan so‘ng qayta so‘rang.",
  acErrsms_too_many: "Juda ko‘p kod so‘raldi. Keyinroq urinib ko‘ring.",
  acErrsms_daily_limit: "Bugun SMS orqali kirish to‘xtatilgan. Telegram orqali kiring yoki MegaParts’ga qo‘ng‘iroq qiling.",
  acErrsms_failed: "SMS yuborilmadi. Bir daqiqadan so‘ng qayta urinib ko‘ring.",
  acErrsms_off: "SMS orqali kirish hozircha ishlamayapti.",
  acErrphone_not_uz: "Kod faqat O‘zbekiston raqamlariga (+998) yuboriladi.",
  acErrphone_same: "Bu sizning hozirgi raqamingiz.",
  acErrphone_taken_other: "Bu raqam boshqa akkauntga tegishli.",
  acErrpassword_login_off: "Endi SMS kod bilan kiriladi.",
  acErruse_sms_code: "Yangi raqamni SMS kod bilan tasdiqlang.",
  acTelegram: "Telegram orqali kirish",
  acOr: "yoki telefon va parol bilan",
  acTgTitle: "Telegram orqali kirish",
  acTgSteps: ["Telegram’ni oching va «Start» tugmasini bosing.", "Birinchi marta: telefon raqamingizni bot tugmasi bilan yuboring.", "Bot yuborgan 6 xonali kodni shu yerga yozing."],
  acTgOpen: "Telegram’ni ochish",
  acTgCode: "Bot yuborgan kod",
  acTgBack: "Telefon va parol bilan kirish",
  acErrcode_wrong: "Kod noto‘g‘ri. Botdagi oxirgi kodni yozing.",
  acErrcode_expired: "Kod eskirdi. «Telegram orqali kirish»ni qayta bosing.",
  acErrtg_not_ready: "Avval Telegram’da botni oching va «Start» bosing.",
  acErrtg_unknown: "Qaytadan boshlang: «Telegram orqali kirish».",
  acErrtelegram_off: "Telegram orqali kirish hozircha ishlamayapti.",
  acTelegramLinked: (name) => `Telegram ulangan${name ? `: @${name}` : ""}`,
  acSetPassword: "Parol o‘rnatish",
  acSetPasswordNote: "Siz Telegram orqali kirgansiz. Parol o‘rnatsangiz, telefon raqam bilan ham kira olasiz.",
  account: "Kabinet",
  acLogin: "Kirish",
  acRegister: "Ro‘yxatdan o‘tish",
  acLoginTitle: "MegaParts’ga kirish",
  acLead: "Akkaunt buyurtmalaringizni har bir qurilmada saqlaydi, manzillar va mashinalaringizni eslab qoladi.",
  acPhone: "Telefon raqami",
  acName: "Ismingiz",
  acPassword: "Parol",
  acPasswordNew: "Parol (kamida 8 ta belgi)",
  acShowPassword: "Parolni ko‘rsatish",
  acSubmitLogin: "Kirish",
  acSubmitRegister: "Akkaunt yaratish",
  acForgot: "Parolni unutdingizmi? MegaParts xodimlari sizga vaqtinchalik parol beradi.",
  acErrphone_invalid: "Raqamni +998 90 123 45 67 ko‘rinishida yozing",
  acErrphone_taken: "Bu raqam bilan akkaunt bor: kiring",
  acErrpassword_short: "Parol kamida 8 ta belgidan iborat bo‘lsin",
  acErrwrong_login: "Telefon raqami yoki parol noto‘g‘ri",
  acErrtoo_many: "Juda ko‘p xato urinish. Birozdan so‘ng qayta urinib ko‘ring.",
  acErrpassword_wrong: "Parol noto‘g‘ri",
  acErrname: "Ismingizni yozing",
  acErrgeneric: "Saqlanmadi. Qayta urinib ko‘ring.",
  acHello: (name) => `Salom, ${name}`,
  acOrders: (n) => `Buyurtmalarim (${n})`,
  acProfile: "Shaxsiy ma’lumotlar",
  acPhoneChangeNote: "Raqamni o‘zgartirish uchun parolingizni yozing",
  acSave: "Saqlash",
  acSaved: "Saqlandi",
  acAddresses: "Manzillarim",
  acNoAddresses: "Manzil saqlanmagan. Buyurtma berishda manzilni saqlab qo‘yishingiz mumkin.",
  acAddAddress: "Manzil qo‘shish",
  acLabel: "Nomi (masalan: Uy, Ish)",
  acDefault: "Asosiy",
  acMakeDefault: "Asosiy qilish",
  acEdit: "Tahrirlash",
  acDelete: "O‘chirish",
  acCars: "Mashinalarim",
  acNoCars: "Mashina tanlanmagan. Bosh sahifada mashinangizni tanlang: u shu yerda saqlanadi.",
  acChooseCar: "Mashina tanlash",
  acFavourites: "Sevimli sotuvchilar",
  acNoFavourites: "Detal sahifasida sotuvchi yonidagi ☆ bilan qo‘shing.",
  acPasswordTitle: "Parolni o‘zgartirish",
  acCurrent: "Hozirgi parol",
  acNew: "Yangi parol",
  acLogout: "Chiqish",
  acLogoutAll: "Barcha qurilmalardan chiqish",
  acLogoutAllNote: "Boshqa telefon va kompyuterlardagi kirishlar ham tugaydi.",
  acCheckoutHint: "Akkauntingiz bormi? Kiring: buyurtmalaringiz har bir qurilmada saqlanadi.",
  acSavedAddress: "Saqlangan manzil",
  acNewAddress: "Yangi manzil",
  acSaveAddress: "Bu manzilni saqlab qo‘yish",
});

Object.assign(STRINGS.ru, {
  acOrSms: "или по коду из SMS",
  acGetCode: "Получить код",
  acCodeSent: (phone) => `Код отправлен на номер ${phone}`,
  acCodeLabel: "6-значный код из SMS",
  acResend: "Отправить код ещё раз",
  acResendIn: (time) => `Повторно через ${time}`,
  acOtherNumber: "Другой номер",
  acWithPassword: "Войти по паролю",
  acWithSms: "Войти по коду из SMS",
  acNameTitle: "Номер подтверждён",
  acNameLead: "Вы впервые на MegaParts. Напишите своё имя — аккаунт будет создан.",
  acSmsTestNote: "Тестовый режим: SMS пока не отправляются. Код можно узнать у сотрудников MegaParts.",
  acSendCode: "Отправить код на новый номер",
  acConfirm: "Подтвердить",
  acPhoneChanged: "Номер изменён и подтверждён",
  acVerified: "подтверждён",
  acErrcode_wrong_sms: "Неверный код. Проверьте код в SMS.",
  acErrcode_expired_sms: "Код устарел. Получите новый.",
  acErrsms_wait: "Код только что отправлен. Запросите снова через минуту.",
  acErrsms_too_many: "Слишком много запросов кода. Попробуйте позже.",
  acErrsms_daily_limit: "Вход по SMS на сегодня приостановлен. Войдите через Telegram или позвоните в MegaParts.",
  acErrsms_failed: "SMS не отправлено. Попробуйте через минуту.",
  acErrsms_off: "Вход по SMS пока не работает.",
  acErrphone_not_uz: "Код отправляется только на номера Узбекистана (+998).",
  acErrphone_same: "Это ваш текущий номер.",
  acErrphone_taken_other: "Этот номер принадлежит другому аккаунту.",
  acErrpassword_login_off: "Теперь вход — по коду из SMS.",
  acErruse_sms_code: "Подтвердите новый номер кодом из SMS.",
  acTelegram: "Войти через Telegram",
  acOr: "или по телефону и паролю",
  acTgTitle: "Вход через Telegram",
  acTgSteps: ["Откройте Telegram и нажмите «Start».", "В первый раз: отправьте свой номер кнопкой бота.", "Введите здесь 6-значный код, который пришлёт бот."],
  acTgOpen: "Открыть Telegram",
  acTgCode: "Код от бота",
  acTgBack: "Войти по телефону и паролю",
  acErrcode_wrong: "Неверный код. Введите последний код из бота.",
  acErrcode_expired: "Код устарел. Нажмите «Войти через Telegram» ещё раз.",
  acErrtg_not_ready: "Сначала откройте бота в Telegram и нажмите «Start».",
  acErrtg_unknown: "Начните заново: «Войти через Telegram».",
  acErrtelegram_off: "Вход через Telegram сейчас не работает.",
  acTelegramLinked: (name) => `Telegram подключён${name ? `: @${name}` : ""}`,
  acSetPassword: "Установить пароль",
  acSetPasswordNote: "Вы вошли через Telegram. С паролем можно будет входить и по номеру телефона.",
  account: "Кабинет",
  acLogin: "Вход",
  acRegister: "Регистрация",
  acLoginTitle: "Вход в MegaParts",
  acLead: "Аккаунт хранит ваши заказы на любом устройстве и помнит адреса и машины.",
  acPhone: "Номер телефона",
  acName: "Ваше имя",
  acPassword: "Пароль",
  acPasswordNew: "Пароль (не меньше 8 символов)",
  acShowPassword: "Показать пароль",
  acSubmitLogin: "Войти",
  acSubmitRegister: "Создать аккаунт",
  acForgot: "Забыли пароль? Сотрудники MegaParts дадут вам временный пароль.",
  acErrphone_invalid: "Напишите номер в виде +998 90 123 45 67",
  acErrphone_taken: "С этим номером уже есть аккаунт: войдите",
  acErrpassword_short: "Пароль должен быть не короче 8 символов",
  acErrwrong_login: "Неверный номер телефона или пароль",
  acErrtoo_many: "Слишком много неудачных попыток. Попробуйте чуть позже.",
  acErrpassword_wrong: "Неверный пароль",
  acErrname: "Напишите ваше имя",
  acErrgeneric: "Не сохранилось. Попробуйте ещё раз.",
  acHello: (name) => `Здравствуйте, ${name}`,
  acOrders: (n) => `Мои заказы (${n})`,
  acProfile: "Личные данные",
  acPhoneChangeNote: "Чтобы сменить номер, введите пароль",
  acSave: "Сохранить",
  acSaved: "Сохранено",
  acAddresses: "Мои адреса",
  acNoAddresses: "Адресов нет. Адрес можно сохранить при оформлении заказа.",
  acAddAddress: "Добавить адрес",
  acLabel: "Название (например: Дом, Работа)",
  acDefault: "Основной",
  acMakeDefault: "Сделать основным",
  acEdit: "Изменить",
  acDelete: "Удалить",
  acCars: "Мои машины",
  acNoCars: "Машина не выбрана. Выберите её на главной: она сохранится здесь.",
  acChooseCar: "Выбрать машину",
  acFavourites: "Любимые продавцы",
  acNoFavourites: "Добавьте продавца звёздочкой ☆ на странице детали.",
  acPasswordTitle: "Сменить пароль",
  acCurrent: "Текущий пароль",
  acNew: "Новый пароль",
  acLogout: "Выйти",
  acLogoutAll: "Выйти на всех устройствах",
  acLogoutAllNote: "Входы на других телефонах и компьютерах тоже закончатся.",
  acCheckoutHint: "Есть аккаунт? Войдите: заказы сохранятся на всех устройствах.",
  acSavedAddress: "Сохранённый адрес",
  acNewAddress: "Новый адрес",
  acSaveAddress: "Сохранить этот адрес",
});

Object.assign(STRINGS.en, {
  acOrSms: "or with a code by SMS",
  acGetCode: "Get a code",
  acCodeSent: (phone) => `The code was sent to ${phone}`,
  acCodeLabel: "6-digit code from the SMS",
  acResend: "Send the code again",
  acResendIn: (time) => `Send again in ${time}`,
  acOtherNumber: "Another number",
  acWithPassword: "Log in with a password",
  acWithSms: "Log in with an SMS code",
  acNameTitle: "Number confirmed",
  acNameLead: "You are new to MegaParts. Write your name and the account is made.",
  acSmsTestNote: "Test mode: no SMS are sent yet. Ask MegaParts staff for the code.",
  acSendCode: "Send a code to the new number",
  acConfirm: "Confirm",
  acPhoneChanged: "Number changed and confirmed",
  acVerified: "confirmed",
  acErrcode_wrong_sms: "Wrong code. Check the code in the SMS.",
  acErrcode_expired_sms: "The code has expired. Get a new one.",
  acErrsms_wait: "A code was just sent. Ask again in a minute.",
  acErrsms_too_many: "Too many codes asked for. Try again later.",
  acErrsms_daily_limit: "Sign-in by SMS is paused for today. Use Telegram or call MegaParts.",
  acErrsms_failed: "The SMS was not sent. Try again in a minute.",
  acErrsms_off: "Sign-in by SMS is not working yet.",
  acErrphone_not_uz: "Codes go to Uzbek numbers (+998) only.",
  acErrphone_same: "This is already your number.",
  acErrphone_taken_other: "This number belongs to another account.",
  acErrpassword_login_off: "You now sign in with an SMS code.",
  acErruse_sms_code: "Confirm the new number with an SMS code.",
  acTelegram: "Log in with Telegram",
  acOr: "or with phone and password",
  acTgTitle: "Log in with Telegram",
  acTgSteps: ["Open Telegram and press Start.", "The first time: send your phone number with the bot’s button.", "Type the 6-digit code the bot sends here."],
  acTgOpen: "Open Telegram",
  acTgCode: "Code from the bot",
  acTgBack: "Log in with phone and password",
  acErrcode_wrong: "Wrong code. Type the latest code from the bot.",
  acErrcode_expired: "The code has expired. Press “Log in with Telegram” again.",
  acErrtg_not_ready: "First open the bot in Telegram and press Start.",
  acErrtg_unknown: "Start again: “Log in with Telegram”.",
  acErrtelegram_off: "Telegram login is not working right now.",
  acTelegramLinked: (name) => `Telegram connected${name ? `: @${name}` : ""}`,
  acSetPassword: "Set a password",
  acSetPasswordNote: "You logged in with Telegram. With a password you can also log in with your phone number.",
  account: "Account",
  acLogin: "Log in",
  acRegister: "Sign up",
  acLoginTitle: "Log in to MegaParts",
  acLead: "An account keeps your orders on every device and remembers your addresses and cars.",
  acPhone: "Phone number",
  acName: "Your name",
  acPassword: "Password",
  acPasswordNew: "Password (at least 8 characters)",
  acShowPassword: "Show password",
  acSubmitLogin: "Log in",
  acSubmitRegister: "Create account",
  acForgot: "Forgot your password? MegaParts staff can give you a temporary one.",
  acErrphone_invalid: "Write the number as +998 90 123 45 67",
  acErrphone_taken: "This number already has an account: log in",
  acErrpassword_short: "The password needs at least 8 characters",
  acErrwrong_login: "Wrong phone number or password",
  acErrtoo_many: "Too many wrong attempts. Try again a little later.",
  acErrpassword_wrong: "Wrong password",
  acErrname: "Write your name",
  acErrgeneric: "Not saved. Try again.",
  acHello: (name) => `Hello, ${name}`,
  acOrders: (n) => `My orders (${n})`,
  acProfile: "Your details",
  acPhoneChangeNote: "Enter your password to change the number",
  acSave: "Save",
  acSaved: "Saved",
  acAddresses: "My addresses",
  acNoAddresses: "No saved addresses. You can save one when you check out.",
  acAddAddress: "Add an address",
  acLabel: "Name (e.g. Home, Work)",
  acDefault: "Default",
  acMakeDefault: "Make default",
  acEdit: "Edit",
  acDelete: "Delete",
  acCars: "My cars",
  acNoCars: "No car chosen yet. Choose yours on the home page: it is kept here.",
  acChooseCar: "Choose a car",
  acFavourites: "Favourite sellers",
  acNoFavourites: "Add a seller with the ☆ on a part page.",
  acPasswordTitle: "Change password",
  acCurrent: "Current password",
  acNew: "New password",
  acLogout: "Log out",
  acLogoutAll: "Log out on all devices",
  acLogoutAllNote: "Logins on other phones and computers end too.",
  acCheckoutHint: "Have an account? Log in: your orders are kept on every device.",
  acSavedAddress: "Saved address",
  acNewAddress: "New address",
  acSaveAddress: "Save this address",
});

const accountView = $("#account-view");
let currentAccount = null;
let accountReturn = null;  // where to go back after logging in (the basket at checkout)
let accountSellerNames = null;
let telegramLogin = false;  // a bot is set up (TELEGRAM_BOT_TOKEN)
let smsLogin = false;       // codes by SMS are on (SMS_PROVIDER)
let smsTest = false;        // ...in test mode: nothing reaches phones yet
let passwordLogin = true;   // off once real SMS work

const accountError = async (response) => {
  try { return (await response.json()).detail?.code || null; } catch { return null; }
};
const accountText = (code) => (code && STRINGS.en[`acErr${code}`] ? t(`acErr${code}`) : t("acErrgeneric"));

async function loadAccount() {
  try {
    const response = await fetch("/api/v1/account/session");
    const data = response.ok ? await response.json() : {};
    currentAccount = data.account || null;
    telegramLogin = Boolean(data.telegram_login);
    smsLogin = Boolean(data.sms_login);
    smsTest = Boolean(data.sms_test);
    passwordLogin = data.password_login !== false;
  } catch { currentAccount = null; }
  renderAccountButton();
  return currentAccount;
}

function renderAccountButton() {
  const button = $("#account-button");
  if (!button) return;
  const label = button.querySelector(".topbar-label");
  label.textContent = currentAccount ? currentAccount.name.split(" ")[0] : t("acLogin");
  button.setAttribute("aria-label", currentAccount ? t("acHello", currentAccount.name) : t("acLogin"));
  button.classList.toggle("is-signed-in", Boolean(currentAccount));
  // The phone tab says "Log in" until there is an account, then "Profile".
  const tab = $('.tab[data-tab="account"] .tab-label');
  if (tab) tab.textContent = currentAccount ? t("tabProfile") : t("acLogin");
}

// ---------- Cars and favourite sellers follow the account ----------

const CAR_FIELDS = ["make", "model", "vehicle_id", "generation", "vin"];
const carForAccount = (entry) => Object.fromEntries(CAR_FIELDS.filter((key) => entry[key]).map((key) => [key, String(entry[key]).slice(0, key === "vin" ? 17 : 300)]));
let prefsTimer = null;

function pushPreferences() {
  clearTimeout(prefsTimer);
  prefsTimer = setTimeout(async () => {
    if (!currentAccount) return;
    try {
      const response = await fetch("/api/v1/account/preferences", {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ garage: garage.filter((entry) => entry.make).slice(0, 10).map(carForAccount), favourite_sellers: [...favSellers].slice(0, 50) }),
      });
      if (response.ok) currentAccount = await response.json();
    } catch { /* kept in this browser; sent with the next change */ }
  }, 600);
}

// Every change to the garage or the favourites is sent to the account.
const browserSet = storage.set;
storage.set = (key, value) => {
  browserSet(key, value);
  if (currentAccount && (key === "megaparts_garage" || key === "megaparts_fav_sellers")) pushPreferences();
  if (key === "megaparts_garage" && currentAccount && !accountView.hidden) {
    const cars = accountView.querySelector(".ac-cars");
    if (cars) cars.replaceWith(carsCard());
  }
};

// After logging in: this browser's cars and favourites join the account's.
function mergePreferences() {
  const fromAccount = (currentAccount.garage || []).filter((entry) => entry.make && !garage.some((own) => sameCar(own, entry)));
  garage = [...garage, ...fromAccount].slice(0, MAX_GARAGE);
  favSellers = new Set([...favSellers, ...(currentAccount.favourite_sellers || [])]);
  storage.set("megaparts_garage", JSON.stringify(garage));
  storage.set("megaparts_fav_sellers", JSON.stringify([...favSellers]));
  renderGarage();
}

// ---------- Logging in ----------

function afterLogin(account) {
  currentAccount = account;
  renderAccountButton();
  mergePreferences();
  if (window.loadOrders) loadOrders();
  const back = accountReturn;
  accountReturn = null;
  if (back) back();
  else renderProfile();
}

const TELEGRAM_ICON = '<svg viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M21.6 4.2 18.4 19.4c-.2 1-.9 1.3-1.8.8l-4.9-3.6-2.4 2.3c-.3.3-.5.5-1 .5l.3-5 9.2-8.3c.4-.4-.1-.6-.6-.2L5.9 13.1 1 11.6c-1-.3-1-1 .2-1.5L20.3 2.8c.9-.3 1.6.2 1.3 1.4Z"/></svg>';

function telegramButton() {
  return el("button", { type: "button", class: "tg-button", onclick: startTelegram }, [
    el("span", { class: "tg-icon", html: TELEGRAM_ICON }),
    el("span", { text: t("acTelegram") }),
  ]);
}

async function startTelegram() {
  let login = null;
  try {
    const response = await postJson("/api/v1/account/telegram/start", { session_id: pilotSessionId });
    if (response.ok) login = await response.json();
  } catch { /* shown below */ }
  const status = el("p", { class: "reserve-status", role: "status" });
  if (!login) { status.textContent = t("acErrtelegram_off"); status.className = "reserve-status is-error"; }
  const code = el("input", { inputmode: "numeric", autocomplete: "one-time-code", maxlength: "6", pattern: "[0-9]*", class: "tg-code" });
  const form = el("form", { class: "ac-form", novalidate: true }, [
    field(t("acTgCode"), code),
    el("button", { type: "submit", class: "primary-button", text: t("acSubmitLogin") }),
    status,
  ]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const fail = (text) => { status.textContent = text; status.className = "reserve-status is-error"; };
    if (code.value.replace(/\D/g, "").length !== 6) return fail(t("acErrcode_wrong"));
    let response = null;
    try { response = await postJson("/api/v1/account/telegram/verify", { token: login.token, code: code.value, session_id: pilotSessionId }); } catch { /* below */ }
    if (!response || !response.ok) return fail(accountText(response ? await accountError(response) : null));
    afterLogin(await response.json());
    return undefined;
  });
  fill(
    accountView,
    el("button", { type: "button", class: "back secondary-button", text: t("back"), onclick: () => renderLogin() }),
    el("section", { class: "ac-login" }, [
      el("h2", { class: "page-title", text: t("acTgTitle") }),
      el("ol", { class: "tg-steps" }, t("acTgSteps").map((step) => el("li", { text: step }))),
      login ? el("a", { class: "tg-button", href: login.bot_url, target: "_blank", rel: "noopener" }, [
        el("span", { class: "tg-icon", html: TELEGRAM_ICON }), el("span", { text: t("acTgOpen") }),
      ]) : null,
      login ? form : status,
      el("button", { type: "button", class: "link-button", text: smsLogin ? t("acWithSms") : t("acTgBack"), onclick: () => renderLogin() }),
    ]),
  );
  showOnly(accountView);
}

let accountMode = "login";

function passwordField(label, autocomplete) {
  const input = el("input", { type: "password", autocomplete, maxlength: "200", required: true });
  return { input, node: field(label, input) };
}

// ---------- Sign in with an SMS code ----------

// "+998901234567" -> "+998 90 123 45 67"
const phoneText = (phone) => phone.replace(/^\+998(\d{2})(\d{3})(\d{2})(\d{2})$/, "+998 $1 $2 $3 $4");
// The same error codes mean "the SMS code" here, not the Telegram one.
const smsError = (code) => accountText(code === "code_wrong" || code === "code_expired" ? `${code}_sms` : code === "phone_taken" ? "phone_taken_other" : code);
let smsTimer = 0;
const stopSmsTimer = () => { clearInterval(smsTimer); smsTimer = 0; };

// A button that counts down to "send again".
function resendButton(seconds, onResend) {
  const button = el("button", { type: "button", class: "link-button ac-resend" });
  let left = seconds;
  const draw = () => {
    button.disabled = left > 0;
    button.textContent = left > 0 ? t("acResendIn", `${Math.floor(left / 60)}:${String(left % 60).padStart(2, "0")}`) : t("acResend");
  };
  draw();
  stopSmsTimer();
  smsTimer = setInterval(() => { left -= 1; draw(); if (left <= 0) stopSmsTimer(); }, 1000);
  button.addEventListener("click", onResend);
  return button;
}

async function askCode(phone, purpose = "LOGIN") {
  let response = null;
  try { response = await postJson("/api/v1/account/sms/start", { phone, purpose, session_id: pilotSessionId }); } catch { /* below */ }
  if (response && response.ok) return { ok: true, data: await response.json() };
  return { ok: false, error: smsError(response ? await accountError(response) : "sms_failed") };
}

function codeInput(onComplete) {
  const input = el("input", { inputmode: "numeric", autocomplete: "one-time-code", maxlength: "6", pattern: "[0-9]*", class: "tg-code", required: true });
  // Six digits typed or pasted from the SMS: no need to press the button.
  input.addEventListener("input", () => {
    input.value = input.value.replace(/\D/g, "").slice(0, 6);
    if (input.value.length === 6) onComplete();
  });
  return input;
}

function smsShell(...children) {
  fill(
    accountView,
    el("button", { type: "button", class: "back secondary-button", text: t("back"), onclick: () => { stopSmsTimer(); history.length > 1 ? history.back() : showHome(); } }),
    el("section", { class: "ac-login" }, children),
  );
  showOnly(accountView);
}

function renderSmsPhone(prefill = "") {
  stopSmsTimer();
  const status = el("p", { class: "reserve-status", role: "status" });
  const phone = el("input", { type: "tel", inputmode: "tel", autocomplete: "tel", maxlength: "30", required: true, placeholder: "+998 90 123 45 67", value: prefill });
  const submit = el("button", { type: "submit", class: "primary-button", text: t("acGetCode") });
  const form = el("form", { class: "ac-form", novalidate: true }, [field(t("acPhone"), phone), submit, status]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const fail = (text) => { status.textContent = text; status.className = "reserve-status is-error"; };
    if (phone.value.replace(/\D/g, "").length < 9) return fail(t("acErrphone_invalid"));
    submit.disabled = true;
    const sent = await askCode(phone.value);
    submit.disabled = false;
    if (!sent.ok) return fail(sent.error);
    renderSmsCode(sent.data, phone.value);
    return undefined;
  });
  smsShell(
    el("h2", { class: "page-title", text: t("acLoginTitle") }),
    el("p", { class: "muted", text: t("acLead") }),
    telegramLogin ? telegramButton() : null,
    telegramLogin ? el("p", { class: "ac-or", text: t("acOrSms") }) : null,
    form,
    smsTest ? el("p", { class: "ff-note ac-test-note", text: t("acSmsTestNote") }) : null,
    passwordLogin ? el("button", { type: "button", class: "link-button", text: t("acWithPassword"), onclick: () => { accountMode = "login"; renderLogin(true); } }) : null,
  );
  phone.focus({ preventScroll: true });
}

function renderSmsCode(started, typed) {
  const status = el("p", { class: "reserve-status", role: "status" });
  const submit = el("button", { type: "submit", class: "primary-button", text: t("acSubmitLogin") });
  let busy = false;
  const check = async () => {
    if (busy) return;
    const fail = (text) => { status.textContent = text; status.className = "reserve-status is-error"; code.focus(); code.select(); };
    if (code.value.length !== 6) { fail(t("acErrcode_wrong_sms")); return; }
    busy = true;
    submit.disabled = true;
    let response = null;
    try { response = await postJson("/api/v1/account/sms/verify", { token: started.token, code: code.value, session_id: pilotSessionId }); } catch { /* below */ }
    busy = false;
    submit.disabled = false;
    if (!response || !response.ok) { fail(smsError(response ? await accountError(response) : null)); return; }
    const result = await response.json();
    stopSmsTimer();
    if (result.needs_name) renderSmsName(started);
    else afterLogin(result.account);
  };
  const code = codeInput(check);
  const form = el("form", { class: "ac-form", novalidate: true }, [field(t("acCodeLabel"), code), submit, status]);
  form.addEventListener("submit", (event) => { event.preventDefault(); check(); });
  const resend = resendButton(started.resend_in, async () => {
    const again = await askCode(typed);
    if (again.ok) renderSmsCode(again.data, typed);
    else { status.textContent = again.error; status.className = "reserve-status is-error"; }
  });
  smsShell(
    el("h2", { class: "page-title", text: t("acLoginTitle") }),
    el("p", { class: "muted", text: t("acCodeSent", phoneText(started.phone)) }),
    form,
    el("div", { class: "ac-code-links" }, [
      resend,
      el("button", { type: "button", class: "link-button", text: t("acOtherNumber"), onclick: () => renderSmsPhone(typed) }),
    ]),
    started.test_mode ? el("p", { class: "ff-note ac-test-note", text: t("acSmsTestNote") }) : null,
  );
  code.focus({ preventScroll: true });
}

function renderSmsName(started) {
  stopSmsTimer();
  const status = el("p", { class: "reserve-status", role: "status" });
  const name = el("input", { autocomplete: "name", maxlength: "200", required: true });
  const submit = el("button", { type: "submit", class: "primary-button", text: t("acSubmitRegister") });
  const form = el("form", { class: "ac-form", novalidate: true }, [field(t("acName"), name), submit, status]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const fail = (text) => { status.textContent = text; status.className = "reserve-status is-error"; };
    if (name.value.trim().length < 2) return fail(t("acErrname"));
    submit.disabled = true;
    let response = null;
    try { response = await postJson("/api/v1/account/sms/finish", { token: started.token, name: name.value.trim(), session_id: pilotSessionId }); } catch { /* below */ }
    submit.disabled = false;
    if (!response || !response.ok) return fail(smsError(response ? await accountError(response) : null));
    afterLogin(await response.json());
    return undefined;
  });
  smsShell(
    el("h2", { class: "page-title", text: t("acNameTitle") }),
    el("p", { class: "muted", text: `${phoneText(started.phone)} · ${t("acNameLead")}` }),
    form,
  );
  name.focus({ preventScroll: true });
}

function renderLogin(withPassword = false) {
  if (smsLogin && (!withPassword || !passwordLogin)) { renderSmsPhone(); return; }
  stopSmsTimer();
  const status = el("p", { class: "reserve-status", role: "status" });
  const phone = el("input", { type: "tel", inputmode: "tel", autocomplete: "tel", maxlength: "30", required: true, placeholder: "+998 90 123 45 67" });
  const name = el("input", { autocomplete: "name", maxlength: "200", required: true });
  const password = passwordField(accountMode === "login" ? t("acPassword") : t("acPasswordNew"), accountMode === "login" ? "current-password" : "new-password");
  const show = el("input", { type: "checkbox", onclick: (event) => { password.input.type = event.currentTarget.checked ? "text" : "password"; } });
  const form = el("form", { class: "ac-form", novalidate: true }, [
    accountMode === "register" ? field(t("acName"), name) : null,
    field(t("acPhone"), phone),
    password.node,
    el("label", { class: "ff-check" }, [show, el("span", { text: t("acShowPassword") })]),
    el("button", { type: "submit", class: "primary-button", text: accountMode === "login" ? t("acSubmitLogin") : t("acSubmitRegister") }),
    status,
    accountMode === "login" ? el("p", { class: "ff-note", text: t("acForgot") }) : null,
  ]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const fail = (key) => { status.textContent = key; status.className = "reserve-status is-error"; };
    if (accountMode === "register" && name.value.trim().length < 2) return fail(t("acErrname"));
    if (phone.value.replace(/\D/g, "").length < 9) return fail(t("acErrphone_invalid"));
    if (accountMode === "register" && password.input.value.length < 8) return fail(t("acErrpassword_short"));
    const submit = form.querySelector("button[type=submit]");
    submit.disabled = true;
    let response = null;
    try {
      response = await postJson(`/api/v1/account/${accountMode}`, {
        phone: phone.value, password: password.input.value, session_id: pilotSessionId,
        ...(accountMode === "register" ? { name: name.value.trim() } : {}),
      });
    } catch { /* reported below */ }
    submit.disabled = false;
    if (!response || !response.ok) return fail(accountText(response ? await accountError(response) : null));
    afterLogin(await response.json());
    return undefined;
  });
  fill(
    accountView,
    el("button", { type: "button", class: "back secondary-button", text: t("back"), onclick: () => (history.length > 1 ? history.back() : showHome()) }),
    el("section", { class: "ac-login" }, [
      el("h2", { class: "page-title", text: t("acLoginTitle") }),
      el("p", { class: "muted", text: t("acLead") }),
      telegramLogin ? telegramButton() : null,
      telegramLogin ? el("p", { class: "ac-or", text: t("acOr") }) : null,
      el("div", { class: "ff-methods is-compact ac-tabs", role: "tablist" }, ["login", "register"].map((mode) => el("button", {
        type: "button", role: "tab", class: `ff-method${accountMode === mode ? " is-active" : ""}`, "aria-selected": String(accountMode === mode),
        onclick: () => { accountMode = mode; renderLogin(true); },
      }, [el("span", { class: "ff-method-text" }, [el("strong", { text: mode === "login" ? t("acLogin") : t("acRegister") })])]))),
      form,
      smsLogin ? el("button", { type: "button", class: "link-button", text: t("acWithSms"), onclick: () => renderLogin() }) : null,
    ]),
  );
  showOnly(accountView);
}

// ---------- The profile ----------

function savedNote(node, ok) {
  node.textContent = ok ? t("acSaved") : t("acErrgeneric");
  node.className = `reserve-status ${ok ? "is-ok" : "is-error"}`;
}

async function sendAccount(url, method, body) {
  const response = await fetch(url, { method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body) });
  if (response.ok && response.status !== 204) currentAccount = await response.json();
  return response;
}

function profileCard() {
  const status = el("p", { class: "reserve-status", role: "status" });
  const name = el("input", { value: currentAccount.name, maxlength: "200", autocomplete: "name" });
  const phone = el("input", { value: currentAccount.phone, type: "tel", inputmode: "tel", maxlength: "30", autocomplete: "tel" });
  const password = el("input", { type: "password", autocomplete: "current-password", maxlength: "200" });
  const passwordRow = field(t("acPhoneChangeNote"), password);
  passwordRow.hidden = true;
  const verifiedLine = el("p", { class: "ac-verified" });
  const drawVerified = () => {
    verifiedLine.hidden = !currentAccount.phone_verified;
    verifiedLine.replaceChildren(el("span", { class: "check", "aria-hidden": "true", text: "✓" }), `${phoneText(currentAccount.phone)} · ${t("acVerified")}`);
  };
  drawVerified();
  const smsRow = el("div", { class: "ac-phone-code" });
  smsRow.hidden = true;
  const changed = () => phone.value.replace(/\D/g, "") !== currentAccount.phone.replace(/\D/g, "");
  phone.addEventListener("input", () => {
    if (smsLogin) { smsRow.hidden = !changed(); if (!smsRow.hidden) drawSmsRow(); } else passwordRow.hidden = !changed();
  });
  const fail = (text) => { status.textContent = text; status.className = "reserve-status is-error"; };
  // SMS on: "send a code to the new number", then the code confirms and saves it.
  function drawSmsRow() {
    const send = el("button", { type: "button", class: "secondary-button", text: t("acSendCode"), onclick: async () => {
      send.disabled = true;
      const sent = await askCode(phone.value, "PHONE");
      send.disabled = false;
      if (!sent.ok) { fail(sent.error); return; }
      status.textContent = t("acCodeSent", phoneText(sent.data.phone));
      status.className = "reserve-status";
      const confirm = async () => {
        let response = null;
        try { response = await postJson("/api/v1/account/sms/verify", { token: sent.data.token, code: code.value }); } catch { /* below */ }
        if (!response || !response.ok) { fail(smsError(response ? await accountError(response) : null)); return; }
        currentAccount = (await response.json()).account;
        stopSmsTimer();
        smsRow.hidden = true;
        phone.value = currentAccount.phone;
        drawVerified();
        status.textContent = t("acPhoneChanged");
        status.className = "reserve-status is-ok";
        renderAccountButton();
      };
      const code = codeInput(confirm);
      smsRow.replaceChildren(field(t("acCodeLabel"), code),
        el("div", { class: "ac-code-links" }, [
          el("button", { type: "button", class: "primary-button", text: t("acConfirm"), onclick: confirm }),
          resendButton(sent.data.resend_in, drawSmsRow),
        ]));
      code.focus();
    } });
    smsRow.replaceChildren(send);
  }
  const form = el("form", { class: "ac-grid" }, [
    field(t("acName"), name), field(t("acPhone"), phone), passwordRow, smsRow,
    el("button", { type: "submit", class: "primary-button", text: t("acSave") }), status,
  ]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const body = { name: name.value.trim() };
    if (!passwordRow.hidden) Object.assign(body, { phone: phone.value, password: password.value });
    if (smsLogin && changed()) phone.value = currentAccount.phone;  // the number is saved by its code, not here
    const response = await sendAccount("/api/v1/account", "PATCH", body);
    if (!response.ok) { fail(accountText(await accountError(response))); return; }
    smsRow.hidden = true;
    savedNote(status, true);
    renderAccountButton();
  });
  return el("section", { class: "ff-card" }, [
    el("h3", { text: t("acProfile") }),
    verifiedLine,
    currentAccount.telegram_linked ? el("p", { class: "ac-telegram" }, [el("span", { class: "tg-icon", html: TELEGRAM_ICON }), t("acTelegramLinked", currentAccount.telegram_username)]) : null,
    form,
  ]);
}

function addressForm(address, onDone) {
  const store = { ...(address || {}) };
  const status = el("p", { class: "reserve-status", role: "status" });
  const region = el("select", {}, [el("option", { value: "", text: "—" }), ...((typeof deliveryRegions !== "undefined" && deliveryRegions) || [store.region].filter(Boolean)).map((value) => el("option", { value, text: value }))]);
  region.value = store.region || "";
  const form = el("form", { class: "ff-address" }, [
    textInput("label", t("acLabel"), { max: 60, store }),
    field(t("ffRegion"), region),
    textInput("district", t("ffDistrict"), { required: true, max: 150, store }),
    textInput("street", t("ffStreet"), { required: true, store }),
    textInput("building", t("ffBuilding"), { required: true, max: 50, store }),
    textInput("apartment", t("ffApartment"), { max: 50, store }),
    textInput("details", t("ffDetails"), { max: 1000, store }),
    textInput("courier_note", t("ffCourierNote"), { max: 1000, store }),
    el("div", { class: "ask-actions" }, [
      el("button", { type: "submit", class: "primary-button", text: t("acSave") }),
      el("button", { type: "button", class: "secondary-button", text: t("ffCancel"), onclick: onDone }),
    ]),
    status,
  ]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    store.region = region.value;
    if (!store.region || !(store.district || "").trim() || !(store.street || "").trim() || !(store.building || "").trim()) {
      status.textContent = t("ffErraddress"); status.className = "reserve-status is-error"; return;
    }
    const body = Object.fromEntries(["label", "region", "district", "street", "building", "apartment", "details", "courier_note"].map((key) => [key, (store[key] || "").trim() || null]));
    body.is_default = Boolean(address?.is_default);
    const response = await sendAccount(address ? `/api/v1/account/addresses/${address.id}` : "/api/v1/account/addresses", address ? "PUT" : "POST", body);
    if (!response.ok) { savedNote(status, false); return; }
    onDone();
  });
  return form;
}

function addressesCard() {
  const box = el("section", { class: "ff-card" });
  const draw = (editing = null) => {
    const list = currentAccount.addresses.map((address) => (editing === address.id ? addressForm(address, () => draw()) : el("div", { class: "ac-address" }, [
      el("div", {}, [
        el("strong", { text: address.label || [address.district, address.street].filter(Boolean).join(", ") }),
        address.is_default ? el("span", { class: "ff-status is-good", text: t("acDefault") }) : null,
        el("p", { class: "muted", text: [address.region, address.district, address.street, address.building, address.apartment ? `kv. ${address.apartment}` : null].filter(Boolean).join(", ") }),
      ]),
      el("div", { class: "ask-actions" }, [
        address.is_default ? null : el("button", { type: "button", class: "secondary-button", text: t("acMakeDefault"), onclick: async () => {
          await sendAccount(`/api/v1/account/addresses/${address.id}`, "PUT", { ...address, is_default: true });
          draw();
        } }),
        el("button", { type: "button", class: "secondary-button", text: t("acEdit"), onclick: () => draw(address.id) }),
        el("button", { type: "button", class: "link-button", text: t("acDelete"), onclick: async () => {
          await sendAccount(`/api/v1/account/addresses/${address.id}`, "DELETE");
          draw();
        } }),
      ]),
    ])));
    fill(box,
      el("h3", { text: t("acAddresses") }),
      ...(list.length ? list : [el("p", { class: "muted", text: t("acNoAddresses") })]),
      editing === "new" ? addressForm(null, () => draw()) : el("button", { type: "button", class: "secondary-button ac-add", text: t("acAddAddress"), onclick: () => draw("new") }));
  };
  draw();
  return box;
}

function carsCard() {
  const box = el("section", { class: "ff-card ac-cars" });
  const draw = () => fill(box,
    el("h3", { text: t("acCars") }),
    garage.length ? el("ul", { class: "ac-list" }, garage.map((entry) => el("li", {}, [
      el("strong", { text: carLabelOf(entry) }),
      el("button", { type: "button", class: "link-button", text: t("acDelete"), onclick: () => { forgetCar(entry); draw(); } }),
    ]))) : el("p", { class: "muted", text: t("acNoCars") }),
    el("button", { type: "button", class: "secondary-button ac-add", text: t("acChooseCar"), onclick: openCarPicker }));  // app.js: opens the picker at the top; the profile stays open
  draw();
  return box;
}

function favouritesCard() {
  const box = el("section", { class: "ff-card" }, [el("h3", { text: t("acFavourites") })]);
  const draw = () => {
    const ids = [...favSellers];
    fill(box,
      el("h3", { text: t("acFavourites") }),
      ids.length ? el("ul", { class: "ac-list" }, ids.map((id) => el("li", {}, [
        el("strong", { text: accountSellerNames?.get(id) || `#${id}` }),
        el("button", { type: "button", class: "link-button", text: t("acDelete"), onclick: () => { toggleFavSeller(id); draw(); } }),
      ]))) : el("p", { class: "muted", text: t("acNoFavourites") }));
  };
  draw();
  if (!accountSellerNames) {
    fetch("/api/v1/sellers").then((response) => response.json()).then((cards) => {
      accountSellerNames = new Map(cards.map((card) => [card.supplier.id, card.supplier.name]));
      draw();
    }).catch(() => {});
  }
  return box;
}

function passwordCard() {
  const status = el("p", { class: "reserve-status", role: "status" });
  const hasPassword = currentAccount.has_password !== false;
  const current = passwordField(t("acCurrent"), "current-password");
  const next = passwordField(hasPassword ? t("acNew") : t("acPasswordNew"), "new-password");
  const form = el("form", { class: "ac-grid" }, [hasPassword ? current.node : el("p", { class: "ff-note", text: t("acSetPasswordNote") }), next.node,
    el("button", { type: "submit", class: "primary-button", text: t("acSave") }), status]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (next.input.value.length < 8) { status.textContent = t("acErrpassword_short"); status.className = "reserve-status is-error"; return; }
    const response = await sendAccount("/api/v1/account/password", "POST", { current: current.input.value, new: next.input.value });
    if (!response.ok) { status.textContent = accountText(await accountError(response)); status.className = "reserve-status is-error"; return; }
    current.input.value = next.input.value = "";
    savedNote(status, true);
    if (!hasPassword) { await loadAccount(); renderProfile(); }
  });
  return el("section", { class: "ff-card" }, [el("h3", { text: hasPassword ? t("acPasswordTitle") : t("acSetPassword") }), form]);
}

async function logOut(everywhere) {
  try { await postJson(everywhere ? "/api/v1/account/logout-all" : "/api/v1/account/logout", {}); } catch { /* the cookie may already be gone */ }
  currentAccount = null;
  renderAccountButton();
  if (window.loadOrders) loadOrders();
  accountMode = "login";
  await loadAccount();
  renderLogin();
}

function renderProfile() {
  fill(
    accountView,
    el("button", { type: "button", class: "back secondary-button", text: t("back"), onclick: () => (history.length > 1 ? history.back() : showHome()) }),
    el("header", { class: "ff-order-head" }, [
      el("div", {}, [
        el("h2", { class: "page-title", text: t("acHello", currentAccount.name) }),
        el("p", { class: "muted", text: currentAccount.phone }),
      ]),
      el("button", { type: "button", class: "secondary-button", text: t("acOrders", currentAccount.orders), onclick: () => showReservations() }),
    ]),
    el("div", { class: "ac-cards" }, [
      profileCard(),
      addressesCard(),
      carsCard(),
      favouritesCard(),
      passwordLogin ? passwordCard() : null,
      el("section", { class: "ff-card ac-out" }, [
        el("div", { class: "ask-actions" }, [
          el("button", { type: "button", class: "secondary-button", text: t("acLogout"), onclick: () => logOut(false) }),
          el("button", { type: "button", class: "link-button", text: t("acLogoutAll"), onclick: () => logOut(true) }),
        ]),
        el("p", { class: "ff-note", text: t("acLogoutAllNote") }),
      ]),
    ]),
  );
  showOnly(accountView);
}

async function showAccount(push = true, returnTo = null) {
  if (push) history.pushState(null, "", "/?view=account");
  accountReturn = returnTo;
  showOnly(loading);
  await loadAccount();
  if (currentAccount) renderProfile();
  else renderLogin();
}

$("#account-button")?.addEventListener("click", () => showAccount());
document.addEventListener("megaparts:language", () => {
  renderAccountButton();
  if (!accountView.hidden) (currentAccount ? renderProfile() : renderLogin());
});
loadAccount().then(() => { if (currentAccount) mergePreferences(); });
