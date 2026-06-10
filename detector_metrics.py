"""Metryki dokładności detektora tablic (mAP) — do wyświetlania w GUI i eksportów."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

# Ostatnia epoka z plot_map.py — gdy brak / błędny JSON
_DEFAULT_MAP_50_95 = 0.753
_DEFAULT_MAP_50 = 0.935


def wczytaj_metryki_detektora(katalog_glowny: str | Path | None = None) -> dict[str, Any]:
    """
    Wczytuje data/model_metrics.json (map_50_95, map_50, model_name, validation_note).
    Przy braku pliku lub błędzie zwraca te same klucze z wartościami domyślnymi.
    """
    root = Path(katalog_glowny) if katalog_glowny is not None else Path(__file__).resolve().parent
    path = root / "data" / "model_metrics.json"
    base: dict[str, Any] = {
        "model_name": "Faster R-CNN",
        "map_50_95": _DEFAULT_MAP_50_95,
        "map_50": _DEFAULT_MAP_50,
        "validation_note": "",
        "from_fallback": True,
    }
    if not path.is_file():
        base["validation_note"] = (
            "brak data/model_metrics.json — pokazano wartości z ostatniej epoki (plot_map)"
        )
        return base
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        base["validation_note"] = "błąd odczytu data/model_metrics.json"
        return base
    out = dict(base)
    out["from_fallback"] = False
    out["map_50_95"] = float(raw["map_50_95"]) if raw.get("map_50_95") is not None else _DEFAULT_MAP_50_95
    out["map_50"] = float(raw["map_50"]) if raw.get("map_50") is not None else _DEFAULT_MAP_50
    if isinstance(raw.get("model_name"), str) and raw["model_name"].strip():
        out["model_name"] = raw["model_name"].strip()
    note = raw.get("validation_note")
    out["validation_note"] = note.strip() if isinstance(note, str) else ""
    return out


def formatuj_linie_metryk_detektora(m: dict[str, Any]) -> str:
    """Jedna linia pod paskiem narzędzi w GUI."""
    name = m.get("model_name") or "Faster R-CNN"
    m95 = m.get("map_50_95")
    m50 = m.get("map_50")
    try:
        s95 = f"{float(m95) * 100:.1f}%".replace(".", ",") if m95 is not None else "—"
    except (TypeError, ValueError):
        s95 = "—"
    try:
        s50 = f"{float(m50) * 100:.1f}%".replace(".", ",") if m50 is not None else "—"
    except (TypeError, ValueError):
        s50 = "—"
    note = (m.get("validation_note") or "").strip()
    core = (
        f"Dokładność modelu detekcji: {name} — "
        f"mAP@[0.50:0.95] = {s95}; mAP@0.50 = {s50}"
    )
    if note:
        core += f"  ({note})"
    return core
