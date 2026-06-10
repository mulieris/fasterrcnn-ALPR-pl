"""Dyspozytor: wybór backendu OCR na przygotowanym wycinku."""

from __future__ import annotations

import numpy as np

from .config import normalizuj_silnik_ocr
from .easyocr_backend import odczytaj_tablice_easyocr
from .keras_backend import odczytaj_tablice_keras
from .tesseract_backend import odczytaj_tablice_tesseract


def odczytaj_tekst_tablicy(
    wycinek_do_ocr: np.ndarray,
    width_px: int,
    height_px: int,
    silnik: str = "keras",
) -> tuple[str, str]:
    """
    Uruchamia OCR na przygotowanym wycinku (po eurobandzie i ewentualnym obcięciu do dołu).
    Parametr silnik: keras, easyocr lub tesseract.
    """
    b = normalizuj_silnik_ocr(silnik)
    if b == "easyocr":
        return odczytaj_tablice_easyocr(wycinek_do_ocr, width_px=width_px, height_px=height_px)
    if b == "tesseract":
        return odczytaj_tablice_tesseract(wycinek_do_ocr, width_px=width_px, height_px=height_px)
    return odczytaj_tablice_keras(wycinek_do_ocr, width_px=width_px, height_px=height_px)
