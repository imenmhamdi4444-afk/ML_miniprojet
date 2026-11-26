"""Module Audio : transcription de la parole en texte (ASR) avec Whisper.

Deux moteurs, choisis automatiquement :
  1. API Groq (whisper-large-v3-turbo) si la variable d'environnement GROQ_API_KEY existe
     -> léger, rapide, comme à l'atelier 3.
  2. Whisper local (package openai-whisper) sinon -> nécessite ffmpeg.
"""
import os
import tempfile

from . import config

_local_model = None


class ASRUnavailable(RuntimeError):
    """Aucun moteur de transcription n'est disponible."""


def _transcribe_groq(path: str) -> str:
    from groq import Groq

    with open(path, "rb") as fh:
        result = Groq().audio.transcriptions.create(
            file=(os.path.basename(path), fh.read()),
            model=config.GROQ_MODEL,
            language=config.ASR_LANGUAGE,
        )
    return result.text.strip()


def _transcribe_local(path: str) -> str:
    global _local_model
    try:
        import whisper
    except ImportError as exc:
        raise ASRUnavailable(
            "Aucun moteur ASR : définissez GROQ_API_KEY ou installez openai-whisper."
        ) from exc
    if _local_model is None:
        _local_model = whisper.load_model(config.WHISPER_MODEL)
    return _local_model.transcribe(path, language=config.ASR_LANGUAGE)["text"].strip()


def transcribe(data: bytes, filename: str = "audio.mp3") -> str:
    """Transcrit le contenu binaire d'un fichier audio (mp3, wav, ...)."""
    suffix = os.path.splitext(filename)[1] or ".mp3"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=False) as tmp:
        tmp.write(data)
        path = tmp.name
    try:
        if os.getenv("GROQ_API_KEY"):
            return _transcribe_groq(path)
        return _transcribe_local(path)
    finally:
        os.remove(path)
