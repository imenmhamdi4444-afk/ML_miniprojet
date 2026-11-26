"""Tests unitaires et d'intégration de l'API (pytest + TestClient).

Lancer :  pytest -v        (après `python train.py`)
Whisper est remplacé par un faux transcripteur : les tests ne dépendent ni de Groq ni du réseau.
"""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import config
from app.main import app
from app.preprocessing import clean_text

client = TestClient(app)
DATA = config.DATA_DIR
KEYS = {"source", "texte_extrait", "sentiment_predit", "confiance", "probabilites"}


def check_schema(body, source):
    assert KEYS <= body.keys()
    assert body["source"] == source
    assert body["sentiment_predit"] in {"positif", "negatif", "neutre"}
    assert 0 <= body["confiance"] <= 1
    assert abs(sum(body["probabilites"].values()) - 1) < 0.01


# ---------------------------------------------------------------- prétraitement
def test_clean_text_lowercase_and_stopwords():
    assert clean_text("Le PRODUIT est TOP !!!") == "produit top"


def test_clean_text_keeps_negations():
    assert "pas" in clean_text("ça ne marche pas du tout").split()


def test_clean_text_removes_ocr_header():
    assert "png" not in clean_text("CAPTURE AVIS CLIEN 101.png Livraison rapide")


# ---------------------------------------------------------------- /predict/text
@pytest.mark.parametrize("texte,attendu", [
    ("Excellent produit, livraison rapide, je recommande vivement !", "positif"),
    ("Article cassé, service client injoignable, très déçu.", "negatif"),
    ("Colis reçu mardi, taille standard, rien de particulier.", "neutre"),
])
def test_text_ok(texte, attendu):
    r = client.post("/predict/text", json={"texte": texte})
    assert r.status_code == 200
    check_schema(r.json(), "texte")
    assert r.json()["sentiment_predit"] == attendu


@pytest.mark.parametrize("payload", [
    {}, {"texte": ""}, {"texte": "   "}, {"texte": 12345}, {"texte": None}, {"texte": "a" * 6000},
])
def test_text_invalid_422(payload):
    assert client.post("/predict/text", json=payload).status_code == 422


def test_text_not_json_422():
    assert client.post("/predict/text", content="pas du json",
                       headers={"Content-Type": "application/json"}).status_code == 422


# ---------------------------------------------------------------- /predict/image
def test_image_ok():
    with open(DATA / "images" / "I01.png", "rb") as f:
        r = client.post("/predict/image", files={"file": ("I01.png", f, "image/png")})
    assert r.status_code == 200
    body = r.json()
    check_schema(body, "image")
    assert "livraison" in body["texte_extrait"].lower()
    assert body["sentiment_predit"] == "positif"


def test_image_wrong_type_422():
    r = client.post("/predict/image", files={"file": ("a.txt", b"bonjour", "text/plain")})
    assert r.status_code == 422


def test_image_corrupt_422():
    r = client.post("/predict/image", files={"file": ("a.png", b"ceci n'est pas une image", "image/png")})
    assert r.status_code == 422


def test_image_empty_422():
    assert client.post("/predict/image", files={"file": ("a.png", b"", "image/png")}).status_code == 422


def test_image_missing_file_422():
    assert client.post("/predict/image").status_code == 422


def test_image_too_big_413():
    big = b"0" * (config.MAX_IMAGE_BYTES + 1)
    assert client.post("/predict/image", files={"file": ("a.png", big, "image/png")}).status_code == 413


# ---------------------------------------------------------------- /predict/audio
@pytest.fixture
def fake_asr(monkeypatch):
    monkeypatch.setattr("app.asr.transcribe",
                        lambda data, filename="": "Excellent rapport qualité-prix, je recommande cette boutique.")


def test_audio_ok(fake_asr):
    r = client.post("/predict/audio", files={"file": ("A04.mp3", b"faux-audio", "audio/mpeg")})
    assert r.status_code == 200
    body = r.json()
    check_schema(body, "audio")
    assert body["sentiment_predit"] == "positif"


def test_audio_wrong_type_422(fake_asr):
    assert client.post("/predict/audio", files={"file": ("a.pdf", b"x", "application/pdf")}).status_code == 422


def test_audio_missing_file_422():
    assert client.post("/predict/audio").status_code == 422


def test_audio_too_big_413(fake_asr):
    big = b"0" * (config.MAX_AUDIO_BYTES + 1)
    assert client.post("/predict/audio", files={"file": ("a.mp3", big, "audio/mpeg")}).status_code == 413


def test_audio_empty_transcription_422(monkeypatch):
    monkeypatch.setattr("app.asr.transcribe", lambda data, filename="": "   ")
    r = client.post("/predict/audio", files={"file": ("a.mp3", b"x", "audio/mpeg")})
    assert r.status_code == 422


# ---------------------------------------------------------------- /predict (auto)
def test_auto_text():
    r = client.post("/predict", data={"texte": "Produit nul, je suis très déçu."})
    assert r.status_code == 200 and r.json()["source"] == "texte"


def test_auto_image():
    with open(DATA / "images" / "I02.png", "rb") as f:
        r = client.post("/predict", files={"file": ("I02.png", f, "image/png")})
    assert r.status_code == 200 and r.json()["source"] == "image"


def test_auto_audio(fake_asr):
    r = client.post("/predict", files={"file": ("A01.mp3", b"faux-audio", "audio/mpeg")})
    assert r.status_code == 200 and r.json()["source"] == "audio"


def test_auto_unknown_file_422():
    assert client.post("/predict", files={"file": ("a.zip", b"x", "application/zip")}).status_code == 422


def test_auto_empty_422():
    assert client.post("/predict").status_code == 422


# ---------------------------------------------------------------- divers
def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_home_page():
    r = client.get("/")
    assert r.status_code == 200 and "Classifieur" in r.text
