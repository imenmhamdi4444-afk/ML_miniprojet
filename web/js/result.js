import { $, h, formatPercent, SENTIMENTS, SOURCE_LABELS } from "./utils.js";
import { toast } from "./toast.js";

const container = () => $("#result");
const LOW_CONFIDENCE = 0.6;

export function showPlaceholder() {
  container().setAttribute("aria-busy", "false");
  container().replaceChildren(
    h("div", { class: "placeholder" },
      h("div", { class: "placeholder__icon", "aria-hidden": "true" }, "💬"),
      h("p", {}, "Le résultat de l'analyse apparaîtra ici."))
  );
}

export function showLoading(label) {
  container().setAttribute("aria-busy", "true");
  container().replaceChildren(
    h("div", { class: "loader" }, h("div", { class: "loader__spinner", "aria-hidden": "true" }), h("span", {}, label))
  );
}

export function showError(message) {
  container().setAttribute("aria-busy", "false");
  container().replaceChildren(h("div", { class: "alert alert--error", role: "alert" }, message));
}

function gauge(confidence) {
  const R = 36, C = 2 * Math.PI * R;
  const ns = "http://www.w3.org/2000/svg";
  const circle = (cls, extra = {}) => {
    const c = document.createElementNS(ns, "circle");
    c.setAttribute("class", cls); c.setAttribute("cx", 43); c.setAttribute("cy", 43); c.setAttribute("r", R);
    for (const [k, v] of Object.entries(extra)) c.setAttribute(k, v);
    return c;
  };
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("viewBox", "0 0 86 86");
  svg.setAttribute("aria-hidden", "true");
  const value = circle("gauge__value", { "stroke-dasharray": C, "stroke-dashoffset": C });
  svg.append(circle("gauge__track"), value);
  requestAnimationFrame(() => requestAnimationFrame(() => value.setAttribute("stroke-dashoffset", C * (1 - confidence))));
  return h("div", { class: "gauge", role: "img", "aria-label": `Confiance ${Math.round(confidence * 100)} pour cent` },
    svg, h("div", { class: "gauge__label" }, h("strong", {}, `${Math.round(confidence * 100)}%`), h("small", {}, "confiance")));
}

function probabilities(probas) {
  const rows = ["positif", "neutre", "negatif"].filter((k) => k in probas).map((k) => {
    const fill = h("div", { class: "proba__fill", dataset: { class: k } });
    requestAnimationFrame(() => requestAnimationFrame(() => { fill.style.width = `${probas[k] * 100}%`; }));
    return h("div", { class: "proba__row" },
      h("span", {}, SENTIMENTS[k].label), h("div", { class: "proba__bar" }, fill), h("span", { class: "proba__pct" }, formatPercent(probas[k])));
  });
  return h("div", { class: "proba" }, rows);
}

export function showResult(data, ms) {
  const s = SENTIMENTS[data.sentiment_predit];
  const copyBtn = h("button", {
    class: "btn btn--ghost btn--sm", type: "button",
    onclick: async () => {
      try { await navigator.clipboard.writeText(data.texte_extrait); toast("Texte copié", "success", 1800); }
      catch { toast("Copie impossible", "error"); }
    },
  }, "Copier");

  container().setAttribute("aria-busy", "false");
  container().replaceChildren(
    h("div", { class: "verdict", dataset: { sentiment: data.sentiment_predit } },
      h("div", { class: "verdict__top" },
        h("div", { class: "verdict__emoji", "aria-hidden": "true" }, s.emoji),
        h("div", { class: "verdict__main" },
          h("div", { class: "verdict__label" }, s.label),
          h("div", { class: "verdict__meta" }, `Source : ${data.source} · ${ms} ms`)),
        gauge(data.confiance)),
      probabilities(data.probabilites),
      h("div", { class: "extracted" },
        h("div", { class: "extracted__head" }, h("span", { class: "extracted__title" }, SOURCE_LABELS[data.source] ?? "Texte analysé"), copyBtn),
        h("p", { class: "extracted__text" }, data.texte_extrait)),
      data.confiance < LOW_CONFIDENCE
        ? h("div", { class: "alert" }, "Confiance faible : ce résultat est à prendre avec précaution.") : null,
      h("details", { class: "details" }, h("summary", {}, "Voir la réponse JSON de l'API"),
        h("pre", {}, JSON.stringify(data, null, 2))))
  );
}
