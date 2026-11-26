import { $$ } from "./utils.js";

/** Onglets accessibles (rôles ARIA + navigation clavier ← → Début Fin). */
export function initTabs() {
  const tabs = $$('[role="tab"]');

  function select(tab, focus = false) {
    for (const t of tabs) {
      const active = t === tab;
      t.setAttribute("aria-selected", String(active));
      t.tabIndex = active ? 0 : -1;
      document.getElementById(t.getAttribute("aria-controls")).hidden = !active;
    }
    if (focus) tab.focus();
  }

  tabs.forEach((tab, i) => {
    tab.addEventListener("click", () => select(tab));
    tab.addEventListener("keydown", (e) => {
      const last = tabs.length - 1;
      const target = { ArrowRight: tabs[i === last ? 0 : i + 1], ArrowLeft: tabs[i === 0 ? last : i - 1], Home: tabs[0], End: tabs[last] }[e.key];
      if (target) { e.preventDefault(); select(target, true); }
    });
  });
}
