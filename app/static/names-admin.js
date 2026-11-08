const API = "/api/admin/part-names";
const FIELDS = [
  ["name_uz", "Uzbek (Latin)"],
  ["name_uz_cyrl", "Uzbek (Cyrillic)"],
  ["name_ru", "Russian"],
  ["name_en", "English"],
];

const $ = (selector) => document.querySelector(selector);
const node = (tag, props = {}, children = []) => {
  const element = Object.assign(document.createElement(tag), props);
  element.append(...[].concat(children).filter((child) => child != null));
  return element;
};
const date = (value) => new Date(value).toLocaleDateString("en-GB");
let types = [];

function showError(message) {
  const box = $("#names-error");
  box.hidden = !message;
  box.textContent = message || "";
}

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, options);
  if (response.status === 204) return null;
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(typeof body.detail === "string" ? body.detail : "Not saved. Try again.");
  return body;
}
const send = (path, method, payload) => api(path, { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });

function metrics(data) {
  $("#metric-reviewed").textContent = `${data.reviewed} / ${data.total}`;
  $("#metric-groups").textContent = `${data.groups_reviewed} / ${data.groups}`;
  $("#metric-words").textContent = types.reduce((total, item) => total + item.search_words.length, 0);
}

function wordsCell(item, redraw) {
  const list = node("div", { className: "xref-verdict" }, item.search_words.map((word) => node("span", { className: "fix-button is-small" }, [
    word.word, " ",
    node("button", {
      type: "button", className: "names-remove", textContent: "×", title: `Remove “${word.word}”`,
      onclick: async () => {
        try {
          await api(`/words/${word.id}`, { method: "DELETE" });
          item.search_words = item.search_words.filter((other) => other.id !== word.id);
          redraw();
          load(false);
        } catch (error) {
          showError(error.message);
        }
      },
    }),
  ])));
  const input = node("input", { maxLength: 200, placeholder: "kalodka" });
  const form = node("form", { className: "names-word" }, [input, node("button", { className: "fix-button", textContent: "Add" })]);
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    if (!input.value.trim()) return;
    try {
      item.search_words.push(await send(`/${encodeURIComponent(item.id)}/words`, "POST", { word: input.value }));
      showError("");
      redraw();
      load(false);
    } catch (error) {
      showError(error.message);
    }
  });
  return node("div", { className: "names-words" }, [list, form]);
}

function typeRow(item) {
  const inputs = Object.fromEntries(FIELDS.map(([name]) => [name, node("input", { value: item[name] || "", maxLength: 300, required: name === "name_uz" })]));
  const reviewed = node("input", { type: "checkbox", checked: Boolean(item.reviewed_at) });
  const status = node("span", { className: "alias-status" }, item.reviewed_at ? `${date(item.reviewed_at)}${item.reviewed_by ? `, ${item.reviewed_by}` : ""}` : "Not reviewed");
  const fromLatin = node("button", {
    type: "button", className: "fix-button is-small", textContent: "From Latin",
    title: "Fill in the machine-made Cyrillic name again", onclick: () => { inputs.name_uz_cyrl.value = item.cyrillic_suggestion; },
  });
  const save = node("button", { type: "button", className: "fix-button", textContent: "Save" });
  save.addEventListener("click", async () => {
    try {
      const payload = Object.fromEntries(FIELDS.map(([name]) => [name, inputs[name].value]));
      const saved = await send(`/${encodeURIComponent(item.id)}`, "PUT", { ...payload, reviewed: reviewed.checked });
      Object.assign(item, saved);
      showError("");
      redraw();
      load(false);
    } catch (error) {
      showError(error.message);
    }
  });
  const names = node("div", { className: "names-fields" }, FIELDS.map(([name, label]) => node("label", {}, [
    node("span", {}, [label, name === "name_uz_cyrl" ? [" ", fromLatin] : null].flat()), inputs[name],
  ])));
  const row = node("tr", { className: item.reviewed_at ? "" : "is-unreviewed" });
  // Only this row is drawn again, so unsaved edits in other rows stay.
  const redraw = () => row.replaceWith(typeRow(item));
  row.append(...[
    node("td", {}, [node("strong", { textContent: item.name_uz }), node("div", { className: "alias-status" }, [
      item.is_group ? "Group" : item.group || "", node("br"), `${item.offers} offers · ${item.parts} parts`,
    ])]),
    node("td", {}, names),
    node("td", {}, item.seller_words.length ? node("div", { className: "names-seller" }, item.seller_words.map((word) => node("div", { textContent: word }))) : "—"),
    node("td", {}, wordsCell(item, () => redraw())),
    node("td", {}, node("div", { className: "names-review" }, [node("label", {}, [reviewed, " Reviewed"]), save, status])),
  ]);
  return row;
}

function render() {
  const form = new FormData($("#names-filters"));
  const show = form.get("show");
  const query = (form.get("q") || "").trim().toLowerCase();
  const shown = types.filter((item) => (show === "all" || (show === "done") === Boolean(item.reviewed_at))
    && (!query || FIELDS.some(([name]) => (item[name] || "").toLowerCase().includes(query))));
  $("#names-count").textContent = `${shown.length} shown`;
  $("#names-rows").replaceChildren(...(shown.length
    ? shown.map(typeRow)
    : [node("tr", {}, node("td", { colSpan: 5, textContent: show === "todo" ? "Every part type is reviewed." : "No part type matches." }))]));
}

async function load(redraw = true) {
  const data = await api("");
  if (redraw) types = data.types;
  else {
    const fresh = new Map(data.types.map((item) => [item.id, item]));
    types.forEach((item) => Object.assign(item, fresh.get(item.id) || {}));
  }
  metrics(data);
  if (redraw) render();
}

$("#names-filters").addEventListener("submit", (event) => {
  event.preventDefault();
  render();
});
$("#names-filters").show.addEventListener("change", render);
load().catch((error) => showError(error.message));
