"""Chargement du modèle sérialisé et prédiction de sentiment à partir de texte."""
from __future__ import annotations

import threading
from typing import Tuple

import joblib

from . import config
from .preprocessing import clean_text

_lock = threading.Lock()
_cache: dict = {}


def load_artifacts():
    """Charge (et met en cache) model.pkl et vectorizer.pkl."""
    with _lock:
        if "model" not in _cache:
            if not config.MODEL_PATH.exists() or not config.VECTORIZER_PATH.exists():
                raise FileNotFoundError(
                    "Modèle introuvable : lancez d'abord `python train.py`."
                )
            _cache["model"] = joblib.load(config.MODEL_PATH)
            _cache["vectorizer"] = joblib.load(config.VECTORIZER_PATH)
    return _cache["model"], _cache["vectorizer"]


def predict_sentiment(text: str) -> Tuple[str, float, dict]:
    """Retourne (sentiment, confiance, probabilités par classe)."""
    model, vectorizer = load_artifacts()
    X = vectorizer.transform([clean_text(text)])
    proba = model.predict_proba(X)[0]
    classes = list(model.classes_)
    best = int(proba.argmax())
    return classes[best], float(proba[best]), {c: round(float(p), 4) for c, p in zip(classes, proba)}
