/** Petits utilitaires DOM et de formatage (aucune dépendance). */

export const $ = (selector, root = document) => root.querySelector(selector);
export const $$ = (selector, root = document) => [...root.querySelectorAll(selector)];

/**
 * Crée un élément DOM. Les enfants de type string sont insérés comme TEXTE
 * (jamais comme HTML) : pas de risque d'injection XSS.
 */
export function h(tag, attrs = {}, ...children) {
  const el = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (value === false || value == null) continue;
    if (key === "class") el.className = value;
    else if (key === "dataset") Object.assign(el.dataset, value);
    else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
    else el.setAttribute(key, value === true ? "" : value);
  }
  el.append(...children.flat().filter((c) => c != null && c !== false));
  return el;
}

export const formatBytes = (n) => (n < 1024 * 1024 ? `${Math.round(n / 1024)} Ko` : `${(n / 1024 / 1024).toFixed(1)} Mo`);
export const formatPercent = (x, digits = 1) => `${(x * 100).toFixed(digits)} %`;
export const formatTime = (date) => date.toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });

export const SENTIMENTS = {
  positif: { label: "Positif", emoji: "😀" },
  neutre: { label: "Neutre", emoji: "😐" },
  negatif: { label: "Négatif", emoji: "😠" },
};
export const SOURCE_LABELS = {
  texte: "Texte saisi",
  image: "Texte lu par OCR",
  audio: "Transcription Whisper",
};
