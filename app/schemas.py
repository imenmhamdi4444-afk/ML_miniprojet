"""Schémas Pydantic : validation des entrées et format de la réponse unifiée."""
from typing import Dict, Literal

from pydantic import BaseModel, Field, field_validator

from . import config


class TextRequest(BaseModel):
    texte: str = Field(..., min_length=3, max_length=config.MAX_TEXT_CHARS,
                       description="Avis client à analyser")

    @field_validator("texte")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Le texte ne doit pas être vide")
        return value


class PredictionResponse(BaseModel):
    source: Literal["texte", "image", "audio"]
    texte_extrait: str
    sentiment_predit: Literal["positif", "negatif", "neutre"]
    confiance: float = Field(..., ge=0, le=1)
    probabilites: Dict[str, float]
