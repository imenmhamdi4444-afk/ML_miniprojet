import { $, h } from "./utils.js";

/** Affiche une notification temporaire. type : "info" | "error" | "success". */
export function toast(message, type = "info", duration = 4500) {
  const el = h("div", { class: "toast", role: "status", dataset: { type } }, message);
  $("#toasts").append(el);
  setTimeout(() => el.remove(), duration);
}
