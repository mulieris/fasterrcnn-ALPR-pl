"""OCR przez keras-ocr (TensorFlow)."""

from __future__ import annotations

import os

os.environ.setdefault("TF_USE_LEGACY_KERAS", "1")

import importlib.util
from pathlib import Path

import cv2
import numpy as np

from .text_utils import oczysc_tekst_tablicy, ocena_jakosci_tablicy

_ocr_pipeline = None

# CRAFT: mało presetów × mało wariantów obrazu — każdy wywołanie recognize() jest kosztowne (TF).
_KERAS_DETECT_PRESETS: tuple[dict[str, float | int], ...] = (
    {},
    {
        "detection_threshold": 0.58,
        "text_threshold": 0.32,
        "link_threshold": 0.36,
        "size_threshold": 8,
    },
    {
        "detection_threshold": 0.72,
        "text_threshold": 0.42,
        "link_threshold": 0.42,
        "size_threshold": 14,
    },
)


def _patch_keras_ocr_recognition_for_keras3():
    """
    keras-ocr 0.9.3 używa Dense(..., weights=[...]) — w Keras 3 / TF 2.16+ to powoduje błąd.
    Łatka idempotentna: zamiana na kernel_initializer / bias_initializer.
    """
    spec = importlib.util.find_spec("keras_ocr")
    if spec is None or not spec.submodule_search_locations:
        return
    rec_path = Path(spec.submodule_search_locations[0]) / "recognition.py"
    if not rec_path.is_file():
        return
    text = rec_path.read_text(encoding="utf-8")
    if "kernel_initializer=tf.constant_initializer" in text and "locnet_y = keras.layers.Dense" in text:
        return
    old = """        locnet_y = keras.layers.Dense(
            6,
            weights=[
                np.zeros((64, 6), dtype="float32"),
                np.array([[1, 0, 0], [0, 1, 0]], dtype="float32").flatten(),
            ],
        )(locnet_y)"""
    new = """        locnet_y = keras.layers.Dense(
            6,
            kernel_initializer=tf.constant_initializer(
                np.zeros((64, 6), dtype="float32")
            ),
            bias_initializer=tf.constant_initializer(
                np.array([[1, 0, 0], [0, 1, 0]], dtype="float32").flatten()
            ),
        )(locnet_y)"""
    if old not in text:
        return
    rec_path.write_text(text.replace(old, new, 1), encoding="utf-8")


def get_keras_ocr_pipeline():
    global _ocr_pipeline
    if _ocr_pipeline is None:
        _patch_keras_ocr_recognition_for_keras3()
        import keras_ocr  # opóźniony import: imgaug wymaga NumPy < 2

        print("Uruchamiam keras-ocr... (pierwsze uruchomienie może pobrać modele)")
        _ocr_pipeline = keras_ocr.pipeline.Pipeline()
        print("keras-ocr gotowy!")
    return _ocr_pipeline


def odczytaj_tablice_keras(
    wycinek_bgr: np.ndarray, width_px: int | None = None, height_px: int | None = None
) -> tuple[str, str]:
    """
    Rozpoznaje tekst na wycinku (BGR). Motocykl: sortowanie góra→dół.

    keras-ocr jest wrażliwy na kontrast/skalę, więc próbujemy kilku wariantów
    preprocessuj i wybieramy wynik najlepiej pasujący do formatu tablicy.
    """
    pipeline = get_keras_ocr_pipeline()

    def _normalize_for_craft(rgb: np.ndarray) -> np.ndarray:
        """
        Stabilizacja wejścia dla detektora CRAFT w keras-ocr.
        W praktyce najpewniej działa: ogranicz max rozmiar + dopaduj do LCM(6,32)=96.
        """
        h, w = rgb.shape[:2]
        max_dim = max(h, w)
        if max_dim > 960:
            scale = 960 / max_dim
            rgb = cv2.resize(
                rgb,
                (max(1, int(w * scale)), max(1, int(h * scale))),
                interpolation=cv2.INTER_AREA,
            )
            h, w = rgb.shape[:2]
        # Letterbox do wielokrotności 96 (NWW typowych stride/bloków detektora)
        m = 96
        nh = ((h + m - 1) // m) * m
        nw = ((w + m - 1) // m) * m
        if nh == h and nw == w:
            return rgb
        pad_b = nh - h
        pad_r = nw - w
        return cv2.copyMakeBorder(rgb, 0, pad_b, 0, pad_r, borderType=cv2.BORDER_REPLICATE)

    def _variants(bgr: np.ndarray) -> list[np.ndarray]:
        out: list[np.ndarray] = [bgr]
        h, w = bgr.shape[:2]
        gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
        # 1) CLAHE w L (LAB)
        try:
            lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
            clahe = cv2.createCLAHE(clipLimit=2.4, tileGridSize=(8, 8))
            lab[:, :, 0] = clahe.apply(lab[:, :, 0])
            out.append(cv2.cvtColor(lab, cv2.COLOR_LAB2BGR))
        except Exception:
            pass
        # 2) Lekki sharpening + kontrast
        blur = cv2.GaussianBlur(gray, (0, 0), 1.3)
        sharp = cv2.addWeighted(gray, 1.6, blur, -0.6, 0)
        sharp_bgr = cv2.cvtColor(sharp, cv2.COLOR_GRAY2BGR)
        out.append(sharp_bgr)
        # 3) Otsu (czasem ratuje cyfry)
        _, otsu = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        if np.mean(otsu) < 127:
            otsu = cv2.bitwise_not(otsu)
        out.append(cv2.cvtColor(otsu, cv2.COLOR_GRAY2BGR))
        # 4) Powiększanie małych wycinków
        if min(h, w) < 96:
            scale = min(max(1.0, 140 / max(h, 1), 380 / max(w, 1)), 2.6)
            if scale > 1.05:
                wyjscie = [
                    cv2.resize(x, (max(1, int(x.shape[1] * scale)), max(1, int(x.shape[0] * scale))), interpolation=cv2.INTER_CUBIC)
                    for x in out
                ]
        # 5) Normalizacja jasności/kontrastu
        normed = []
        for x in out:
            normed.append(cv2.convertScaleAbs(x, alpha=1.18, beta=10))
            normed.append(cv2.convertScaleAbs(x, alpha=1.05, beta=6))
        # Usunięcie duplikatów (ten sam kształt i suma kontrolna)
        uniq: list[np.ndarray] = []
        seen: set[tuple[int, int, int, int]] = set()
        for x in normed:
            hh, ww = x.shape[:2]
            key = (hh, ww, int(np.mean(x)), int(np.std(x)))
            if key in seen:
                continue
            seen.add(key)
            uniq.append(x)
        return uniq[:6]

    def _run_once(
        bgr: np.ndarray, detection_kwargs: dict[str, float | int] | None = None
    ) -> tuple[str, str]:
        crop_rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        crop_rgb = _normalize_for_craft(crop_rgb)
        dk = dict(detection_kwargs or {})
        try:
            prediction_groups = pipeline.recognize(
                [crop_rgb], detection_kwargs=dk, recognition_kwargs={}
            )
        except Exception:
            return "", ""
        if not prediction_groups or not prediction_groups[0]:
            return "", ""
        preds = prediction_groups[0]
        h, w = bgr.shape[:2]
        if width_px is not None and height_px is not None:
            h, w = height_px, width_px
        if h > w * 0.65:
            preds_sorted = sorted(preds, key=lambda p: (p[1][:, 1].mean(), p[1][:, 0].mean()))
        else:
            preds_sorted = sorted(preds, key=lambda p: p[1][:, 0].mean())
        text_parts = [t for t, _ in preds_sorted]
        raw = "".join(text_parts).upper().replace(" ", "").replace("-", "")
        return oczysc_tekst_tablicy(raw), raw

    najlepszy_oczyszczony, najlepszy_surowy, najlepsza_ocena = "", "", -1.0
    # ~4 warianty × 3 presety ≈ 12× recognize — kompromis czas vs. jakość (wcześniej do ~42×).
    image_variants = _variants(wycinek_bgr)[:4]
    for v in image_variants:
        for det_kw in _KERAS_DETECT_PRESETS:
            tekst_oczyszczony, raw = _run_once(v, detection_kwargs=det_kw)
            if not raw:
                continue
            sc = ocena_jakosci_tablicy(tekst_oczyszczony) + 0.25 * ocena_jakosci_tablicy(raw)
            sc += min(len(tekst_oczyszczony), 8) * 0.25
            if sc > najlepsza_ocena:
                najlepsza_ocena, najlepszy_oczyszczony, najlepszy_surowy = sc, tekst_oczyszczony, raw
    return najlepszy_oczyszczony, najlepszy_surowy
