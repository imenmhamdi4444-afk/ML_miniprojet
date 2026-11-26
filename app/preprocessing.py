"""Nettoyage minimal du texte (minuscules, ponctuation, chiffres, stop-words)."""
import re

# Stop-words français minimalistes. On CONSERVE volontairement les négations
# (ne, pas, plus, sans, aucun, jamais...) car elles portent le sentiment.
STOPWORDS = {
    "le", "la", "les", "un", "une", "des", "du", "de", "d", "l", "et", "ou", "à", "a",
    "au", "aux", "en", "dans", "sur", "sous", "par", "pour", "avec", "ce", "cet",
    "cette", "ces", "se", "sa", "son", "ses", "mon", "ma", "mes", "ton", "ta", "tes",
    "je", "j", "tu", "il", "elle", "on", "nous", "vous", "ils", "elles", "me", "m",
    "te", "t", "s", "qui", "que", "qu", "est", "sont", "été", "être", "avoir", "ai",
    "as", "ont", "c", "y", "ça", "cela", "ceci", "mais", "donc", "or", "ni", "car",
    "si", "comme", "lors", "ma", "tout", "toute", "tous", "toutes",
}

_NOISE = re.compile(r"capture\s+avis\s+clien\w*\s*[—\-]?\s*\d*\.?png", re.I)  # en-tête OCR
_NON_WORD = re.compile(r"[^a-zàâäçéèêëîïôöùûüÿœæ\s']", re.I)
_SPACES = re.compile(r"\s+")


def clean_text(text: str, remove_stopwords: bool = True) -> str:
    """Minuscules, retrait du bruit OCR, des chiffres/ponctuation et des stop-words."""
    text = _NOISE.sub(" ", text or "")
    text = text.lower().replace("’", "'")
    text = _NON_WORD.sub(" ", text)           # retire chiffres, #, ★, ponctuation
    text = text.replace("'", " ")
    tokens = _SPACES.sub(" ", text).strip().split(" ")
    if remove_stopwords:
        tokens = [t for t in tokens if t and t not in STOPWORDS]
    return " ".join(t for t in tokens if t)
