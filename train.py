"""Étape 1 : entraînement et évaluation du classifieur de sentiment texte.

Usage :
    python train.py              # textes.csv + corpus complémentaire (recommandé)
    python train.py --no-extra   # uniquement textes.csv fourni (24 textes)

Produit : models/model.pkl, models/vectorizer.pkl, models/metrics.json
"""
import argparse
import json

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, confusion_matrix, f1_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

from app import config
from app.preprocessing import clean_text

LABELS = config.CLASSES


def make_vectorizer():
    # unigrammes + bigrammes ("pas du tout"), tf sous-linéaire
    return TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)


def make_model():
    return LogisticRegression(C=10, max_iter=1000, class_weight="balanced")


def fit(texts, labels):
    vec, model = make_vectorizer(), make_model()
    model.fit(vec.fit_transform(texts.map(clean_text)), labels)
    return vec, model


def score(vec, model, texts, labels, title):
    pred = model.predict(vec.transform(texts.map(clean_text)))
    f1 = f1_score(labels, pred, average="macro", labels=LABELS, zero_division=0)
    acc = float((pred == labels).mean())
    print(f"--- {title} : accuracy = {acc:.3f} | macro-F1 = {f1:.3f} (n={len(labels)})")
    print("    matrice de confusion (réel en lignes / prédit en colonnes)", LABELS)
    for row in confusion_matrix(labels, pred, labels=LABELS):
        print("    ", row)
    return {"accuracy": acc, "macro_f1": float(f1), "n": int(len(labels))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-extra", action="store_true", help="n'utiliser que textes.csv")
    args = ap.parse_args()

    config.MODELS_DIR.mkdir(exist_ok=True)
    base = pd.read_csv(config.DATA_DIR / "textes.csv")
    extra = pd.read_csv(config.DATA_DIR / "textes_complementaires.csv")
    ocr = pd.read_csv(config.DATA_DIR / "images.csv").rename(columns={"texte_attendu_ocr": "texte"})
    asr = pd.read_csv(config.DATA_DIR / "audios.csv").rename(columns={"transcription_reference": "texte"})
    metrics = {"labels": LABELS, "extra_corpus": not args.no_extra}

    if not args.no_extra:
        # --- A) Test 100 % indépendant : entraînement sur le corpus complémentaire seul
        print("=== A) Entraînement sur le corpus complémentaire (90) -> test sur les données fournies ===")
        vec, model = fit(extra["texte"], extra["sentiment_ref"])
        metrics["holdout"] = {
            "textes.csv": score(vec, model, base["texte"], base["sentiment_ref"], "textes.csv (24)"),
            "images.csv (texte OCR de référence)": score(vec, model, ocr["texte"], ocr["sentiment_ref"], "images.csv (9)"),
            "audios.csv (transcription de référence)": score(vec, model, asr["texte"], asr["sentiment_ref"], "audios.csv (9)"),
        }
        train_df = pd.concat([base, extra], ignore_index=True)
    else:
        train_df = base

    # --- B) Validation croisée stratifiée sur l'ensemble d'entraînement final
    print(f"\n=== B) Validation croisée 5 plis sur {len(train_df)} textes ===")
    pipe = make_pipeline(
        TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, preprocessor=clean_text), make_model())
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    pred = cross_val_predict(pipe, train_df["texte"], train_df["sentiment_ref"], cv=cv)
    print(classification_report(train_df["sentiment_ref"], pred, labels=LABELS, zero_division=0))
    print("Matrice de confusion :", LABELS)
    print(confusion_matrix(train_df["sentiment_ref"], pred, labels=LABELS))
    rep = classification_report(train_df["sentiment_ref"], pred, labels=LABELS, output_dict=True, zero_division=0)
    metrics["cv"] = {"accuracy": rep["accuracy"], "macro_f1": rep["macro avg"]["f1-score"], "n": len(train_df)}

    # --- C) Modèle final + sauvegarde des artefacts
    vec, model = fit(train_df["texte"], train_df["sentiment_ref"])
    joblib.dump(model, config.MODEL_PATH)
    joblib.dump(vec, config.VECTORIZER_PATH)
    (config.MODELS_DIR / "metrics.json").write_text(json.dumps(metrics, indent=2, ensure_ascii=False), encoding="utf-8")
    print("\nArtefacts sauvegardés dans", config.MODELS_DIR)


if __name__ == "__main__":
    main()
