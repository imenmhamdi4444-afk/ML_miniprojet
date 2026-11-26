"""API REST FastAPI : prédiction de sentiment depuis du texte, une image (OCR) ou un audio (ASR).

Lancement :  uvicorn app.main:app --reload
Interface :  http://127.0.0.1:8000/      Swagger : http://127.0.0.1:8000/docs
"""
import io
import os
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image

from . import asr, config, ocr
from .classifier import predict_sentiment
from .schemas import PredictionResponse, TextRequest

app = FastAPI(
    title="Classifieur de sentiment multi-source",
    description="Texte, image (OCR) et audio (Whisper) -> texte -> sentiment (positif / négatif / neutre).",
    version="1.0.0",
)


# ------------------------------------------------------------------ utilitaires
def _result(source: str, text: str) -> PredictionResponse:
    """Étage commun : le classifieur texte unique (architecture en cascade)."""
    if not text or not text.strip():
        raise HTTPException(422, f"Aucun texte exploitable extrait de la source « {source} »")
    sentiment, confiance, probas = predict_sentiment(text)
    return PredictionResponse(
        source=source, texte_extrait=text, sentiment_predit=sentiment,
        confiance=round(confiance, 4), probabilites=probas,
    )


def _read_upload(file: UploadFile, kind: str) -> bytes:
    """Valide l'extension, le type MIME et la taille d'un fichier envoyé."""
    extensions = config.IMAGE_EXT if kind == "image" else config.AUDIO_EXT
    limit = config.MAX_IMAGE_BYTES if kind == "image" else config.MAX_AUDIO_BYTES
    ext = os.path.splitext(file.filename or "")[1].lower()
    ctype = (file.content_type or "").lower()
    if ext not in extensions or not (ctype.startswith(kind + "/") or ctype == "application/octet-stream"):
        raise HTTPException(422, f"Fichier invalide pour « {kind} » (type={ctype or '?'}, extension={ext or '?'})")
    data = file.file.read()
    if not data:
        raise HTTPException(422, "Fichier vide")
    if len(data) > limit:
        raise HTTPException(413, f"Fichier trop volumineux (maximum {limit // (1024 * 1024)} Mo)")
    return data


def _image_text(data: bytes) -> str:
    try:
        Image.open(io.BytesIO(data)).verify()
    except Exception:
        raise HTTPException(422, "Image corrompue ou illisible")
    return ocr.extract_text(data)


def _audio_text(data: bytes, filename: str) -> str:
    try:
        return asr.transcribe(data, filename)
    except asr.ASRUnavailable as exc:
        raise HTTPException(503, str(exc))
    except Exception as exc:
        raise HTTPException(422, f"Transcription impossible : {exc}")


# ------------------------------------------------------------------ routes
@app.post("/predict/text", response_model=PredictionResponse, tags=["prédiction"])
def predict_text(req: TextRequest):
    """Reçoit un corps JSON {"texte": "..."}."""
    return _result("texte", req.texte)


@app.post("/predict/image", response_model=PredictionResponse, tags=["prédiction"])
def predict_image(file: UploadFile = File(...)):
    """Reçoit une image (multipart/form-data) -> OCR -> classifieur."""
    return _result("image", _image_text(_read_upload(file, "image")))


@app.post("/predict/audio", response_model=PredictionResponse, tags=["prédiction"])
def predict_audio(file: UploadFile = File(...)):
    """Reçoit un fichier audio (multipart/form-data) -> transcription -> classifieur."""
    return _result("audio", _audio_text(_read_upload(file, "audio"), file.filename or "audio.mp3"))


@app.post("/predict", response_model=PredictionResponse, tags=["prédiction"])
def predict_auto(file: Optional[UploadFile] = File(None), texte: Optional[str] = Form(None)):
    """Détection automatique : champ « texte », ou fichier image, ou fichier audio."""
    if file is not None and file.filename:
        ext = os.path.splitext(file.filename)[1].lower()
        ctype = (file.content_type or "").lower()
        if ctype.startswith("image/") or ext in config.IMAGE_EXT:
            return _result("image", _image_text(_read_upload(file, "image")))
        if ctype.startswith("audio/") or ext in config.AUDIO_EXT:
            return _result("audio", _audio_text(_read_upload(file, "audio"), file.filename))
        raise HTTPException(422, "Type de fichier non reconnu (image ou audio attendu)")
    if texte is not None and texte.strip():
        try:
            clean = TextRequest(texte=texte).texte
        except Exception:
            raise HTTPException(422, "Texte invalide (3 à %d caractères)" % config.MAX_TEXT_CHARS)
        return _result("texte", clean)
    raise HTTPException(422, "Fournir un champ « texte » ou un fichier image/audio")


@app.get("/health", tags=["divers"])
def health():
    return {"status": "ok"}


# Fichiers statiques de l'interface (CSS, JavaScript) : web/css et web/js -> /static/...
app.mount("/static", StaticFiles(directory=config.ROOT / "web"), name="static")


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(config.ROOT / "web" / "index.html")
