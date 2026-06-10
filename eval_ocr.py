"""
Ewaluacja OCR — porównanie silników na tym samym zbiorze (ta sama detekcja, różne OCR).

Metryki (standardowe w OCR / ocenie sekwencji):
  • CER (Character Error Rate, „micro”): suma odległości Levenshteina / suma długości wzorca
    (po normalizacji). Im niższy CER, tym lepiej — 0% = idealnie.
  • 1 − CER (często raportowana „dokładność znakowa”): im wyżej, tym lepiej.
  • Dopasowanie dokładne (EM, z ang. „exact match”): % próbek, gdzie rozpoznany numer = wzorzec (po normalizacji).

Wyjścia (domyślnie katalog images/ — patrz paths.sciezka_artefaktu_w_obrazach): wykres PNG,
opcjonalnie CSV z metrykami.

Wymaga CSV: kolumny path, reference_plate (patrz data/eval_ocr_references.csv).
"""
import csv
import json
import shutil
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from inference import pobierz_wycinek_tablicy_z_obrazu, wczytaj_model, uruchom_pipeline_na_wycinku
from paths import katalog_obrazow, sciezka_artefaktu_w_obrazach


def _normalize(s: str) -> str:
    """Normalizacja do porównań: wielkie litery, bez spacji i myślników."""
    if not s:
        return ""
    return s.upper().replace(" ", "").replace("-", "").strip()


def _levenshtein(a: str, b: str) -> int:
    """Odległość edycyjna Levenshteina."""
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


def cer_dla_probki(ref: str, pred: str) -> float:
    """
    CER dla jednej pary: edycje / |ref| (po normalizacji). Pusty ref → 0.0 jeśli pred pusty, inaczej 1.0.
    """
    ref, pred = _normalize(ref), _normalize(pred)
    if not ref:
        return 0.0 if not pred else 1.0
    return _levenshtein(ref, pred) / len(ref)


def cer_micro(total_edits: int, total_ref_chars: int) -> float:
    """Zbiorczy CER: suma edycji / suma długości wzorców. 0 jeśli brak znaków referencyjnych."""
    if total_ref_chars <= 0:
        return 0.0
    return total_edits / total_ref_chars


def dopasowanie_dokladne(ref: str, pred: str) -> bool:
    """Czy rozpoznany tekst jest identyczny z wzorcem (po normalizacji)."""
    return _normalize(ref) == _normalize(pred)


def wczytaj_wzorce(csv_path: str, base_dir: str = None) -> list[tuple[str, str]]:
    """Wczytuje pary (ścieżka do zdjęcia, poprawny numer) z CSV. Nagłówek: path,reference_plate."""
    base = Path(base_dir or ".").resolve()
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f, delimiter=",", skipinitialspace=True)
        for row in r:
            path = row.get("path", row.get("path_to_image", "")).strip()
            ref = row.get("reference_plate", row.get("ref", row.get("reference", "")))
            ref = (ref or "").strip()
            if not path or not ref:
                continue
            path = str(base / path) if not Path(path).is_absolute() else path
            rows.append((path, ref))
    return rows


def rozwiaz_silniki_ocr(zadane: list[str] | None) -> list[str]:
    """Zwraca listę silników OCR (keras, easyocr, tesseract), pomija niedostępne."""
    wszystkie = ["keras", "easyocr", "tesseract"]
    chce = [b.lower().strip() for b in zadane] if zadane else wszystkie
    chce = [b for b in chce if b in wszystkie]
    if not chce:
        chce = ["keras"]

    wyjscie: list[str] = []
    for b in chce:
        if b == "keras":
            wyjscie.append("keras")
            continue
        if b == "easyocr":
            try:
                import easyocr  # noqa: F401
            except ImportError:
                print("Uwaga: pakiet easyocr niedostępny — pomijam EasyOCR.")
                continue
            wyjscie.append("easyocr")
            continue
        if b == "tesseract":
            try:
                import pytesseract

                pytesseract.get_tesseract_version()
            except Exception as e:
                print(f"Uwaga: Tesseract niedostępny ({e}) — pomijam.")
                continue
            wyjscie.append("tesseract")

    seen: set[str] = set()
    unikalne: list[str] = []
    for b in wyjscie:
        if b not in seen:
            seen.add(b)
            unikalne.append(b)
    return unikalne if unikalne else ["keras"]


resolve_backends = rozwiaz_silniki_ocr


def _display_name(silnik: str) -> str:
    return {
        "keras": "keras-ocr",
        "easyocr": "EasyOCR",
        "tesseract": "Tesseract",
    }.get(silnik, silnik)


def zapisz_metryki_json(
    sciezka_json: Path,
    lista_silnikow: list[str],
    n: int,
    cer_micros: list[float],
    one_minus_cer_pct: list[float],
    exact_pcts: list[float],
) -> None:
    """Zapis data/ocr_metrics.json — odczyt w GUI (ocr_eval_metrics.py)."""
    silniki: dict[str, dict] = {}
    for i, bid in enumerate(lista_silnikow):
        silniki[bid] = {
            "n_images": n,
            "char_accuracy_pct": round(one_minus_cer_pct[i], 4),
            "dopasowanie_dokladne_pct": round(exact_pcts[i], 4),
            "CER_micro_pct": round(cer_micros[i] * 100.0, 4),
        }
    payload = {
        "note": f"Wygenerowano przez eval_ocr.py (N={n} zdjęć ze wspólną detekcją).",
        "backends": silniki,
    }
    sciezka_json.parent.mkdir(parents=True, exist_ok=True)
    sciezka_json.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def zapisz_wiersze_przykladow_latex(
    wyniki_szczegolowe: dict[str, list],
    sciezka_tex: Path,
    silnik: str,
    max_wierszy: int = 10,
) -> None:
    """Fragment \\begin{tabular}… do wklejenia w pracę (przykłady end-to-end)."""
    wiersze = wyniki_szczegolowe.get(silnik) or []
    linie = [
        "% Wygenerowano przez eval_ocr.py — wklej w rozdział wyników OCR",
        "\\begin{tabular}{@{}lllcc@{}}",
        "\\toprule",
        "Plik (skrót) & Wzorzec & Odczyt & CER [\\%] & EM \\\\",
        "\\midrule",
    ]
    for path, ref, pred, acc in wiersze[:max_wierszy]:
        cer_pct = (1.0 - acc) * 100.0
        em = "tak" if _normalize(ref) == _normalize(pred) else "nie"
        nazwa = Path(path).name
        if len(nazwa) > 28:
            nazwa = nazwa[:25] + "…"
        linie.append(
            f"\\texttt{{{nazwa}}} & \\texttt{{{ref}}} & \\texttt{{{pred or '—'}}} "
            f"& {cer_pct:.1f} & {em} \\\\"
        )
    linie.extend(["\\bottomrule", "\\end{tabular}"])
    sciezka_tex.write_text("\n".join(linie) + "\n", encoding="utf-8")


def zapisz_csv_metryk(
    path: str,
    backend_list: list[str],
    n: int,
    cer_micros: list[float],
    macro_cer_pct: list[float],
    one_minus_cer_pct: list[float],
    exact_pcts: list[float],
    exact_by: dict[str, int],
) -> None:
    """Tabela porównawcza (np. do pracy / Excel)."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(
            [
                "backend",
                "n_images",
                "CER_micro_pct",
                "CER_macro_mean_pct",
                "char_accuracy_1_minus_CER_micro_pct",
                "dopasowanie_dokladne_pct",
                "dopasowanie_dokladne_count",
            ]
        )
        for i, b in enumerate(backend_list):
            w.writerow(
                [
                    b,
                    n,
                    f"{cer_micros[i]*100:.4f}",
                    f"{macro_cer_pct[i]:.4f}",
                    f"{one_minus_cer_pct[i]:.4f}",
                    f"{exact_pcts[i]:.4f}",
                    exact_by[b],
                ]
            )


def uruchom_ewaluacje(
    csv_path: str,
    base_dir: str = None,
    prog_pewnosci: float = 0.5,
    output_image: str | None = None,
    metrics_csv: str | None = "ocr_eval_metrics.csv",
    verbose: bool = True,
    backends: list[str] | None = None,
    preprocessuj: bool = False,
):
    """
    Dla każdego zdjęcia: jedna detekcja tablicy, potem OCR każdym silnikiem.
    Rysuje wykres (1−CER micro vs dopasowanie dokładne), opcjonalnie zapisuje CSV z metrykami.
    Domyślne pliki wyjściowe: images/ocr_metrics_comparison.png, images/ocr_eval_metrics.csv
    (--output / --metrics-csv: nazwa lub podścieżka względem images/, chyba że ścieżka bezwzględna).
    """
    katalog_obrazow()
    chart_path = sciezka_artefaktu_w_obrazach(output_image, "ocr_metrics_comparison.png")
    metrics_path: Path | None = None
    if metrics_csv is not None and str(metrics_csv).strip():
        metrics_path = sciezka_artefaktu_w_obrazach(metrics_csv, "ocr_eval_metrics.csv")

    pairs = wczytaj_wzorce(csv_path, base_dir)
    if not pairs:
        print("Brak wierszy w CSV (path + niepusty reference_plate).")
        return None

    backend_list = rozwiaz_silniki_ocr(backends)
    if verbose:
        print(f"Silniki OCR: {', '.join(_display_name(b) for b in backend_list)}")

    model = wczytaj_model()
    cer_macro_by = {b: [] for b in backend_list}
    edits_sum = {b: 0 for b in backend_list}
    ref_len_sum = {b: 0 for b in backend_list}
    exact_by = {b: 0 for b in backend_list}
    skipped = 0
    wyniks_detail = {b: [] for b in backend_list}

    for path, ref in pairs:
        if not Path(path).exists():
            if verbose:
                print(f"Pomijam (brak pliku): {path}")
            skipped += 1
            continue
        detekcja = pobierz_wycinek_tablicy_z_obrazu(path, prog_pewnosci=prog_pewnosci, model=model)
        if detekcja is None:
            if verbose:
                print(f"Pomijam (brak detekcji): {path}")
            skipped += 1
            continue
        wycinek_bgr, _, _ = detekcja
        ref_n = _normalize(ref)
        ref_len = max(len(ref_n), 1)
        for b in backend_list:
            wyjscie = uruchom_pipeline_na_wycinku(
                wycinek_bgr, ocr_silnik=b, preprocessuj=preprocessuj
            )
            pred = wyjscie["tekst_oczyszczony"]
            pred_n = _normalize(pred)
            ed = _levenshtein(ref_n, pred_n)
            cer_m = cer_dla_probki(ref, pred)
            cer_macro_by[b].append(cer_m)
            edits_sum[b] += ed
            ref_len_sum[b] += ref_len
            if dopasowanie_dokladne(ref, pred):
                exact_by[b] += 1
            wyniks_detail[b].append((path, ref, pred, 1.0 - cer_m))

    n = len(cer_macro_by[backend_list[0]]) if backend_list and cer_macro_by[backend_list[0]] else 0
    if n == 0:
        print("Nie udało się przetworzyć żadnego zdjęcia (detekcja lub pliki).")
        return None

    cer_micros = [cer_micro(edits_sum[b], ref_len_sum[b]) for b in backend_list]
    one_minus_cer_pct = [(1.0 - mc) * 100.0 for mc in cer_micros]
    cer_macro_pct = [float(np.mean(cer_macro_by[b])) * 100.0 for b in backend_list]
    exact_pcts = [(exact_by[b] / n) * 100.0 for b in backend_list]

    fig, ax = plt.subplots(figsize=(max(8, 2 + 2.5 * len(backend_list)), 5.5))
    x = np.arange(len(backend_list))
    w = 0.35
    bars1 = ax.bar(
        x - w / 2,
        np.clip(one_minus_cer_pct, 0, 100),
        w,
        label="1 − CER (micro) [%] — dokładność znakowa",
        color="#2ecc71",
        edgecolor="black",
        linewidth=0.8,
    )
    bars2 = ax.bar(
        x + w / 2,
        exact_pcts,
        w,
        label="Dopasowanie dokładne [%]",
        color="#3498db",
        edgecolor="black",
        linewidth=0.8,
    )
    ax.set_ylabel("Wartość [%]", fontsize=12)
    ax.set_ylim(0, 105)
    ax.set_xticks(x)
    ax.set_xticklabels([_display_name(b) for b in backend_list], fontsize=11)
    ax.set_title("Porównanie OCR: 1−CER (micro) vs dopasowanie dokładne — tablice", fontsize=13)
    ax.legend(loc="upper right")
    for bars, vals in ((bars1, one_minus_cer_pct), (bars2, exact_pcts)):
        for bar, v in zip(bars, vals):
            h = bar.get_height()
            ax.text(bar.get_x() + bar.get_width() / 2, min(h, 100) + 1.0, f"{v:.1f}%", ha="center", fontsize=9)
    plt.tight_layout()
    plt.savefig(chart_path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"Zapisano wykres: {chart_path.resolve()}")

    wykres_legacy = sciezka_artefaktu_w_obrazach("ocr_metrics.png", "ocr_metrics.png")
    shutil.copy2(chart_path, wykres_legacy)
    print(f"Kopia wykresu (README): {wykres_legacy.resolve()}")

    korzen = Path(base_dir or ".").resolve()
    json_path = korzen / "data" / "ocr_metrics.json"
    zapisz_metryki_json(json_path, backend_list, n, cer_micros, one_minus_cer_pct, exact_pcts)
    print(f"Zapisano metryki JSON (GUI): {json_path.resolve()}")

    tex_path = korzen / "data" / "przyklady_ocr_wiersze.tex"
    zapisz_wiersze_przykladow_latex(wyniks_detail, tex_path, backend_list[0])
    print(f"Zapisano przykłady LaTeX: {tex_path.resolve()}")

    if metrics_path is not None:
        zapisz_csv_metryk(
            str(metrics_path),
            backend_list,
            n,
            cer_micros,
            cer_macro_pct,
            one_minus_cer_pct,
            exact_pcts,
            exact_by,
        )
        print(f"Zapisano metryki CSV: {metrics_path.resolve()}")

    print("\n" + "=" * 58)
    print("Wyniki ewaluacji OCR — to samo N zdjęć dla każdego silnika")
    print("=" * 58)
    print(f"Przetworzono zestawów: {n}")
    print(f"Pominięto (brak pliku/detekcji): {skipped}")
    print(
        "\n  CER (micro) = suma edycji Levenshteina / suma |wzorzec| "
        "(niżej = lepiej). EM = dokładne dopasowanie całego numeru."
    )
    for b, mc, macro, om, ep in zip(
        backend_list, cer_micros, cer_macro_pct, one_minus_cer_pct, exact_pcts
    ):
        print(
            f"  {_display_name(b):12}  CER micro: {mc*100:6.2f}%  |  "
            f"CER macro (śr.): {macro:6.2f}%  |  1−CER: {om:6.2f}%  |  "
            f"EM: {ep:5.2f}% ({exact_by[b]}/{n})"
        )
    print("=" * 58)

    if verbose and wyniks_detail:
        lead = backend_list[0]
        print(f"\nPrzykład szczegółów ({_display_name(lead)}), 1−CER per próbka:")
        for path, ref, pred, acc in wyniks_detail[lead][:8]:
            print(f"  {Path(path).name}: ref={ref} pred={pred}  (1−CER={acc*100:.1f}%)")
        if len(wyniks_detail[lead]) > 8:
            print(f"  ... i {len(wyniks_detail[lead]) - 8} innych.")

    return {
        "n": n,
        "skipped": skipped,
        "backends": backend_list,
        "cer_micro": cer_micros,
        "macro_cer_pct": cer_macro_pct,
        "one_minus_cer_pct": one_minus_cer_pct,
        "exact_pcts": exact_pcts,
        "exact_counts": dict(exact_by),
        "chart_path": str(chart_path.resolve()),
        "metrics_csv": str(metrics_path.resolve()) if metrics_path is not None else None,
    }


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Ewaluacja OCR — porównanie silników i wykres")
    parser.add_argument(
        "--csv",
        default="data/eval_ocr_references.csv",
        help="CSV z kolumnami path, reference_plate",
    )
    parser.add_argument("--base-dir", default=".", help="Katalog bazowy dla ścieżek względnych")
    parser.add_argument(
        "--output",
        default=None,
        help="PNG z wykresem (domyślnie images/ocr_metrics_comparison.png); "
        "względna nazwa → zapis w images/",
    )
    parser.add_argument(
        "--metrics-csv",
        default="ocr_eval_metrics.csv",
        help="CSV metryk (domyślnie images/ocr_eval_metrics.csv); none/- = wyłącz",
    )
    parser.add_argument("--prog_pewnosci", type=float, default=0.5, help="Próg detekcji tablicy")
    parser.add_argument("--preprocess", action="store_true", help="Binaryzacja Otsu przed OCR")
    parser.add_argument(
        "--backends",
        type=str,
        default=None,
        help="Lista po przecinku: keras,easyocr,tesseract (domyślnie wszystkie dostępne)",
    )
    parser.add_argument("--quiet", action="store_true", help="Mniej wypisywania")
    args = parser.parse_args()

    blist = None
    if args.backends:
        blist = [x.strip() for x in args.backends.split(",") if x.strip()]

    mc = (args.metrics_csv or "").strip()
    if not mc or mc.lower() in ("-", "none"):
        mc = None

    uruchom_ewaluacje(
        csv_path=args.csv,
        base_dir=args.base_dir,
        prog_pewnosci=args.prog_pewnosci,
        output_image=args.output,
        metrics_csv=mc,
        verbose=not args.quiet,
        backends=blist,
        preprocessuj=args.preprocess,
    )
