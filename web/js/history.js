import { $, h, formatPercent, formatTime, SENTIMENTS } from "./utils.js";

const MAX_ITEMS = 20;
let items = [];

function render() {
  const body = $("#history-body");
  body.replaceChildren(...items.map((it) =>
    h("tr", {},
      h("td", {}, formatTime(it.date)),
      h("td", {}, it.source),
      h("td", {}, h("span", { class: "badge", dataset: { sentiment: it.sentiment } }, SENTIMENTS[it.sentiment].label)),
      h("td", {}, formatPercent(it.confidence, 0)),
      h("td", { class: "cell-text", title: it.text }, it.text))));
  $("#history-table").hidden = items.length === 0;
  $("#history-empty").hidden = items.length > 0;
  $("#export-csv").disabled = $("#clear-history").disabled = items.length === 0;
  for (const k of Object.keys(SENTIMENTS)) $(`#stat-${k}`).textContent = items.filter((i) => i.sentiment === k).length;
}

export function addToHistory(data) {
  items.unshift({ date: new Date(), source: data.source, sentiment: data.sentiment_predit, confidence: data.confiance, text: data.texte_extrait });
  items = items.slice(0, MAX_ITEMS);
  render();
}

function exportCsv() {
  const esc = (v) => `"${String(v).replaceAll('"', '""')}"`;
  const rows = [["heure", "source", "sentiment", "confiance", "texte"], ...items.map((i) => [i.date.toISOString(), i.source, i.sentiment, i.confidence, i.text])];
  const blob = new Blob(["\uFEFF" + rows.map((r) => r.map(esc).join(";")).join("\n")], { type: "text/csv;charset=utf-8" });
  const a = h("a", { href: URL.createObjectURL(blob), download: "historique_sentiments.csv" });
  a.click();
  URL.revokeObjectURL(a.href);
}

export function initHistory() {
  $("#export-csv").addEventListener("click", exportCsv);
  $("#clear-history").addEventListener("click", () => { items = []; render(); });
  render();
}
