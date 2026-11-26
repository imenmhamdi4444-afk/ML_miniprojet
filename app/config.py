"""Configuration centrale : chemins, classes, limites de validation."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data_test_v2"
MODELS_DIR = ROOT / "models"
MODEL_PATH = MODELS_DIR / "model.pkl"
VECTORIZER_PATH = MODELS_DIR / "vectorizer.pkl"

CLASSES = ["negatif", "neutre", "positif"]

# Limites de validation des entrées
MAX_TEXT_CHARS = 5000
MAX_IMAGE_BYTES = 5 * 1024 * 1024    # 5 Mo
MAX_AUDIO_BYTES = 15 * 1024 * 1024   # 15 Mo
IMAGE_EXT = {".png", ".jpg", ".jpeg", ".webp", ".bmp"}
AUDIO_EXT = {".mp3", ".wav", ".ogg", ".m4a", ".flac", ".webm"}

# OCR / ASR
OCR_LANG = "fra"
ASR_LANGUAGE = "fr"
GROQ_MODEL = "whisper-large-v3-turbo"   # utilisé si la variable GROQ_API_KEY existe
WHISPER_MODEL = "base"                  # sinon Whisper local (base | small | medium)
