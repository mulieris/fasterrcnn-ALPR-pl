"""
Metryki dokładności OCR do GUI — z images/ocr_eval_metrics.csv (eval_ocr.py)
lub opcjonalnie data/ocr_metrics.json.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

def _backend_display(bid: str) -> str:
    return {
        "keras": "keras-ocr",
        "easyocr": "EasyOCR",
        "tesseract": "Tesseract",
    }.get(bid, bid)


def _parse_eval_csv(path: Path) -> dict[str, dict[str, Any]]:
    rows: dict[str, dict[str, Any]] = {}
    with open(path, newline="", encoding="utf-8") as f:
        r = csv.DictReader(f, skipinitialspace=True)
        for row in r:
            bid = (row.get("backend") or "").strip().lower()
            if bid not in ("keras", "easyocr", "tesseract"):
                continue
            try:
                char_acc = float((row.get("char_accuracy_1_minus_CER_micro_pct") or "0").strip())
                em = float((row.get("dopasowanie_dokladne_pct") or "0").strip())
                n = int(float((row.get("n_images") or "0").strip()))
            except (ValueError, TypeError):
                continue
            rows[bid] = {
                "n_images": n,
                "char_accuracy_pct": char_acc,
                "dopasowanie_dokladne_pct": em,
            }
    return rows


def _parse_metrics_json(path: Path) -> dict[str, dict[str, Any]]:
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    backends = raw.get("backends")
    if not isinstance(backends, dict):
        return {}
    out: dict[str, dict[str, Any]] = {}
    for bid, v in backends.items():
        bid = str(bid).lower().strip()
        if bid not in ("keras", "easyocr", "tesseract") or not isinstance(v, dict):
            continue
        try:
            out[bid] = {
                "n_images": int(v.get("n_images", 0)),
                "char_accuracy_pct": float(v["char_accuracy_pct"]),
                "dopasowanie_dokladne_pct": float(v["dopasowanie_dokladne_pct"]),
            }
        except (KeyError, TypeError, ValueError):
            continue
    return out


def wczytaj_metryki_ewaluacji_ocr(katalog_glowny: str | Path | None = None) -> dict[str, Any]:
    """
    Zwraca {"origin": "csv"|"json"|"none", "rows": { backend_id: {...} }, "note": str}.
    Priorytet: images/ocr_eval_metrics.csv, potem data/ocr_metrics.json.
    """
    root = Path(katalog_glowny) if katalog_glowny is not None else Path(__file__).resolve().parent
    csv_path = root / "images" / "ocr_eval_metrics.csv"
    if csv_path.is_file():
        rows = _parse_eval_csv(csv_path)
        if rows:
            return {"origin": "csv", "rows": rows, "note": ""}
    json_path = root / "data" / "ocr_metrics.json"
    note = ""
    if json_path.is_file():
        try:
            raw = json.loads(json_path.read_text(encoding="utf-8"))
            note = (raw.get("note") or "").strip() if isinstance(raw.get("note"), str) else ""
        except (OSError, json.JSONDecodeError):
            raw = {}
        rows = _parse_metrics_json(json_path)
        if rows:
            return {"origin": "json", "rows": rows, "note": note}
    return {"origin": "none", "rows": {}, "note": ""}


def formatuj_linie_metryk_ocr(
    data: dict[str, Any],
    selected_backend: str | None = None,
) -> str:
    """Jedna linia (z zawijaniem) pod metrykami detektora."""
    rows: dict[str, dict[str, Any]] = data.get("rows") or {}
    origin = data.get("origin") or "none"
    extra_note = (data.get("note") or "").strip()

    if not rows:
        hint = (
            "Dokładność OCR: brak danych — uruchom: python eval_ocr.py "
            "(CSV: images/ocr_eval_metrics.csv) lub uzupełnij data/ocr_metrics.json."
        )
        return hint

    order = ("easyocr", "keras", "tesseract")
    parts: list[str] = []
    for bid in order:
        if bid not in rows:
            continue
        r = rows[bid]
        name = _backend_display(bid)
        ca = r.get("char_accuracy_pct", 0.0)
        em = r.get("dopasowanie_dokladne_pct", 0.0)
        n = r.get("n_images", 0)
        try:
            ca_s = f"{float(ca):.1f}".replace(".", ",")
            em_s = f"{float(em):.1f}".replace(".", ",")
        except (TypeError, ValueError):
            ca_s, em_s = "—", "—"
        seg = f"{name}: dokładność znakowa {ca_s}%, dopasowanie dokładne {em_s}%"
        if n:
            seg += f" (n={n})"
        if selected_backend and bid == selected_backend.lower().strip():
            seg += " ← wybrany silnik"
        parts.append(seg)

    src = "plik ewaluacji OCR" if origin == "csv" else ("data/ocr_metrics.json" if origin == "json" else "")
    head = "Dokładność OCR"
    if src:
        head += f" ({src})"
    head += ": "
    line = head + " | ".join(parts)
    if extra_note and origin == "json":
        line += f"  — {extra_note}"
    return line
