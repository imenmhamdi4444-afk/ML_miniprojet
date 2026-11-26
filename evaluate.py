"""Évaluation des canaux image et audio sur le dataset fourni.

Usage :
    python evaluate.py image     # OCR + classifieur sur images/ (9 captures)
    python evaluate.py audio     # transcription + classifieur sur audios/ (9 fichiers)
    python evaluate.py texte     # classifieur seul sur textes.csv
"""
import re
import sys
import time

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix, f1_score

from app import config
from app.classifier import predict_sentiment

LABELS = config.CLASSES


def normalise(s: str) -> str:
    """Minuscules, sans ponctuation (pour comparer OCR / ASR à la référence)."""
    return re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", s.lower())).strip()


def wer(ref: str, hyp: str) -> float:
    """Word Error Rate = (S + D + I) / N, calculé par distance d'édition sur les mots."""
    r, h = normalise(ref).split(), normalise(hyp).split()
    d = [[0] * (len(h) + 1) for _ in range(len(r) + 1)]
    for i in range(len(r) + 1):
        d[i][0] = i
    for j in range(len(h) + 1):
        d[0][j] = j
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            cost = 0 if r[i - 1] == h[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + cost)
    return d[len(r)][len(h)] / max(len(r), 1)


def main(channel: str):
    if channel == "texte":
        df = pd.read_csv(config.DATA_DIR / "textes.csv")
        pairs = [(t, t, y) for t, y in zip(df["texte"], df["sentiment_ref"])]
        times = [0.0] * len(df)
    elif channel == "image":
        from app import ocr
        df = pd.read_csv(config.DATA_DIR / "images.csv")
        pairs, times = [], []
        for _, row in df.iterrows():
            t0 = time.time()
            text = ocr.extract_text_from_path(config.DATA_DIR / "images" / row["fichier"])
            times.append(time.time() - t0)
            pairs.append((row["texte_attendu_ocr"], text, row["sentiment_ref"]))
    elif channel == "audio":
        from app import asr
        df = pd.read_csv(config.DATA_DIR / "audios.csv")
        pairs, times = [], []
        for _, row in df.iterrows():
            name = row["fichier"].replace(".wav", ".mp3")      # le dataset contient des .mp3
            with open(config.DATA_DIR / "audios" / name, "rb") as f:
                t0 = time.time()
                text = asr.transcribe(f.read(), name)
                times.append(time.time() - t0)
            pairs.append((row["transcription_reference"], text, row["sentiment_ref"]))
    else:
        sys.exit(__doc__)

    y_true = [p[2] for p in pairs]
    y_pred = [predict_sentiment(p[1])[0] for p in pairs]
    print(f"\n=== Canal « {channel} » : {len(pairs)} exemples ===")
    if channel != "texte":
        scores = [wer(ref, hyp) for ref, hyp, _ in pairs]
        label = "WER moyen" if channel == "audio" else "WER (mots) moyen de l'OCR"
        print(f"{label} : {sum(scores) / len(scores):.3f}   |   latence moyenne : {sum(times) / len(times):.2f} s")
        for (ref, hyp, _), s in zip(pairs, scores):
            print(f"  WER={s:.2f} | {hyp[:90]}")
    print(f"\nmacro-F1 : {f1_score(y_true, y_pred, average='macro', labels=LABELS, zero_division=0):.3f}")
    print(classification_report(y_true, y_pred, labels=LABELS, zero_division=0))
    print("Matrice de confusion", LABELS)
    print(confusion_matrix(y_true, y_pred, labels=LABELS))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
