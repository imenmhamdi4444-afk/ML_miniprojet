"""Module Image : extraction de texte brut avec pytesseract (OCR)."""
import io
import os
import shutil

import pytesseract
from PIL import Image

from . import config

# Windows : si tesseract n'est pas dans le PATH, on essaie les emplacements habituels.
if shutil.which("tesseract") is None:
    for candidate in (
        r"C:\Program Files\Tesseract-OCR\tesseract.exe",
        r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
    ):
        if os.path.exists(candidate):
            pytesseract.pytesseract.tesseract_cmd = candidate
            break


def extract_text(data: bytes) -> str:
    """Prend le contenu binaire d'une image et retourne le texte reconnu (une seule ligne)."""
    image = Image.open(io.BytesIO(data)).convert("L")   # niveaux de gris
    raw = pytesseract.image_to_string(image, lang=config.OCR_LANG)
    return " ".join(raw.split())


def extract_text_from_path(path) -> str:
    with open(path, "rb") as f:
        return extract_text(f.read())
