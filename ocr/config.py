"""Wybór i normalizacja silnika OCR (keras | easyocr | tesseract)."""

from __future__ import annotations

import os

DOSTEPNE_SILNIKI_OCR = ("keras", "easyocr", "tesseract")
DOMYSLNY_SILNIK_OCR = "keras"
# Opcjonalnie: export PLATE_OCR_BACKEND=easyocr — domyślny silnik bez --ocr przy każdym uruchomieniu
ZMIENNA_SRODOWISKA_OCR = "PLATE_OCR_BACKEND"
# Dla Tesseract (jakość): export TESSERACT_LANG=pol+eng po brew install tesseract-lang
# Dla EasyOCR: export EASYOCR_LANG=pl,en (domyślnie en,pl — pierwsze uruchomienie może pobrać modele PL)


def normalizuj_silnik_ocr(backend: str | None) -> str:
    """Zwraca kanoniczną nazwę: keras | easyocr | tesseract (nie czyta ENV)."""
    b = (backend or DOMYSLNY_SILNIK_OCR).lower().strip()
    if b in ("easy", "easyocr"):
        return "easyocr"
    if b in ("tesseract", "tess"):
        return "tesseract"
    return "keras"


def rozwiaz_silnik_ocr(explicit: str | None = None) -> str:
    """
    Kolejność wyboru silnika OCR:
    1) argument jawny (uruchom_bez_gui(..., ocr_backend=\"tesseract\") albo --ocr z CLI),
    2) zmienna środowiskowa PLATE_OCR_BACKEND,
    3) DOMYSLNY_SILNIK_OCR (keras).
    """
    if explicit is not None and str(explicit).strip() != "":
        return normalizuj_silnik_ocr(str(explicit).strip())
    env = os.environ.get(ZMIENNA_SRODOWISKA_OCR, "").strip()
    if env:
        return normalizuj_silnik_ocr(env)
    return normalizuj_silnik_ocr(DOMYSLNY_SILNIK_OCR)
