/** Client HTTP de l'API FastAPI. Aucune logique d'affichage ici. */

export class ApiError extends Error {
  constructor(message, status = 0) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

/** Transforme le champ `detail` de FastAPI (string ou liste Pydantic) en message lisible. */
function formatDetail(detail) {
  if (!detail) return "";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) return detail.map((e) => e.msg).join(" ; ");
  return JSON.stringify(detail);
}

async function request(url, options) {
  const start = performance.now();
  let response;
  try {
    response = await fetch(url, options);
  } catch {
    throw new ApiError("Serveur injoignable. Vérifiez que l'API est lancée.");
  }
  let body = null;
  try {
    body = await response.json();
  } catch {
    /* corps non JSON */
  }
  if (!response.ok) {
    throw new ApiError(formatDetail(body?.detail) || `Erreur HTTP ${response.status}`, response.status);
  }
  return { data: body, ms: Math.round(performance.now() - start) };
}

export const checkHealth = () => request("/health");

export const predictText = (texte) =>
  request("/predict/text", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ texte }),
  });

/** kind : "image" | "audio" */
export function predictFile(kind, file) {
  const form = new FormData();
  form.append("file", file, file.name);
  return request(`/predict/${kind}`, { method: "POST", body: form });
}
