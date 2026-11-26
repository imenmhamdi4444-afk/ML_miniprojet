import { $ } from "./utils.js";

/** Bascule clair/sombre et mémorise le choix (localStorage peut être indisponible). */
export function initTheme() {
  const root = document.documentElement;
  const icon = $("#theme-icon");
  const sync = () => { icon.textContent = root.dataset.theme === "dark" ? "☀️" : "🌙"; };
  sync();
  $("#theme-toggle").addEventListener("click", () => {
    root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
    try { localStorage.setItem("theme", root.dataset.theme); } catch { /* ignoré */ }
    sync();
  });
}
