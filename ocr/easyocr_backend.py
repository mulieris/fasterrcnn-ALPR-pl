"""OCR przez EasyOCR — ustawienia pod polskie tablice (krop z detektora)."""

from __future__ import annotations

import os

import cv2
import numpy as np

from .text_utils import oczysc_tekst_tablicy, ocena_jakosci_tablicy

_easyocr_reader = None
_easyocr_lang_key: str | None = None

_PLATE_ALLOWLIST = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
# Domyślnie EN+PL — lepsze dopasowanie liter przy pierwszym pobraniu wag PL
_DEFAULT_LANGS = "en,pl"


def _easyocr_lang_list() -> list[str]:
    raw = (os.environ.get("EASYOCR_LANG") or _DEFAULT_LANGS).strip()
    parts = [p.strip() for p in raw.replace("+", ",").split(",") if p.strip()]
    return parts or ["en", "pl"]


def _upscale_rgb(rgb: np.ndarray, min_h: int = 96, min_w: int = 300) -> np.ndarray:
    """Małe wycinki — wyższa rozdzielczość poprawia detekcję i rozpoznawanie."""
    h, w = rgb.shape[:2]
    scale = max(min_h / max(h, 1), min_w / max(w, 1), 1.0)
    scale = min(scale, 4.0)
    if scale <= 1.02:
        return rgb
    nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
    return cv2.resize(rgb, (nw, nh), interpolation=cv2.INTER_CUBIC)


def get_easyocr_reader():
    global _easyocr_reader, _easyocr_lang_key
    lang_key = ",".join(_easyocr_lang_list())
    if _easyocr_reader is None or _easyocr_lang_key != lang_key:
        import easyocr

        langs = _easyocr_lang_list()
        print(f"Uruchamiam EasyOCR (języki: {langs})... (pierwsze uruchomienie może pobrać modele)")
        try:
            _r = easyocr.Reader(langs, gpu=False, verbose=False)
        except Exception as e:
            print(f"EasyOCR {langs} nie wystartował ({e}) — fallback ['en'].")
            langs = ["en"]
            _r = easyocr.Reader(langs, gpu=False, verbose=False)
        _easyocr_reader = _r
        _easyocr_lang_key = lang_key
        print("EasyOCR gotowy!")
    return _easyocr_reader


def odczytaj_tablice_easyocr(
    wycinek_bgr: np.ndarray, width_px: int | None = None, height_px: int | None = None
) -> tuple[str, str]:
    reader = get_easyocr_reader()
    rgb = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2RGB)
    rgb = _upscale_rgb(rgb, min_h=112, min_w=320)
    blur0 = cv2.GaussianBlur(rgb, (0, 0), 1.1)
    rgb_sharp = cv2.addWeighted(rgb, 1.35, blur0, -0.35, 0)

    base_kw = dict(
        detail=1,
        paragraph=False,
        allowlist=_PLATE_ALLOWLIST,
        width_ths=0.92,
        height_ths=0.72,
        text_threshold=0.54,
        low_text=0.30,
        link_threshold=0.32,
        mag_ratio=1.4,
        min_size=5,
        contrast_ths=0.04,
        adjust_contrast=0.62,
    )

    def run_on(img_rgb, **base_over):
        kw = {**base_kw, **base_over}

        def odczyt(**extra):
            return reader.readtext(img_rgb, **{**kw, **extra})

        return [
            odczyt(decoder="beamsearch", beamWidth=12),
            odczyt(decoder="beamsearch", beamWidth=8, width_ths=0.98, text_threshold=0.48, mag_ratio=1.6),
            odczyt(decoder="greedy", text_threshold=0.42, low_text=0.25, link_threshold=0.28, mag_ratio=1.8),
            odczyt(decoder="beamsearch", beamWidth=10, text_threshold=0.5, low_text=0.28, mag_ratio=1.55),
            odczyt(decoder="beamsearch", beamWidth=14, width_ths=0.88, height_ths=0.68, text_threshold=0.58),
        ]

    attempts = run_on(rgb) + run_on(
        rgb_sharp,
        text_threshold=0.52,
        contrast_ths=0.03,
        adjust_contrast=0.55,
    )

    h0, w0 = wycinek_bgr.shape[:2]
    if width_px is not None and height_px is not None:
        h0, w0 = height_px, width_px

    def sort_key(item):
        bbox = item[0]
        xs = [p[0] for p in bbox]
        ys = [p[1] for p in bbox]
        cx, cy = sum(xs) / len(xs), sum(ys) / len(ys)
        if h0 > w0 * 0.65:
            return (cy, cx)
        return (cx, cy)

    najlepszy_surowy, najlepsza_ocena = "", -1.0
    for wyniks in attempts:
        if not wyniks:
            continue
        ordered = sorted(wyniks, key=sort_key)
        raw = "".join(t for _, t, _ in ordered).upper().replace(" ", "").replace("-", "")
        sc = ocena_jakosci_tablicy(raw)
        if sc > najlepsza_ocena:
            najlepsza_ocena, najlepszy_surowy = sc, raw

    if not najlepszy_surowy:
        return "", ""
    tekst_oczyszczony = oczysc_tekst_tablicy(najlepszy_surowy)
    return tekst_oczyszczony, najlepszy_surowy
