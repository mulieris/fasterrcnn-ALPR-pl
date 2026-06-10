from __future__ import annotations

from pathlib import Path

_KORZEN_PROJEKTU = Path(__file__).resolve().parent
KATALOG_OBRAZY = _KORZEN_PROJEKTU / "images"


def katalog_glowny_projektu() -> Path:
    return _KORZEN_PROJEKTU


def katalog_obrazow(utworz: bool = True) -> Path:
    if utworz:
        KATALOG_OBRAZY.mkdir(parents=True, exist_ok=True)
    return KATALOG_OBRAZY


def sciezka_artefaktu_w_obrazach(sciezka_uzytkownika: str | None, domyslna_nazwa: str) -> Path:
    katalog_obrazow()
    if sciezka_uzytkownika is None or not str(sciezka_uzytkownika).strip():
        return KATALOG_OBRAZY / domyslna_nazwa
    p = Path(sciezka_uzytkownika.strip())
    if p.is_absolute():
        p.parent.mkdir(parents=True, exist_ok=True)
        return p
    if p.parts and p.parts[0] == "images":
        out = _KORZEN_PROJEKTU / p
    else:
        out = KATALOG_OBRAZY / p
    out.parent.mkdir(parents=True, exist_ok=True)
    return out
