import { toast } from "./toast.js";

/** Enregistrement micro via MediaRecorder. Retourne un File .webm à l'arrêt. */
export class MicRecorder {
  constructor({ onTick, onFinish, onStateChange }) {
    this.onTick = onTick;
    this.onFinish = onFinish;
    this.onStateChange = onStateChange;
    this.recorder = null;
    this.timer = null;
  }

  get recording() { return this.recorder?.state === "recording"; }

  async start() {
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
      return toast("Enregistrement non supporté par ce navigateur.", "error");
    }
    let stream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      return toast(`Micro inaccessible : ${err.message}`, "error");
    }
    const chunks = [];
    this.recorder = new MediaRecorder(stream);
    this.recorder.ondataavailable = (e) => chunks.push(e.data);
    this.recorder.onstop = () => {
      stream.getTracks().forEach((t) => t.stop());
      clearInterval(this.timer);
      this.onStateChange(false);
      this.onFinish(new File(chunks, "enregistrement.webm", { type: "audio/webm" }));
    };
    this.recorder.start();
    this.onStateChange(true);
    const t0 = Date.now();
    this.timer = setInterval(() => this.onTick(Math.floor((Date.now() - t0) / 1000)), 250);
  }

  stop() { if (this.recording) this.recorder.stop(); }
  toggle() { return this.recording ? this.stop() : this.start(); }
}
