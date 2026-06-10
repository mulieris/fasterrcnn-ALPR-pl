"""
Porównanie ensemble vs najlepszy pojedynczy silnik OCR (ta sama detekcja, N próbek).
Metryka: CER per próbka (normalizacja jak eval_ocr.py).
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

from eval_ocr import cer_dla_probki, dopasowanie_dokladne, wczytaj_wzorce, rozwiaz_silniki_ocr
from inference import pobierz_wycinek_tablicy_z_obrazu, uruchom_pipeline_na_wycinku, wczytaj_model
from ocr.text_utils import ocena_jakosci_tablicy


def _wynik_zespolu_z_kandydatow(kandydaci: list[dict]) -> dict:
    """Ta sama logika wyboru co uruchom_pipeline_zespol, bez ponownego OCR."""
    if not kandydaci:
        return {"tekst_oczyszczony": "", "zwyciezca_zespolu": ""}
    ocenione = []
    for r in kandydaci:
        tekst = (r.get("tekst_oczyszczony") or "").strip().upper()
        ocena = ocena_jakosci_tablicy(tekst)
        typ_tablicy = (r.get("typ_tablicy") or "").lower()
        region = (r.get("region") or "").lower()
        if tekst:
            ocena += min(len(tekst), 8) * 0.35
        if "dyplom" in typ_tablicy and tekst.startswith("W"):
            ocena += 6.0
        if "nieokreślony" not in region:
            ocena += 2.0
        if len(tekst) <= 3:
            ocena -= 8.0
        rr = dict(r)
        rr["wynik_zespolu"] = round(ocena, 3)
        ocenione.append(rr)
    najlepszy = max(ocenione, key=lambda x: float(x.get("wynik_zespolu", -999.0)))
    return {
        "tekst_oczyszczony": najlepszy.get("tekst_oczyszczony", ""),
        "zwyciezca_zespolu": najlepszy.get("silnik_ocr", ""),
    }


def _display(s: str) -> str:
    return {"keras": "keras-ocr", "easyocr": "EasyOCR", "tesseract": "Tesseract"}.get(s, s)


def uruchom_porownanie_ensemble(
    csv_path: str = "data/eval_ocr_references.csv",
    base_dir: str = ".",
    prog_pewnosci: float = 0.5,
    verbose: bool = True,
):
    pary = wczytaj_wzorce(csv_path, base_dir)
    silniki = rozwiaz_silniki_ocr(None)
    model = wczytaj_model()

    wyniki = []
    pominięte = 0

    for sciezka, wzorzec in pary:
        if not Path(sciezka).exists():
            pominięte += 1
            continue
        det = pobierz_wycinek_tablicy_z_obrazu(sciezka, prog_pewnosci=prog_pewnosci, model=model)
        if det is None:
            pominięte += 1
            continue
        wycinek, _, _ = det

        cer_silnik = {}
        odczyty = {}
        kandydaci = []
        for s in silniki:
            wy = uruchom_pipeline_na_wycinku(wycinek, ocr_silnik=s)
            pred = wy["tekst_oczyszczony"]
            cer_silnik[s] = cer_dla_probki(wzorzec, pred)
            odczyty[s] = pred
            wy["silnik_ocr"] = s
            kandydaci.append(wy)

        wy_z = _wynik_zespolu_z_kandydatow(kandydaci)
        pred_z = wy_z["tekst_oczyszczony"]
        cer_z = cer_dla_probki(wzorzec, pred_z)
        zwyciezca = wy_z.get("zwyciezca_zespolu", "")

        najlepszy_s = min(cer_silnik, key=cer_silnik.get)
        najlepszy_cer = cer_silnik[najlepszy_s]

        if cer_z < najlepszy_cer - 1e-9:
            relacja = "lepszy"
        elif abs(cer_z - najlepszy_cer) < 1e-9:
            relacja = "rowny"
        else:
            relacja = "gorszy"

        wyniki.append(
            {
                "path": sciezka,
                "wzorzec": wzorzec,
                "cer_ensemble": cer_z,
                "cer_najlepszy": najlepszy_cer,
                "najlepszy_silnik": najlepszy_s,
                "zwyciezca_ensemble": zwyciezca,
                "relacja": relacja,
                "em_ensemble": dopasowanie_dokladne(wzorzec, pred_z),
                "em_najlepszy": dopasowanie_dokladne(wzorzec, odczyty[najlepszy_s]),
                "cer_po_silniku": cer_silnik,
            }
        )
        if verbose:
            print(
                f"{Path(sciezka).name[:30]:30}  ens={cer_z:.2f}  "
                f"best={_display(najlepszy_s)} {najlepszy_cer:.2f}  -> {relacja}"
            )

    n = len(wyniki)
    if n == 0:
        return None

    lepszy = sum(1 for w in wyniki if w["relacja"] == "lepszy")
    rowny = sum(1 for w in wyniki if w["relacja"] == "rowny")
    gorszy = sum(1 for w in wyniki if w["relacja"] == "gorszy")

    cer_z_list = [w["cer_ensemble"] for w in wyniki]
    cer_best_list = [w["cer_najlepszy"] for w in wyniki]
    cer_z_micro = sum(cer_z_list) / n
    cer_best_micro = sum(cer_best_list) / n

    em_z = sum(1 for w in wyniki if w["em_ensemble"])
    em_best = sum(1 for w in wyniki if w["em_najlepszy"])

    # ile razy ensemble wybrał silnik, który faktycznie miał najniższy CER
    trafny_wybor = sum(
        1 for w in wyniki if w["zwyciezca_ensemble"] == w["najlepszy_silnik"]
    )

    # per-backend gdy jest najlepszy — ile razy ensemble go pobija
    per_best = {}
    for s in silniki:
        probki = [w for w in wyniki if w["najlepszy_silnik"] == s]
        if not probki:
            per_best[s] = {"n": 0, "ens_lepszy": 0}
            continue
        per_best[s] = {
            "n": len(probki),
            "ens_lepszy": sum(1 for w in probki if w["relacja"] == "lepszy"),
        }

    podsumowanie = {
        "n": n,
        "pominiete": pominięte,
        "ensemble_lepszy_n": lepszy,
        "ensemble_rowny_n": rowny,
        "ensemble_gorszy_n": gorszy,
        "ensemble_lepszy_pct": 100.0 * lepszy / n,
        "cer_ensemble_macro": cer_z_micro,
        "cer_najlepszy_pojedynczy_macro": cer_best_micro,
        "em_ensemble": em_z,
        "em_najlepszy_pojedynczy": em_best,
        "trafny_wybor_silnika_n": trafny_wybor,
        "trafny_wybor_silnika_pct": 100.0 * trafny_wybor / n,
        "per_najlepszy_silnik": per_best,
        "silniki": silniki,
    }
    return podsumowanie, wyniki


def zapisz_latex_tabela(podsumowanie: dict, sciezka: Path) -> None:
    n = podsumowanie["n"]
    lepszy = podsumowanie["ensemble_lepszy_n"]
    rowny = podsumowanie["ensemble_rowny_n"]
    gorszy = podsumowanie["ensemble_gorszy_n"]
    em_z = podsumowanie["em_ensemble"]
    em_b = podsumowanie["em_najlepszy_pojedynczy"]
    cer_z = podsumowanie["cer_ensemble_macro"] * 100
    cer_b = podsumowanie["cer_najlepszy_pojedynczy_macro"] * 100
    traf = podsumowanie["trafny_wybor_silnika_n"]
    traf_pct = podsumowanie["trafny_wybor_silnika_pct"]

    wiersze_per = []
    for s, d in podsumowanie["per_najlepszy_silnik"].items():
        if d["n"] == 0:
            continue
        wiersze_per.append(
            f"Gdy najlepszy: {_display(s)} & {d['n']} & {d['ens_lepszy']} & "
            f"{100.0 * d['ens_lepszy'] / d['n']:.1f}\\% \\\\"
        )
    wiersze_per_txt = "\n".join(wiersze_per)

    tex = rf"""% Wygenerowano eval_ensemble.py — porównanie ensemble vs najlepszy pojedynczy silnik
% Wklej w sekcję „Wyniki end-to-end i ensemble”
\begin{{table}}[htbp]
\centering
\caption{{Porównanie odczytu \texttt{{ensemble}} (heurystyka \texttt{{ocena\_jakosci\_tablicy}}) z najlepszym pojedynczym silnikiem OCR per próbka ($N={n}$, ta sama detekcja Faster R-CNN, \texttt{{prog\_pewnosci=0,5}}).}}
\label{{tab:ensemble-vs-pojedynczy}}
\small
\begin{{tabular}}{{@{{}}lcc@{{}}}}
\toprule
Kryterium (per próbka) & Liczba & Udział [\%] \\
\midrule
Ensemble \emph{{lepszy}} niż najlepszy pojedynczy (niższy CER) & {lepszy} & {100.0 * lepszy / n:.1f} \\
Ensemble \emph{{równy}} najlepszemu pojedynczemu & {rowny} & {100.0 * rowny / n:.1f} \\
Ensemble \emph{{gorszy}} niż najlepszy pojedynczy & {gorszy} & {100.0 * gorszy / n:.1f} \\
\midrule
Ensemble wybrał silnik z faktycznie najniższym CER & {traf} & {traf_pct:.1f} \\
\bottomrule
\end{{tabular}}

\vspace{{0.6em}}
\begin{{tabular}}{{@{{}}lcc@{{}}}}
\toprule
Metryka zbiorcza & Ensemble & Najlepszy pojedynczy\footnote{{Oracle: per próbka wybierany silnik z minimalnym CER spośród keras-ocr, EasyOCR, Tesseract.}} \\
\midrule
CER macro (średnia per próbka) [\%] & {cer_z:.2f} & {cer_b:.2f} \\
Dopasowanie dokładne (EM) & {em_z}/{n} & {em_b}/{n} \\
\bottomrule
\end{{tabular}}

\vspace{{0.4em}}
\raggedright\footnotesize
Interpretacja: w {lepszy} z {n} przypadków ({100.0 * lepszy / n:.1f}\%) heurystyka ensemble zwróciła niższy CER niż \emph{{każdy}} pojedynczy silnik z osobna; 
w {rowny} przypadkach ({100.0 * rowny / n:.1f}\%) wynik był identyczny z oracle; 
w {gorszy} ({100.0 * gorszy / n:.1f}\%) — gorszy (heurystyka \texttt{{ocena\_jakosci\_tablicy}} nie widzi \textit{{ground truth}}).
\end{{table}}

% Opcjonalnie: rozbicie gdy dany silnik był oracle
\begin{{table}}[htbp]
\centering
\caption{{Ensemble lepszy od oracle — rozbicie według silnika, który miał najniższy CER w danej próbce.}}
\label{{tab:ensemble-oracle-rozbicie}}
\small
\begin{{tabular}}{{@{{}}lccc@{{}}}}
\toprule
Silnik oracle (najniższy CER) & Próbki & Ensemble lepszy & Udział \\
\midrule
{wiersze_per_txt}
\bottomrule
\end{{tabular}}
\end{{table}}
"""
    sciezka.write_text(tex, encoding="utf-8")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", default="data/eval_ocr_references.csv")
    parser.add_argument("--output-tex", default=None)
    parser.add_argument("--output-json", default=None)
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args()

    out = uruchom_porownanie_ensemble(args.csv, verbose=not args.quiet)
    if out is None:
        raise SystemExit(1)
    podsumowanie, _ = out

    json_path = Path(args.output_json or "data/ensemble_vs_single.json")
    json_path.write_text(json.dumps(podsumowanie, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"\nJSON: {json_path.resolve()}")

    tex_path = Path(args.output_tex or "/Users/kasperka/Desktop/tabela_ensemble_vs_pojedynczy.tex")
    zapisz_latex_tabela(podsumowanie, tex_path)
    print(f"LaTeX: {tex_path.resolve()}")

    n = podsumowanie["n"]
    print(
        f"\nPodsumowanie N={n}: lepszy={podsumowanie['ensemble_lepszy_n']}, "
        f"rowny={podsumowanie['ensemble_rowny_n']}, gorszy={podsumowanie['ensemble_gorszy_n']}"
    )
