"""OCR przez Tesseract (pytesseract + binarka systemowa)."""

from __future__ import annotations

import os
import re
import shutil
import subprocess

import cv2
import numpy as np

from .text_utils import oczysc_tekst_tablicy, ocena_jakosci_tablicy

_tesseract_lang_cache: list[str] | None = None


def _tesseract_language_options() -> list[str]:
    """
    Kolejność języków: TESSERACT_LANG (env) albo pol+eng gdy jest tessdata/pol, na końcu eng.
    Wywołaj po ensure_tesseract_cmd() (wymagany skonfigurowany pytesseract).
    """
    global _tesseract_lang_cache
    if _tesseract_lang_cache is not None:
        return _tesseract_lang_cache
    env = (os.environ.get("TESSERACT_LANG") or "").strip()
    if env:
        _tesseract_lang_cache = [env]
        return _tesseract_lang_cache
    import pytesseract

    langs: set[str] = set()
    try:
        langs = set(pytesseract.get_languages(config=""))
    except Exception:
        langs = set()
    opts: list[str] = []
    if "pol" in langs:
        opts.append("pol+eng" if "eng" in langs else "pol")
    opts.append("eng")
    seen: set[str] = set()
    out: list[str] = []
    for x in opts:
        if x not in seen:
            seen.add(x)
            out.append(x)
    _tesseract_lang_cache = out or ["eng"]
    return _tesseract_lang_cache


def tesseract_cmd_kandydaci() -> list[str]:
    """Typowe lokalizacje + „brew --prefix tesseract”."""
    out: list[str] = []
    env_cmd = (os.environ.get("TESSERACT_CMD") or "").strip()
    if env_cmd:
        out.append(env_cmd)
    w = shutil.which("tesseract")
    if w:
        out.append(w)
    brew = shutil.which("brew")
    if brew:
        try:
            r = subprocess.run(
                [brew, "--prefix", "tesseract"],
                capture_output=True,
                text=True,
                timeout=4,
                check=False,
            )
            if r.returncode == 0 and r.stdout.strip():
                prefix = r.stdout.strip()
                out.append(os.path.join(prefix, "bin", "tesseract"))
        except (OSError, subprocess.TimeoutExpired):
            pass
    out.extend(
        [
            "/opt/homebrew/bin/tesseract",
            "/opt/homebrew/opt/tesseract/bin/tesseract",
            "/usr/local/bin/tesseract",
            "/usr/local/opt/tesseract/bin/tesseract",
            "/opt/local/bin/tesseract",
        ]
    )
    return out


def ensure_tesseract_cmd() -> None:
    import pytesseract

    def _ok(path: str) -> bool:
        return bool(path) and os.path.isfile(path) and os.access(path, os.X_OK)

    seen: set[str] = set()
    for c in tesseract_cmd_kandydaci():
        if not c or c in seen:
            continue
        seen.add(c)
        if _ok(c):
            pytesseract.pytesseract.tesseract_cmd = c
            return
    raise RuntimeError(
        "Brak programu Tesseract (nie tylko pakietu pip — pytesseract to tylko most do programu).\n\n"
        "macOS (Terminal):\n"
        "  brew install tesseract\n\n"
        "Uruchamiaj GUI z tego samego Terminala po „source .venv_new/bin/activate”, "
        "albo wymuś ścieżkę (Apple Silicon często):\n"
        "  export TESSERACT_CMD=/opt/homebrew/bin/tesseract\n"
        "  python gui.py\n\n"
        "Sprawdź:  /opt/homebrew/bin/tesseract --version"
    )


def _tesseract_mean_confidence(data) -> float:
    confs: list[int] = []
    for i in range(len(data.get("text", []))):
        t = (data["text"][i] or "").strip()
        if not t:
            continue
        try:
            c = int(float(data["conf"][i]))
        except (ValueError, TypeError):
            continue
        if c >= 0:
            confs.append(c)
    return sum(confs) / len(confs) if confs else -1.0


def preprocess_tesseract_variants(wycinek_bgr: np.ndarray) -> list[tuple[str, np.ndarray]]:
    """Warianty obrazu 2D dla Tesseract — mocniejszy upsampling + ostre Otsu / morfologia."""
    gray = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape[:2]
    gray = cv2.bilateralFilter(gray, d=5, sigmaColor=55, sigmaSpace=55)
    min_h, min_w = 120, 360
    scale = max(min_h / max(h, 1), min_w / max(w, 1), 1.0)
    scale = min(scale, 4.2)
    if scale > 1.02:
        gray = cv2.resize(
            gray,
            (max(1, int(w * scale)), max(1, int(h * scale))),
            interpolation=cv2.INTER_CUBIC,
        )
    clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
    g2 = clahe.apply(gray)
    blur = cv2.GaussianBlur(g2, (3, 3), 0)
    _, otsu = cv2.threshold(blur, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if np.mean(otsu) < 127:
        otsu = cv2.bitwise_not(otsu)
    adapt = cv2.adaptiveThreshold(
        g2, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 41, 11
    )
    if np.mean(adapt) < 127:
        adapt = cv2.bitwise_not(adapt)
    sharp = cv2.addWeighted(g2, 1.4, cv2.GaussianBlur(g2, (0, 0), 2.0), -0.4, 0)
    _, otsu_sharp = cv2.threshold(sharp, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    if np.mean(otsu_sharp) < 127:
        otsu_sharp = cv2.bitwise_not(otsu_sharp)
    k2 = cv2.getStructuringElement(cv2.MORPH_RECT, (2, 2))
    otsu_close = cv2.morphologyEx(otsu, cv2.MORPH_CLOSE, k2)
    # Morfologia black-hat + gradient — pod cienkie kreski cyfr/znaków
    rect = cv2.getStructuringElement(cv2.MORPH_RECT, (9, 3))
    blackhat = cv2.morphologyEx(g2, cv2.MORPH_BLACKHAT, rect)
    grad = cv2.Sobel(blackhat, cv2.CV_32F, 1, 0, ksize=3)
    grad = np.absolute(grad)
    if np.max(grad) > 0:
        grad = (255 * grad / np.max(grad)).astype(np.uint8)
    else:
        grad = grad.astype(np.uint8)
    grad = cv2.GaussianBlur(grad, (3, 3), 0)
    _, grad_bin = cv2.threshold(grad, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    grad_close = cv2.morphologyEx(grad_bin, cv2.MORPH_CLOSE, k2)
    inv = cv2.bitwise_not(g2)
    return [
        ("adapt", adapt),
        ("otsu", otsu),
        ("clahe", g2),
        ("sharp_otsu", otsu_sharp),
        ("otsu_close", otsu_close),
        ("grad_bin", grad_bin),
        ("grad_close", grad_close),
        ("inverted_clahe", inv),
    ]


def _dict_to_sorted_plate_text(data, tall: bool) -> tuple[str, float]:
    items = []
    n = len(data.get("text", []))
    for i in range(n):
        t = (data["text"][i] or "").strip()
        if not t:
            continue
        try:
            conf = int(float(data["conf"][i]))
        except (ValueError, TypeError):
            conf = -1
        if conf < 0:
            continue
        top, left = int(data["top"][i]), int(data["left"][i])
        items.append((top, left, t))
    if not items:
        return "", -1.0
    if tall:
        items.sort(key=lambda x: (x[0], x[1]))
    else:
        items.sort(key=lambda x: (x[1], x[0]))
    raw = "".join(x[2] for x in items).upper().replace(" ", "").replace("-", "")
    ocena = _tesseract_mean_confidence(data)
    return raw, ocena


def odczytaj_tablice_tesseract(
    wycinek_bgr: np.ndarray, width_px: int | None = None, height_px: int | None = None
) -> tuple[str, str]:
    import pytesseract

    ensure_tesseract_cmd()
    h, w = wycinek_bgr.shape[:2]
    if width_px is not None and height_px is not None:
        h, w = height_px, width_px
    tall = h > w * 0.65
    lang_options = _tesseract_language_options()
    whitelist = "tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"

    if tall:
        psm_order = ("7", "6", "11", "13", "12", "3", "8")
    else:
        psm_order = ("7", "8", "13", "6", "12", "3", "4", "11")

    najlepszy_surowy, najlepsza_ocena = "", -1.0
    variants = preprocess_tesseract_variants(wycinek_bgr)
    _empty_data = {"text": [], "conf": [], "top": [], "left": []}

    def score_candidate(raw: str, data) -> float:
        if not raw:
            return -1e9
        tekst_oczyszczony = oczysc_tekst_tablicy(raw)
        ocena = _tesseract_mean_confidence(data)
        bonus = 0.0
        if re.match(r"^W[0-9A-Z]{5,7}$", tekst_oczyszczony):
            bonus = 6.0
        elif re.match(r"^[A-Z]{2,3}[0-9A-Z]{2,6}$", tekst_oczyszczony):
            bonus = 4.0
        fmt = ocena_jakosci_tablicy(tekst_oczyszczony) / 48.0
        short_penalty = 0.0
        if len(tekst_oczyszczony) <= 3:
            short_penalty = 8.0
        elif len(tekst_oczyszczony) == 4:
            short_penalty = 3.0
        return float(ocena + bonus + fmt - short_penalty)

    def run_ocr(img2d, psm: str, lang: str, oem: str) -> dict:
        cfg = f"--oem {oem} --psm {psm} -c {whitelist}"
        try:
            return pytesseract.image_to_data(
                img2d, lang=lang, config=cfg, output_type=pytesseract.Output.DICT
            )
        except Exception:
            return dict(_empty_data)

    def sweep_variants(variant_list: list[tuple[str, np.ndarray]], oem: str) -> None:
        nonlocal najlepszy_surowy, najlepsza_ocena
        for _name, img2d in variant_list:
            for lng in lang_options:
                for psm in psm_order:
                    data = run_ocr(img2d, psm, lng, oem)
                    raw, _conf = _dict_to_sorted_plate_text(data, tall=tall)
                    adj = score_candidate(raw, data)
                    if adj > najlepsza_ocena:
                        najlepsza_ocena = adj
                        najlepszy_surowy = raw

    # Główny przebieg: OEM 3 (LSTM), wszystkie warianty obrazu i języki
    sweep_variants(variants, "3")

    # Słaby wynik: drugi przebieg starszego silnika OCR (OEM 1), tylko kilka najpewniejszych wariantów
    weak = (not najlepszy_surowy) or (len(oczysc_tekst_tablicy(najlepszy_surowy)) < 5)
    if weak:
        priority = {"clahe", "otsu", "adapt", "sharp_otsu"}
        subset = [(n, im) for n, im in variants if n in priority][:4]
        if subset:
            sweep_variants(subset, "1")

    if not najlepszy_surowy:
        return "", ""
    return oczysc_tekst_tablicy(najlepszy_surowy), najlepszy_surowy
