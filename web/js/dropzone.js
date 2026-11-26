import { h, formatBytes } from "./utils.js";
import { toast } from "./toast.js";

/**
 * Zone de dépôt de fichier (clic, clavier, glisser-déposer) avec validation côté client
 * (le serveur revalide toujours : cette vérification n'est qu'un confort d'usage).
 */
export function createDropzone({ zone, input, preview, submitBtn, clearBtn, kind, maxBytes, extensions }) {
  let file = null;

  function accept(candidate) {
    if (!candidate) return;
    const ext = "." + candidate.name.split(".").pop().toLowerCase();
    if (!candidate.type.startsWith(kind + "/") && !extensions.includes(ext)) {
      return toast(`Format non pris en charge. Attendu : ${extensions.join(", ")}`, "error");
    }
    if (candidate.size > maxBytes) {
      return toast(`Fichier trop volumineux (${formatBytes(candidate.size)}, maximum ${formatBytes(maxBytes)}).`, "error");
    }
    set(candidate);
  }

  function set(next) {
    if (file) URL.revokeObjectURL(file.__url);
    file = next;
    if (!file) {
      preview.hidden = true;
      preview.replaceChildren();
    } else {
      file.__url = URL.createObjectURL(file);
      const media = kind === "image"
        ? h("img", { src: file.__url, alt: "Aperçu de l'image" })
        : h("audio", { src: file.__url, controls: true });
      preview.replaceChildren(media, h("div", { class: "file-preview__name" }, `${file.name} · ${formatBytes(file.size)}`));
      preview.hidden = false;
    }
    submitBtn.disabled = !file;
    clearBtn.disabled = !file;
    input.value = "";
  }

  zone.addEventListener("click", () => input.click());
  zone.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); } });
  input.addEventListener("change", () => accept(input.files[0]));
  clearBtn.addEventListener("click", () => set(null));
  for (const ev of ["dragenter", "dragover"]) zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.add("is-over"); });
  for (const ev of ["dragleave", "drop"]) zone.addEventListener(ev, (e) => { e.preventDefault(); zone.classList.remove("is-over"); });
  zone.addEventListener("drop", (e) => accept(e.dataTransfer.files[0]));

  return { getFile: () => file, setFile: set };
}
