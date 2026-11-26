# Classifieur de sentiment multi-source (E-commerce Customer Voice)

Mini-projet ML Appliqué 2026 — un même problème (prédire *positif / négatif / neutre*) pour trois
types d'entrée, grâce à une **architecture en cascade** : image (OCR) et audio (ASR) sont
convertis en texte, puis **un seul classifieur texte** décide.

```
Texte ──────────────────────────────┐
Image ──► OCR (pytesseract) ────────┼──► Classifieur TF-IDF + Régression logistique ──► JSON unifié
Audio ──► Transcription (Whisper) ──┘
```

Réponse JSON unifiée :
```json
{"source": "image", "texte_extrait": "...", "sentiment_predit": "positif",
 "confiance": 0.89, "probabilites": {"negatif": 0.04, "neutre": 0.07, "positif": 0.89}}
```

## Structure
```
app/            API et modules (config, preprocessing, classifier, ocr, asr, schemas, main)
web/index.html  mini-application web de test (HTML/JS, servie par l'API)
tests/          tests pytest (test_api.py)
data_test_v2/   dataset de référence (textes.csv, images/, audios/, CSV) + textes_complementaires.csv
models/         model.pkl, vectorizer.pkl, metrics.json (générés par train.py)
train.py        entraînement + évaluation + sauvegarde des artefacts
evaluate.py     évaluation des canaux image / audio
```

## Installation (Windows, cmd)
```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```
Programmes externes :
- **Tesseract OCR** avec le pack de langue **français** (`tesseract --list-langs` doit afficher `fra`).
- **ffmpeg** (`winget install ffmpeg`) — requis par Whisper pour lire les fichiers audio.
- Audio : soit une clé Groq (`set GROQ_API_KEY=...`, moteur `whisper-large-v3-turbo`),
  soit Whisper local (`pip install openai-whisper`, modèle `base`).

## Utilisation
```bat
python train.py                          :: entraîne et sauvegarde models/*.pkl
uvicorn app.main:app --reload            :: lance l'API
```
- Application web : http://127.0.0.1:8000/
- Documentation Swagger : http://127.0.0.1:8000/docs  (ReDoc : `/redoc`)
- Tests : `pytest -v`
- Évaluation : `python evaluate.py texte|image|audio`

## Routes
| Route | Entrée | Remarque |
|---|---|---|
| `POST /predict/text` | JSON `{"texte": "..."}` | 3 à 5000 caractères |
| `POST /predict/image` | fichier `file` (multipart) | png/jpg/webp/bmp, max 5 Mo |
| `POST /predict/audio` | fichier `file` (multipart) | mp3/wav/ogg/m4a/flac, max 15 Mo |
| `POST /predict` | champ `texte` **ou** fichier `file` | détection automatique du type |

Erreurs : `422` (charge utile invalide : champ manquant, texte vide, mauvais type, fichier corrompu),
`413` (fichier trop gros), `503` (aucun moteur de transcription disponible).

## Choix techniques
- **TF-IDF (uni+bigrammes) + Régression logistique** : léger, rapide, probabilités natives (champ `confiance`).
- **Nettoyage** : minuscules, suppression de la ponctuation/chiffres et des stop-words, mais **les négations
  sont conservées** (« pas », « ne », « sans »...) car elles inversent le sens.
- **Corpus complémentaire** : `textes.csv` ne contient que 24 textes. En validation croisée sur ces seuls
  24 textes, le score est au niveau du hasard (~25 %). J'ai donc ajouté 90 avis écrits par moi
  (`textes_complementaires.csv`). `python train.py --no-extra` permet de n'utiliser que le fichier fourni.
- **Évaluation sans fuite** : entraînement sur le corpus complémentaire seul, test sur `textes.csv`, sur le
  texte OCR de référence et sur les transcriptions de référence (jamais vus à l'entraînement).
- **Endpoints `def` (et non `async def`)** : OCR et Whisper sont bloquants ; FastAPI les exécute dans un pool de threads.

## Résultats
Voir `models/metrics.json` après `python train.py` (à compléter avec vos chiffres) :

| Évaluation | Résultat |
|---|---|
| Entraînement corpus complémentaire → test `textes.csv` (24) | accuracy 0,875 |
| Validation croisée 5 plis (114 textes) | macro-F1 ≈ 0,79 |
| Canal image (OCR + classifieur, 9 captures) | macro-F1 = _à compléter_ |
| Canal audio (Whisper + classifieur, 9 fichiers) | WER = _à compléter_ / macro-F1 = _à compléter_ |

## Limites
Jeu de données très petit (les tests image/audio ont 9 exemples : non significatifs statistiquement),
pas de gestion de l'ironie, français uniquement, qualité dépendante de l'OCR/ASR (les erreurs se propagent),
confiance non calibrée.

## Captures d'écran
_À ajouter dans le dossier `screenshots/` :_ application web (texte, image, audio) et Swagger `/docs`.
