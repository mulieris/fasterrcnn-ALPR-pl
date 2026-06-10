"""Czyszczenie i normalizacja tekstu tablicy po OCR."""

from __future__ import annotations

import re

_TO_DIGIT = str.maketrans(
    {
        "O": "0",
        "Q": "0",
        "D": "0",
        "I": "1",
        "L": "1",
        "Z": "2",
        "S": "5",
        "B": "8",
        "A": "4",
        "G": "6",
        "T": "7",
    }
)
_TO_LETTER = str.maketrans(
    {
        "0": "O",
        "1": "I",
        "2": "Z",
        "4": "A",
        "5": "S",
        "6": "G",
        "7": "T",
        "8": "B",
    }
)


def _compact(s: str) -> str:
    return (s or "").upper().replace(" ", "").replace("-", "")


def ocena_dopasowania_tablicy(text: str) -> float:
    """
    Heurystyka: „jak bardzo” string wygląda jak polski numer rejestracyjny.
    """
    t = _compact(text)
    if not t:
        return -1.0
    if re.match(r"^W[0-9]{5,7}$", t):
        return 300.0 + len(t)
    if re.match(r"^[A-Z]{2,3}[0-9A-Z]{2,6}$", t):
        score = 250.0 + len(t)
        tail = t[2:] if len(t) >= 2 else ""
        if any(c.isdigit() for c in tail):
            score += 10.0
        if len(t) > 9:
            score -= 20.0
        return score
    if re.match(r"^[A-Z]{1,3}", t) and any(c.isdigit() for c in t):
        return 130.0 + len(t)
    return float(min(len(t), 9))


def ocena_jakosci_tablicy(text: str) -> float:
    """Suma wyniku ocena_dopasowania_tablicy i bonusu leksykonu prefiksów (SLOWNIK_REGIONOW)."""
    from .plate_lexicon import bonus_leksykonu

    return ocena_dopasowania_tablicy(text) + bonus_leksykonu(text)


def _normalize_token(tok: str, prefix_len: int) -> str:
    if not tok or prefix_len < 1 or prefix_len > 3 or len(tok) < prefix_len + 2:
        return ""
    pre = "".join(ch.translate(_TO_LETTER) if ch.isdigit() else ch for ch in tok[:prefix_len])
    tail = tok[prefix_len:]
    # Ogon zwykle jest alfanumeryczny, ale cyfry dominują – popraw najczęstsze pomyłki OCR.
    tail_norm = "".join(ch.translate(_TO_DIGIT) if ch.isalpha() else ch for ch in tail)
    cand = pre + tail_norm
    return re.sub(r"[^A-Z0-9]", "", cand)


def oczysc_tekst_tablicy(raw: str) -> str:
    """Usuwa zakłócenia OCR i dopasowuje wynik do najbliższego formatu tablicy."""
    s = _compact(raw)
    if not s:
        return s

    # Usuń prefiks kraju i oczywiste zakłócenia tekstowe.
    if s.startswith("PL") and len(s) > 2:
        s = s[2:]
    s = re.sub(r"[^A-Z0-9]", "", s)
    s = re.sub(
        r"(POLSKA|POLAND|EUR[O]?PA|EUROPE|BMW|AUDI|VW|VOLVO|OPEL|SKODA|TOYOTA|"
        r"NISSAN|MAZDA|FORD|PEUGEOT|CITROEN|RENAULT|HYUNDAI|KIA|TESLA|SEAT)",
        "",
        s,
        flags=re.I,
    )
    if not s:
        return ""

    # Kandydujące tokeny (ciągi alfanumeryczne), plus okna przesuwne.
    tokens = re.findall(r"[A-Z0-9]{4,12}", s) or [s]
    for tok in list(tokens):
        if len(tok) > 9:
            for i in range(0, len(tok) - 8):
                tokens.append(tok[i : i + 9])
        if len(tok) > 8:
            for i in range(0, len(tok) - 7):
                tokens.append(tok[i : i + 8])
    # Usunięcie duplikatów przy zachowaniu kolejności
    seen = set()
    uniq = []
    for t in tokens:
        if t in seen:
            continue
        seen.add(t)
        uniq.append(t)

    best = ""
    best_score = -1.0
    for tok in uniq:
        # Dyplomacja: W + cyfry
        w_cand = "W" + tok[1:].translate(_TO_DIGIT) if tok.startswith("W") and len(tok) >= 6 else ""
        if w_cand and re.match(r"^W[0-9]{5,7}$", w_cand):
            sc = ocena_jakosci_tablicy(w_cand) + 12.0
            if sc > best_score:
                best_score, best = sc, w_cand

        # Standard: prefiks 2–3 litery.
        for p in (2, 3, 1):
            cand = _normalize_token(tok, p)
            if not cand:
                continue
            # Odetnij za długie śmieci do sensownych zakresów.
            cand = cand[:9]
            sc = ocena_jakosci_tablicy(cand)
            if sc > best_score:
                best_score, best = sc, cand

    if not best:
        best = s[:9]

    # Końcowe przycięcie do standardowej długości.
    if len(best) > 9:
        best = best[:9]

    # Jedna poprawka prefiksu pod SLOWNIK_REGIONOW (OCR myli 1 literę w powiecie).
    from .plate_lexicon import kandydaci_z_prefiksem

    best_q = ocena_jakosci_tablicy(best)
    for cand in kandydaci_z_prefiksem(best):
        q = ocena_jakosci_tablicy(cand)
        if q > best_q:
            best_q, best = q, cand
    return best


def _tokenize_plate_words(s: str) -> list[str]:
    """Rozbija napis na „słowa” (ciągi alfanumeryczne), ignorując spacje, myślniki itd."""
    return re.findall(r"[A-Z0-9]+", (s or "").upper())


def _normalize_cer(s: str) -> str:
    """Jak w eval_ocr: wielkie litery, bez spacji i myślników — spójne CER w GUI i ewaluacji."""
    if not s:
        return ""
    return s.upper().replace(" ", "").replace("-", "").strip()


def _levenshtein_chars(a: str, b: str) -> int:
    if not a:
        return len(b)
    if not b:
        return len(a)
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + cost)
    return dp[n][m]


def _levenshtein_words(a: list[str], b: list[str]) -> int:
    n, m = len(a), len(b)
    dp = [[0] * (m + 1) for _ in range(n + 1)]
    for i in range(n + 1):
        dp[i][0] = i
    for j in range(m + 1):
        dp[0][j] = j
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            cost = 0 if a[i - 1] == b[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,
                dp[i][j - 1] + 1,
                dp[i - 1][j - 1] + cost,
            )
    return dp[n][m]


def wspolczynnik_bledu_slow(wzorzec: str, hipoteza: str) -> dict:
    """
    WER (Word Error Rate) na liście tokenów alfanumerycznych.
    Mianownik: liczba tokenów we wzorcu. Jeśli wzorzec pusty — invalid.
    """
    ref_t = _tokenize_plate_words(wzorzec)
    hyp_t = _tokenize_plate_words(hipoteza)
    if not ref_t:
        return {
            "poprawne": False,
            "wer": None,
            "liczba_edycji": 0,
            "liczba_slow_wzorca": 0,
            "tokeny_wzorca": ref_t,
            "tokeny_hipotezy": hyp_t,
        }
    edits = _levenshtein_words(ref_t, hyp_t)
    n = len(ref_t)
    wer = edits / n if n else 0.0
    return {
        "poprawne": True,
        "wer": min(1.0, float(wer)),
        "liczba_edycji": edits,
        "liczba_slow_wzorca": n,
        "tokeny_wzorca": ref_t,
        "tokeny_hipotezy": hyp_t,
    }


def wspolczynnik_bledu_znakow(wzorzec: str, hipoteza: str) -> dict:
    """
    CER (Character Error Rate) po normalizacji jak w eval_ocr: edycje / długość wzorca.
    Dla jednej tablicy bez spacji daje wiarygodniejszy obraz niż WER słowny.
    """
    ref_c = _normalize_cer(wzorzec)
    hyp_c = _normalize_cer(hipoteza)
    if not ref_c:
        return {
            "poprawne": False,
            "cer": None,
            "liczba_edycji": 0,
            "liczba_znakow_wzorca": 0,
            "wzorzec_znormalizowany": ref_c,
            "hipoteza_znormalizowana": hyp_c,
        }
    e = _levenshtein_chars(ref_c, hyp_c)
    cer = e / len(ref_c)
    return {
        "poprawne": True,
        "cer": min(1.0, float(cer)),
        "liczba_edycji": e,
        "liczba_znakow_wzorca": len(ref_c),
        "wzorzec_znormalizowany": ref_c,
        "hipoteza_znormalizowana": hyp_c,
    }


def _grade_from_cer(cer: float, char_edits: int) -> str:
    if cer == 0.0:
        return "pełna zgodność znaków (jak wzór)"
    if cer < 0.15 or (char_edits <= 1):
        return "drobne różnice (mniej więcej 1 błąd w numerze względem wzorca)"
    if cer < 0.35:
        return "widoczne pomyłki, ale odczyt w większości zgodny z wzorem"
    return "odczyt wyraźnie błędny względem wzoru"


def formatuj_podsumowanie_metryk(wzorzec: str, hipoteza: str) -> str:
    d_c = wspolczynnik_bledu_znakow(wzorzec, hipoteza)
    if not d_c["poprawne"]:
        return "CER / WER: — (wprowadź poprawną rejestrację we wzorcu — litery i cyfry)."

    d = wspolczynnik_bledu_slow(wzorzec, hipoteza)
    if not d["poprawne"] or d["liczba_slow_wzorca"] == 0:
        return "CER / WER: — (pusty wzorzec)."

    cer = d_c["cer"]
    if cer is None:
        return "CER / WER: — (pusty wzorzec)."

    ch_ed = d_c["liczba_edycji"]
    nch = d_c["liczba_znakow_wzorca"]
    c_pct = (cer or 0.0) * 100.0

    w = d["wer"] or 0.0
    w_pct = w * 100.0
    we, nw = d["liczba_edycji"], d["liczba_slow_wzorca"]
    ref_s = " ".join(d["tokeny_wzorca"])
    hyp_s = " ".join(d["tokeny_hipotezy"]) or "—"
    ref_c, hyp_c = d_c["wzorzec_znormalizowany"], d_c["hipoteza_znormalizowana"]
    if hyp_c or ref_c:
        comp = f"znaki: „{hyp_c or '—'}” vs „{ref_c}”"
    else:
        comp = f"tokeny: „{hyp_s}” | „{ref_s}”"

    grade = _grade_from_cer(cer, ch_ed)

    wer_note = ""
    if nw == 1:
        wer_note = (
            f" WER słowny: {w_pct:.0f}% (tutaj cała tablica to często 1 „słowo” — 1 pomyłka w numerze daje 100% WER; "
            f"użyj CER, żeby ocenić pomyłki w znakach.)"
        )
    else:
        wer_note = f" WER słowny: {w_pct:.1f}% ({we} / {nw} tokenów wzorcowych)."

    return (
        f"CER: {c_pct:.1f}% — {ch_ed} edycji znaków / {nch} znaków wzoru ({comp}). {grade}."
        f"{wer_note}"
    )
