"""Wspólne przygotowanie wycinka przed OCR (euroband, górny pas, kontrast)."""

from __future__ import annotations

import cv2
import numpy as np


def _blue_plate_fraction(bgr: np.ndarray) -> float:
    """Udział pikseli typowego niebieskiego tła tablicy (dyplomacja / służby)."""
    hsv = cv2.cvtColor(bgr, cv2.COLOR_BGR2HSV)
    m = (
        (hsv[:, :, 0] >= 88)
        & (hsv[:, :, 0] <= 136)
        & (hsv[:, :, 1] >= 42)
        & (hsv[:, :, 2] >= 45)
    )
    return float(np.mean(m))


def przygotuj_wejscie_ocr(
    wycinek_bgr: np.ndarray, preprocessuj: bool = False
) -> tuple[np.ndarray, int, int, int, int]:
    """
    Zwraca (wycinek_do_ocr, h_crop, w_crop, inner_w, ocr_h).
    inner_w / ocr_h — wymiary logiczne przekazywane do sortowania w OCR.
    """
    h_crop, w_crop = wycinek_bgr.shape[:2]
    blue_frac = _blue_plate_fraction(wycinek_bgr)

    # Globalne wskaźniki jakości — używane do lekkiego automatycznego wzmocnienia
    gray0 = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2GRAY)
    contrast = float(np.std(gray0))

    if preprocessuj:
        gray = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2GRAY)
        _, thresh = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        wycinek_do_ocr = cv2.cvtColor(thresh, cv2.COLOR_GRAY2BGR)
    else:
        wycinek_do_ocr = wycinek_bgr.copy()
        # Białe znaki na niebieskim: mocniejszy kontrast w L (LAB) poprawia Tesseract / EasyOCR
        if blue_frac > 0.12:
            lab = cv2.cvtColor(wycinek_do_ocr, cv2.COLOR_BGR2LAB)
            clahe = cv2.createCLAHE(clipLimit=2.6, tileGridSize=(8, 8))
            lab[:, :, 0] = clahe.apply(lab[:, :, 0])
            wycinek_do_ocr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
        # Ogólnie: niski kontrast → delikatne CLAHE w L
        elif contrast < 34.0:
            lab = cv2.cvtColor(wycinek_do_ocr, cv2.COLOR_BGR2LAB)
            clahe = cv2.createCLAHE(clipLimit=2.1, tileGridSize=(8, 8))
            lab[:, :, 0] = clahe.apply(lab[:, :, 0])
            wycinek_do_ocr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
            if contrast < 26.0:
                b = cv2.GaussianBlur(wycinek_do_ocr, (0, 0), 1.05)
                wycinek_do_ocr = cv2.addWeighted(wycinek_do_ocr, 1.22, b, -0.22, 0)

    # Na niebieskiej tablicy litera „W” jest z lewej — nie obcinaj jak szeroki euroband
    if w_crop > 120:
        skip_left = int(0.03 * w_crop) if blue_frac > 0.12 else int(0.10 * w_crop)
    else:
        skip_left = 0
    wycinek_do_ocr = wycinek_do_ocr[:, skip_left:, :]
    ocr_h = h_crop
    if h_crop <= (w_crop - skip_left) * 0.65 and h_crop > 40:
        ocr_h = max(int(0.72 * h_crop), 24)
        wycinek_do_ocr = wycinek_do_ocr[:ocr_h, :, :]
    if blue_frac > 0.12:
        wycinek_do_ocr = cv2.convertScaleAbs(wycinek_do_ocr, alpha=1.18, beta=12)
        mh, mw = wycinek_do_ocr.shape[:2]
        if min(mh, mw) < 96:
            wycinek_do_ocr = cv2.resize(
                wycinek_do_ocr,
                (max(1, int(mw * 1.35)), max(1, int(mh * 1.35))),
                interpolation=cv2.INTER_CUBIC,
            )
    else:
        # niebieskie ma osobne wzmocnienie; reszta: lekko adaptuj do kontrastu
        if contrast < 30.0:
            wycinek_do_ocr = cv2.convertScaleAbs(wycinek_do_ocr, alpha=1.16, beta=10)
        else:
            wycinek_do_ocr = cv2.convertScaleAbs(wycinek_do_ocr, alpha=1.08, beta=8)
    inner_w = w_crop - skip_left
    return wycinek_do_ocr, h_crop, w_crop, inner_w, ocr_h
