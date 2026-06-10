"""
Pakiet OCR: trzy backendy (keras-ocr, EasyOCR, Tesseract) + wspólny preprocessing i konfiguracja.
"""

from .config import (
    DOMYSLNY_SILNIK_OCR,
    DOSTEPNE_SILNIKI_OCR,
    ZMIENNA_SRODOWISKA_OCR,
    normalizuj_silnik_ocr,
    rozwiaz_silnik_ocr,
)
from .preprocess import przygotuj_wejscie_ocr
from .read import odczytaj_tekst_tablicy
from .text_utils import (
    formatuj_podsumowanie_metryk,
    ocena_jakosci_tablicy,
    oczysc_tekst_tablicy,
    wspolczynnik_bledu_slow,
    wspolczynnik_bledu_znakow,
)

__all__ = [
    "DOMYSLNY_SILNIK_OCR",
    "DOSTEPNE_SILNIKI_OCR",
    "ZMIENNA_SRODOWISKA_OCR",
    "formatuj_podsumowanie_metryk",
    "ocena_jakosci_tablicy",
    "oczysc_tekst_tablicy",
    "normalizuj_silnik_ocr",
    "przygotuj_wejscie_ocr",
    "odczytaj_tekst_tablicy",
    "rozwiaz_silnik_ocr",
    "wspolczynnik_bledu_slow",
    "wspolczynnik_bledu_znakow",
]
