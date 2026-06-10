#!/usr/bin/env python3
"""Generuje data/tabela_ocr_wyniki.tex z images/ocr_eval_metrics.csv (po eval_ocr.py)."""
import csv
from pathlib import Path

KORZEN = Path(__file__).resolve().parent.parent
CSV = KORZEN / "images" / "ocr_eval_metrics.csv"
OUT = KORZEN / "data" / "tabela_ocr_wyniki.tex"

NAZWY = {"keras": "keras-ocr", "easyocr": "EasyOCR", "tesseract": "Tesseract"}


def main():
    if not CSV.is_file():
        print(f"Brak {CSV} — najpierw: python eval_ocr.py")
        return
    linie = [
        "% Wygenerowano scripts/csv_do_tabeli_ocr_tex.py",
        "\\begin{table}[H]",
        "\\centering",
        "\\small",
        "\\begin{tabular}{@{}lcccc@{}}",
        "\\toprule",
        "Silnik & $N$ & CER micro [\\%] & $1-\\mathrm{CER}$ [\\%] & EM [\\%] \\\\",
        "\\midrule",
    ]
    with open(CSV, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            b = row.get("backend", "")
            n = row.get("n_images", "")
            cer = row.get("CER_micro_pct", "")
            acc = row.get("char_accuracy_1_minus_CER_micro_pct", "")
            em = row.get("dopasowanie_dokladne_pct", "")
            linie.append(
                f"{NAZWY.get(b, b)} & {n} & {float(cer):.2f} & {float(acc):.2f} & {float(em):.2f} \\\\"
            )
    linie.extend(["\\bottomrule", "\\end{tabular}", "\\end{table}"])
    OUT.write_text("\n".join(linie) + "\n", encoding="utf-8")
    print(f"Zapisano: {OUT}")


if __name__ == "__main__":
    main()
