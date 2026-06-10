"""
Słownik prefiksów tablic (SLOWNIK_REGIONOW) + bonusy jakości dla OCR / ensemble.

Nie zastępuje modelu — kieruje postprocessing i ranking w stronę realnych kodów TERYT.
"""

from __future__ import annotations

import re
from functools import lru_cache

from plate_regions import SLOWNIK_REGIONOW


@lru_cache(maxsize=1)
def prefiksy_tablic() -> frozenset[str]:
    """Wszystkie 2–3 literowe (i dłuższe alfabetyczne) klucze SLOWNIK_REGIONOW — prefiksy tablic."""
    s: set[str] = set()
    for k in SLOWNIK_REGIONOW:
        if len(k) < 2:
            continue
        if k.isalpha() and k.isupper():
            s.add(k)
    return frozenset(s)


def bonus_leksykonu(text: str) -> float:
    """
    Dodatkowy „szacunek” gdy tekst zaczyna się jak znany powiat / W‑dyplomacja.
    Sumuje się z ocena_dopasowania_tablicy (np. w ocena_jakosci_tablicy).
    """
    t = (text or "").upper().replace(" ", "").replace("-", "")
    if not t:
        return 0.0
    prefs = prefiksy_tablic()
    bonus = 0.0
    if re.match(r"^W[0-9]{5,7}$", t):
        bonus += 28.0
    elif re.match(r"^W[0-9A-Z]{5,7}$", t):
        bonus += 20.0
    for L in (3, 2):
        if len(t) >= L + 2 and t[:L] in prefs:
            bonus += 18.0 + float(L)
            break
    return bonus


def kandydaci_z_prefiksem(compact: str) -> list[str]:
    """
    Oryginał + warianty z jedną zamianą znaku w prefiksie 2 lub 3 znakowym,
    jeśli prefiks wpada w prefiksy_tablic() (typowe pomyłki OCR: O→D, M→N).
    """
    compact = (compact or "").upper().replace(" ", "").replace("-", "")
    if len(compact) < 4:
        return [compact] if compact else []
    out: list[str] = []
    seen: set[str] = set()
    prefs = prefiksy_tablic()

    def push(x: str) -> None:
        x = x[:9]
        if x and x not in seen:
            seen.add(x)
            out.append(x)

    push(compact)
    for L in (2, 3):
        if len(compact) < L + 2:
            continue
        pref, tail = compact[:L], compact[L:]
        if pref in prefs:
            continue
        for i in range(L):
            for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789":
                if c == pref[i]:
                    continue
                alt = pref[:i] + c + pref[i + 1 :]
                if alt in prefs:
                    push(alt + tail)
    return out
