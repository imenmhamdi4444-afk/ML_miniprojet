/** Point d'entrée : assemble les modules et branche les événements. */
import { $ } from "./utils.js";
import { checkHealth, predictText, predictFile } from "./api.js";
import { toast } from "./toast.js";
import { initTheme } from "./theme.js";
import { initTabs } from "./tabs.js";
import { createDropzone } from "./dropzone.js";
import { MicRecorder } from "./recorder.js";
import { initHistory, addToHistory } from "./history.js";
import { showPlaceholder, showLoading, showError, showResult } from "./result.js";

const MB = 1024 * 1024;

/** Exécute une requête de prédiction avec état de chargement, erreurs et historique. */
async function analyse(button, loadingLabel, call) {
  button.classList.add("btn--busy");
  button.disabled = true;
  showLoading(loadingLabel);
  try {
    const { data, ms } = await call();
    showResult(data, ms);
    addToHistory(data);
  } catch (err) {
    showError(err.message);
    toast(err.message, "error");
  } finally {
    button.classList.remove("btn--busy");
    button.disabled = button.dataset.requiresFile === "true" && !button.__hasFile();
  }
}

function initText() {
  const input = $("#text-input");
  const button = $("#submit-texte");
  const submit = () => {
    const text = input.value.trim();
    if (text.length < 3) return toast("Saisissez un avis d'au moins 3 caractères.", "error");
    analyse(button, "Analyse du texte…", () => predictText(text));
  };
  button.__hasFile = () => true;
  button.addEventListener("click", submit);
  input.addEventListener("keydown", (e) => { if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) submit(); });
  input.addEventListener("input", () => { $("#text-count").textContent = input.value.length; });
  $("#clear-texte").addEventListener("click", () => { input.value = ""; $("#text-count").textContent = 0; showPlaceholder(); input.focus(); });
  for (const chip of document.querySelectorAll("[data-example]")) {
    chip.addEventListener("click", () => { input.value = chip.dataset.example; $("#text-count").textContent = input.value.length; input.focus(); });
  }
}

function initFileTab(kind, maxBytes, extensions, loadingLabel) {
  const submitBtn = $(`#submit-${kind}`);
  const dz = createDropzone({
    zone: $(`#drop-${kind}`), input: $(`#file-${kind}`), preview: $(`#preview-${kind}`),
    submitBtn, clearBtn: $(`#clear-${kind}`), kind, maxBytes, extensions,
  });
  submitBtn.dataset.requiresFile = "true";
  submitBtn.__hasFile = () => dz.getFile() !== null;
  submitBtn.addEventListener("click", () => {
    const file = dz.getFile();
    if (file) analyse(submitBtn, loadingLabel, () => predictFile(kind, file));
  });
  return dz;
}

function initRecorder(audioDropzone) {
  const btn = $("#record-btn");
  const label = $("#record-label");
  const timer = $("#record-timer");
  const recorder = new MicRecorder({
    onTick: (s) => { timer.textContent = `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; },
    onStateChange: (on) => {
      btn.setAttribute("aria-pressed", String(on));
      label.textContent = on ? "Arrêter l'enregistrement" : "Enregistrer au micro";
      if (!on) timer.textContent = "";
    },
    onFinish: (file) => audioDropzone.setFile(file),
  });
  btn.addEventListener("click", () => recorder.toggle());
}

async function initStatus() {
  const el = $("#status"), label = $("#status-label");
  try { await checkHealth(); el.dataset.state = "ok"; label.textContent = "API en ligne"; }
  catch { el.dataset.state = "ko"; label.textContent = "API hors ligne"; }
}

initTheme();
initTabs();
initHistory();
showPlaceholder();
initText();
initFileTab("image", 5 * MB, [".png", ".jpg", ".jpeg", ".webp", ".bmp"], "Lecture de l'image (OCR)…");
initRecorder(initFileTab("audio", 15 * MB, [".mp3", ".wav", ".ogg", ".m4a", ".flac", ".webm"], "Transcription de l'audio…"));
initStatus();
