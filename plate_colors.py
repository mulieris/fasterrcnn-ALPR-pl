from __future__ import annotations

import re

import cv2
import numpy as np


PLATE_BACKGROUND_COLOR_DICT = {
    "standardowa_biala": {
        "opis": "Białe tło (najczęstsze tablice)",
        "h": None,
        "s": (0, 70),
        "v": (170, 255),
    },
    "elektryczna_zielona": {
        "opis": "Zielone tło (EV / wodór)",
        "h": (35, 85),
        "s": (60, 255),
        "v": (60, 255),
    },
    "zabytkowa_zolta": {
        "opis": "Żółte tło (tablice zabytkowe)",
        "h": (15, 40),
        "s": (60, 255),
        "v": (80, 255),
    },
    "służbowa_niebieska": {
        "opis": "Niebieskie tło (tablice służbowe / dyplomatyczne)",
        "h": (90, 135),
        "s": (50, 255),
        "v": (50, 255),
    },
    "wojskowa_czarna": {
        "opis": "Ciemne/czarne tło (wojskowe / specjalne)",
        "h": None,
        "s": (0, 80),
        "v": (0, 70),
    },
    "policyjna": {  # dodane – prawie zawsze białe tło, ale dla czytelności
        "opis": "Policyjne (HP…)",
        "h": None,
        "s": (0, 70),
        "v": (170, 255),
    },
}


# Typ tablicy tymczasowej ustalamy wyłącznie po kolorze ZNAKÓW (czerwone), nie po tle.
PLATE_TEXT_COLOR_DICT = {
    "czerwone_znaki": {
        "opis": "Czerwone znaki (tymczasowe tablice – decyduje kolor symboli)",
        "h_ranges": [(0, 25), (152, 180)],  # szerszy zakres odcieni czerwieni
        "s": (45, 255),
        "v": (35, 255),
    },
    "czarne_znaki": {
        "opis": "Czarne znaki (standard)",
        "h_ranges": None,
        "s": (0, 80),
        "v": (0, 100),
    },
    "biale_znaki": {
        "opis": "Białe znaki (policyjne, wojskowe, zabytkowe indywidualne)",
        "h_ranges": None,
        "s": (0, 60),
        "v": (180, 255),
    },
}


def _redness_excess_bgr(bgr: np.ndarray) -> np.ndarray:
    """
    Mapa „czerwoności” z BGR: R > max(G,B) — dobrze wybija napisy tymczasowe
    (czerwień na białym), bez dosłownej konwersji do szarości.
    Zwraca float 0..1 po normalizacji percentyla.
    """
    b, g, r = cv2.split(bgr.astype(np.float32))
    excess = r - np.maximum(g, b)
    excess = np.maximum(excess, 0.0)
    flat = excess.ravel()
    if flat.size == 0:
        return excess
    p90 = float(np.percentile(flat, 90))
    if p90 < 4.0:
        p90 = max(float(np.max(flat)), 1.0)
    return np.clip(excess / (p90 + 1e-6), 0.0, 1.0)


def _redness_lab_a(lab: np.ndarray) -> np.ndarray:
    """
    LAB: kanał a (oś zielony–czerwony). Wartości > 128 → odcień czerwieni.
    Zwraca 0..1 im bardziej „czerwone”.
    """
    a = lab[:, :, 1].astype(np.float32)
    t = (a - 128.0) / 35.0
    return np.clip(t, 0.0, 1.0)


def _mask_hsv(hsv: np.ndarray, h_range, s_range, v_range):
    mask = np.ones(hsv.shape[:2], dtype=bool)
    if h_range is not None:
        if isinstance(h_range, tuple):
            low_h, high_h = h_range
            mask &= (hsv[:,:,0] >= low_h) & (hsv[:,:,0] <= high_h)
        elif isinstance(h_range, list):  # dla czerwonego – wiele zakresów
            mask_h = np.zeros(hsv.shape[:2], dtype=bool)
            for low, high in h_range:
                mask_h |= (hsv[:,:,0] >= low) & (hsv[:,:,0] <= high)
            mask &= mask_h
    low_s, high_s = s_range
    mask &= (hsv[:,:,1] >= low_s) & (hsv[:,:,1] <= high_s)
    low_v, high_v = v_range
    mask &= (hsv[:,:,2] >= low_v) & (hsv[:,:,2] <= high_v)
    return mask.astype(np.float32)


def _blue_plate_stats(hsv: np.ndarray) -> tuple[float, float]:
    """
    Szacuje udział niebieskiego z pominięciem lewego paska UE.
    Zwraca:
    - frac_right: udział niebieskiego w prawej części tablicy (bez eurobandu)
    - col_cov: odsetek kolumn z istotną obecnością niebieskiego
    """
    h, w = hsv.shape[:2]
    blue = _mask_hsv(hsv, (90, 135), (48, 255), (52, 255)) > 0.5
    # Pomijamy lewy pasek UE (ok. 10–12% szerokości)
    x0 = int(0.16 * w)
    roi = blue[:, x0:] if x0 < w - 1 else blue
    frac_right = float(np.mean(roi)) if roi.size else float(np.mean(blue))
    if roi.size == 0:
        return frac_right, 0.0
    col_blue_frac = np.mean(roi, axis=0)
    # Kolumna uznana jako niebieska, gdy >=18% jej pikseli jest niebieskich
    col_cov = float(np.mean(col_blue_frac > 0.18))
    return frac_right, col_cov


def classify_background_color(wycinek_bgr: np.ndarray) -> tuple:
    """
    Tło oceniamy na pikselach, które faktycznie pochodzą z pola tablicy — nie z nadruku.

    Heurystyka „gray > 120” działa dla białej tablicy z ciemnymi znakami, ale psuje
    niebieskie tablice dyplomatyczne/służbowe z białymi znakami: wtedy jasne piksele
    to litery, a nie tło — w efekcie wygrywało „białe tło” i fałszywie „czerwone znaki”.
    """
    hsv = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2HSV)
    gray = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2GRAY)
    h, w = gray.shape
    total = float(h * w)

    # Jasne, mało nasycone — typowe tło tablicy „białej”
    white_like = (hsv[:, :, 1] < 55) & (hsv[:, :, 2] > 128)
    frac_white_like = float(np.mean(white_like))

    # Wyraźnie nasycone tło (niebieski, zielony, żółty, czarny ma osobne reguły)
    colored_surface = (
        (hsv[:, :, 1] > 38)
        & (hsv[:, :, 2] > 42)
        & (hsv[:, :, 2] < 252)
    )

    if frac_white_like > 0.42:
        mask_bg = gray > 115
        if np.sum(mask_bg) < 0.03 * total:
            mask_bg = gray > 95
    else:
        mask_bg = colored_surface
        if np.sum(mask_bg) < 0.05 * total:
            mask_bg = (gray > 32) & (gray < 235)
        if np.sum(mask_bg) < 0.03 * total:
            mask_bg = np.ones_like(gray, dtype=bool)

    najlepszy_klucz, najlepszy_opis, najlepsza_ocena = "nieznane_tlo", "Nie rozpoznano tła", 0.0

    for key, spec in PLATE_BACKGROUND_COLOR_DICT.items():
        mask_color = _mask_hsv(hsv, spec.get("h"), spec["s"], spec["v"])
        sel = mask_bg > 0
        if not np.any(sel):
            continue
        ocena = float(np.mean(mask_color[sel] > 0.5))
        if ocena > najlepsza_ocena:
            najlepszy_klucz, najlepszy_opis, najlepsza_ocena = key, spec["opis"], ocena

    frac_blue_right, blue_col_cov = _blue_plate_stats(hsv)
    blue_mask = _mask_hsv(hsv, (90, 135), (48, 255), (52, 255)) > 0.5
    if frac_blue_right > 0.18 and blue_col_cov > 0.40:
        hues = hsv[:, :, 0][blue_mask]
        mean_h = float(np.mean(hues)) if hues.size else 0.0
        if 88 <= mean_h <= 136 and najlepszy_klucz != "elektryczna_zielona":
            spec = PLATE_BACKGROUND_COLOR_DICT["służbowa_niebieska"]
            najlepszy_klucz, najlepszy_opis = "służbowa_niebieska", spec["opis"]
            najlepsza_ocena = max(najlepsza_ocena, frac_blue_right, 0.55)

    return najlepszy_klucz, najlepszy_opis, najlepsza_ocena


def classify_text_color(wycinek_bgr: np.ndarray) -> tuple:
    hsv = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2HSV)
    lab = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2LAB)
    gray = cv2.cvtColor(wycinek_bgr, cv2.COLOR_BGR2GRAY)

    frac_blue, blue_col_cov = _blue_plate_stats(hsv)
    blue_like_plate = frac_blue > 0.16 and blue_col_cov > 0.38

    # Ciemniejsze piksele (biała tablica + czarny / czerwony nadruk)
    mask_chars = gray < 135
    mask_not_white = (gray < 220) & (hsv[:, :, 1] > 28)
    # Jasne znaki na kolorowym tle (np. biały druk na niebieskiej tablicy dyplomatycznej)
    mask_bright_text = (gray > 122) & (hsv[:, :, 2] > 105)

    if blue_like_plate and np.sum(mask_bright_text) >= 40:
        mask_chars = mask_bright_text

    if np.sum(mask_chars) < 50 and np.sum(mask_not_white) < 50:
        return "nieznany_tekst", "Za mało pikseli znaków", 0.0


    # Czerwone – punktacja na ciemnych pikselach i osobno na nie-białych (żeby łapać jasną czerwień)
    red_spec = PLATE_TEXT_COLOR_DICT["czerwone_znaki"]
    mask_red = np.zeros(hsv.shape[:2], dtype=bool)
    for h_range in red_spec["h_ranges"]:
        mask_red |= _mask_hsv(hsv, h_range, red_spec["s"], red_spec["v"]) > 0.5
    red_on_dark = np.mean(mask_red[mask_chars]) if np.any(mask_chars) else 0.0
    red_on_not_white = np.mean(mask_red[mask_not_white]) if np.any(mask_not_white) else 0.0
    red_score_hsv = max(red_on_dark, red_on_not_white)

    # Dodatkowe kanały (promotor: „nie dosłownie szarość” — L z LAB + oś czerwieni, nadmiar R w BGR)
    red_ex = _redness_excess_bgr(wycinek_bgr)
    red_a = _redness_lab_a(lab)
    b_ex_dark = float(np.mean(red_ex[mask_chars])) if np.any(mask_chars) else 0.0
    b_ex_nw = float(np.mean(red_ex[mask_not_white])) if np.any(mask_not_white) else 0.0
    lab_dark = float(np.mean(red_a[mask_chars])) if np.any(mask_chars) else 0.0
    lab_nw = float(np.mean(red_a[mask_not_white])) if np.any(mask_not_white) else 0.0
    red_score_bgr = max(b_ex_dark, b_ex_nw)
    red_score_lab = max(lab_dark, lab_nw)
    # Bierzemy max z trzech metod — wystarczy jedna „widzi” czerwień przy trudnym świetle
    red_score = max(red_score_hsv, red_score_bgr * 0.95, red_score_lab * 0.9)
    if blue_like_plate:
        # Czerwony nadruk występuje na białym tle tymczasowym — nie na niebieskiej tablicy
        red_score *= 0.33

    # Czarne
    black_spec = PLATE_TEXT_COLOR_DICT["czarne_znaki"]
    black_mask = _mask_hsv(hsv, black_spec["h_ranges"], black_spec["s"], black_spec["v"])
    black_score = np.mean(black_mask[mask_chars > 0] > 0)
    if blue_like_plate and np.any(mask_bright_text):
        white_spec = PLATE_TEXT_COLOR_DICT["biale_znaki"]
        white_mask_bt = _mask_hsv(hsv, white_spec["h_ranges"], white_spec["s"], white_spec["v"])
        white_on_bright = float(np.mean(white_mask_bt[mask_bright_text] > 0))
        black_score *= 0.45
        # Dopisz do white_score później przez max z dwóch próbek
        extra_white = white_on_bright
    else:
        extra_white = 0.0

    # Czerwony tusz tymczasowy bywa klasyfikowany jako „czarny” w HSV (niski V).
    # Prawdziwy czarny druk ma zwykle niską saturację; przy wysokiej S + sensownym sygnale
    # czerwieni zaniżamy black_score, żeby wygrało czerwone_znaki.
    if np.any(mask_chars):
        mean_s_chars = float(np.mean(hsv[:, :, 1][mask_chars]))
        if mean_s_chars > 50 and red_score >= black_score * 0.67:
            sat_penalty = max(0.32, 1.0 - (mean_s_chars - 50) / 92.0)
            black_score *= sat_penalty

    # Białe
    white_spec = PLATE_TEXT_COLOR_DICT["biale_znaki"]
    white_mask = _mask_hsv(hsv, white_spec["h_ranges"], white_spec["s"], white_spec["v"])
    white_score = float(np.mean(white_mask[mask_chars > 0] > 0))
    if extra_white > 0:
        white_score = max(white_score, extra_white * 1.05)

    kandydaci = [
        ("czerwone_znaki", red_spec["opis"], red_score),
        ("czarne_znaki", black_spec["opis"], black_score),
        ("biale_znaki", white_spec["opis"], white_score),
    ]
    najlepszy = max(kandydaci, key=lambda x: x[2])
    return najlepszy[0], najlepszy[1], najlepszy[2]


def wnioskuj_typ_tablicy_z_koloru(
    wycinek_bgr: np.ndarray,
    plate_text: str = None,
    width_px: int = None,
    height_px: int = None,
    surowy_ocr: str = None,
) -> dict:
    bg_key, bg_desc, bg_conf = classify_background_color(wycinek_bgr)
    tx_key, tx_desc, tx_conf = classify_text_color(wycinek_bgr)

    suggested = "nieokreślony"
    extra_info = []
    is_diplomatic_cd = False

    # Policyjne – priorytet jeśli jest tekst
    is_police = False
    if plate_text and plate_text.upper().startswith("HP"):
        is_police = True
        suggested = "policyjna"
        extra_info.append("Policja (HP…)")

    # Dyplomatyczna (naklejka CD) – białe tło, ale rozpoznany znak CD (w surowym tekście OCR)
    text_for_cd = (surowy_ocr or plate_text or "").upper().replace(" ", "")
    if not is_police and "CD" in text_for_cd:
        is_diplomatic_cd = True
        suggested = "dyplomatyczna (CD)"
        extra_info.append("Corps Diplomatique")

    plate_compact = (plate_text or "").upper().replace(" ", "").replace("-", "")
    is_w_diplomatic_series = bool(
        re.match(r"^W[0-9]{5,6}([A-Z])?$", plate_compact)
    )

    # Motocykl / motorower – na podstawie proporcji (jeśli podano wymiary; nie dla CD)
    shape_type = None
    if not is_diplomatic_cd and width_px and height_px:
        aspect = width_px / height_px if height_px > 0 else 999
        area_px = width_px * height_px

        if aspect < 1.6 and height_px > width_px * 0.6:
            if area_px < 40000:           # bardzo mała
                shape_type = "motorowerowa (140×114 mm)"
                suggested = "motorower"
            else:
                shape_type = "motocyklowa (190×150 mm)"
                suggested = "motocykl / quad"

    # Standardowe przypadki kolorystyczne (nie nadpisuj policyjnej ani CD)
    if not is_police and not is_diplomatic_cd:
        if bg_key == "elektryczna_zielona":
            suggested = "elektryczna / wodorowa"
        elif bg_key == "zabytkowa_zolta":
            suggested = "zabytkowa"
        elif bg_key == "służbowa_niebieska":
            # Dyplomatyczna tylko gdy mamy spójne sygnały (nie samo „niebieskie coś”).
            white_ok = (tx_key == "biale_znaki" and tx_conf > 0.18)
            blue_ok = bg_conf > 0.40
            if is_w_diplomatic_series or (white_ok and blue_ok):
                suggested = "dyplomatyczna (niebieska tablica CD — białe znaki)"
                extra_info.append("typowa tablica Korpus Dyplomatyczny")
            else:
                suggested = "służbowa / dyplomatyczna (niebieskie tło)"
        elif bg_key == "wojskowa_czarna":
            suggested = "wojskowa / specjalna"
        elif bg_key == "standardowa_biala":
            # Tymczasowa = rozpoznajemy po kolorze ZNAKÓW (czerwone), nie po tle tablicy
            # Próg nieco niższy + tx_conf już łączy HSV z LAB/BGR „czerwonością”
            if tx_key == "czerwone_znaki" and tx_conf > 0.10:
                suggested = "tymczasowa (czerwone znaki)"
            elif plate_text and plate_text.upper().startswith("WW"):
                suggested = "wojskowa (WW…)"
            else:
                suggested = "standardowa / indywidualna"

    wynik = {
        "background_key": bg_key,
        "background_desc": bg_desc,
        "background_conf": round(bg_conf, 3),
        "text_key": tx_key,
        "text_desc": tx_desc,
        "text_conf": round(tx_conf, 3),
        "suggested_type": suggested,
    }

    if extra_info:
        wynik["extra_info"] = "; ".join(extra_info)
    if shape_type:
        wynik["shape_type"] = shape_type
    if is_police:
        wynik["is_police"] = True

    return wynik