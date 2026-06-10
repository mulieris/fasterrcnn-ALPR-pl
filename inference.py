import os
os.environ["TF_USE_LEGACY_KERAS"] = "1"
import re
import random
from pathlib import Path
import numpy as np
import cv2


def _require_opencv_python() -> None:
    """
    Po usunięciu opencv-python-headless czasem zostaje pusty namespace „cv2”
    (tylko .dylibs) — import cv2 nie ma wtedy cvtColor. Wymuszamy czytelny błąd z naprawą.
    """
    if hasattr(cv2, "cvtColor") and callable(getattr(cv2, "cvtColor", None)):
        return
    venv = os.environ.get("VIRTUAL_ENV", "")
    raise ImportError(
        "OpenCV (cv2) jest niepełny — brakuje natywnych funkcji (np. cvtColor).\n"
        "Częsta przyczyna: konflikt opencv-python z opencv-python-headless (np. po pip install easyocr).\n\n"
        f"Aktywne venv: {venv or '(nie wykryto VIRTUAL_ENV — sprawdź PyCharm/Interpreter)'}\n\n"
        "Naprawa w terminalu (venv musi być włączone, np. source .venv_new/bin/activate):\n"
        "  pip uninstall -y opencv-python opencv-python-headless\n"
        "  python -c \"import pathlib,site,shutil; [shutil.rmtree(p/'cv2', ignore_errors=True) for p in map(pathlib.Path, site.getsitepackages())]\"\n"
        "  pip install \"opencv-python>=4.8,<4.12\"\n"
        "  python -c \"import cv2; print(cv2.__version__, cv2.cvtColor)\"\n\n"
        "Nie instaluj ponownie opencv-python-headless obok opencv-python."
    )


_require_opencv_python()
from PIL import Image
import torch
import torchvision
from torchvision.models.detection import fasterrcnn_resnet50_fpn
from torchvision.models.detection.faster_rcnn import FastRCNNPredictor
import torchvision.transforms as TVT
import matplotlib.pyplot as plt
import matplotlib.patches as patches

from plate_regions import SLOWNIK_REGIONOW
from plate_colors import wnioskuj_typ_tablicy_z_koloru

from ocr import normalizuj_silnik_ocr, przygotuj_wejscie_ocr, odczytaj_tekst_tablicy, rozwiaz_silnik_ocr
from ocr.text_utils import ocena_jakosci_tablicy


def _diplomatic_series_w_fix(tekst_oczyszczony: str, info_koloru: dict) -> str:
    """Na niebieskiej tablicy CD litera W bywa odczytana jako H/M/N."""
    if info_koloru.get("background_key") != "służbowa_niebieska" or not tekst_oczyszczony:
        return tekst_oczyszczony
    if re.match(r"^[HMN]\d{5,7}$", tekst_oczyszczony):
        return "W" + tekst_oczyszczony[1:]
    return tekst_oczyszczony


def _region_label(tekst_oczyszczony: str, info_koloru: dict, region_domyslny: str) -> str:
    """
    Pojedyncze „W” + cyfry na niebieskiej tablicy to seria dyplomatyczna (CD),
    a nie kod województwa mazowieckiego z SLOWNIK_REGIONOW.
    """
    bg = info_koloru.get("background_key")
    st = (info_koloru.get("suggested_type") or "").lower()
    if bg == "służbowa_niebieska" and tekst_oczyszczony and re.match(r"^W\d", tekst_oczyszczony):
        return "Dyplomacja (CD) — seria W; nie kod woj. mazowieckiego"
    if "dyplomat" in st:
        return "Dyplomacja (CD)"
    return region_domyslny


def pobierz_wycinek_tablicy_z_obrazu(
    sciezka_obrazu: str,
    prog_pewnosci: float = 0.5,
    model=None,
):
    """
    Wykrywa tablicę i zwraca wycinek BGR lub None.
    Zwraca też (xmin, ymin, xmax, ymax) oraz obraz RGB numpy (pełny kadr) do wizualizacji.
    """
    device = torch.device("cpu")
    if model is None:
        model = wczytaj_model()
    model.to(device)
    img_pil = Image.open(sciezka_obrazu).convert("RGB")
    transform = TVT.Compose([TVT.ToTensor()])
    img_tensor = transform(img_pil).unsqueeze(0).to(device)
    with torch.no_grad():
        preds = model(img_tensor)[0]
    scores = preds["scores"].cpu().numpy()
    boxes = preds["boxes"].cpu().numpy()
    if len(scores) == 0 or scores.max() < prog_pewnosci:
        return None
    idx = scores.argmax()
    box = boxes[idx]
    xmin, ymin, xmax, ymax = map(int, box)
    img_np = np.array(img_pil)
    crop_rgb = img_np[ymin:ymax, xmin:xmax]
    wycinek_bgr = cv2.cvtColor(crop_rgb, cv2.COLOR_RGB2BGR)
    return wycinek_bgr, (xmin, ymin, xmax, ymax), img_np


def uruchom_pipeline_na_wycinku(
    wycinek_bgr: np.ndarray,
    ocr_silnik: str | None = None,
    preprocessuj: bool = False,
):
    """Po wykryciu: OCR + region + typ tablicy (kolor)."""
    silnik_ocr = rozwiaz_silnik_ocr(ocr_silnik)
    wycinek_do_ocr, h_crop, w_crop, inner_w, ocr_h = przygotuj_wejscie_ocr(
        wycinek_bgr, preprocessuj=preprocessuj
    )
    tekst_oczyszczony, surowy_ocr = odczytaj_tekst_tablicy(
        wycinek_do_ocr, inner_w, ocr_h, silnik=ocr_silnik or "keras"
    )
    info_koloru = wnioskuj_typ_tablicy_z_koloru(
        wycinek_bgr,
        plate_text=tekst_oczyszczony,
        width_px=w_crop,
        height_px=h_crop,
        surowy_ocr=surowy_ocr,
    )
    tekst_oczyszczony = _diplomatic_series_w_fix(tekst_oczyszczony, info_koloru)
    m = re.match(r"^[A-Z]{1,3}", tekst_oczyszczony)
    kod_regionu = m.group(0) if m else ""
    para_regionu = SLOWNIK_REGIONOW.get(kod_regionu, ("Nieokreślony", "Nieokreślony"))
    region = f"{para_regionu[0]}, {para_regionu[1]}".strip(", ")
    region = _region_label(tekst_oczyszczony, info_koloru, region)
    typ_tablicy = info_koloru.get("suggested_type", "Nieokreślony")
    return {
        "tekst_oczyszczony": tekst_oczyszczony,
        "typ_tablicy": typ_tablicy,
        "region": region,
        "info_koloru": info_koloru,
        "silnik_ocr": ocr_silnik,
    }


def uruchom_pipeline_zespol(
    wycinek_bgr: np.ndarray,
    preprocessuj: bool = False,
    backends: tuple[str, ...] = ("easyocr", "keras", "tesseract"),
):
    """
    Uruchamia kilka backendów OCR i wybiera najlepszy wynik wg heurystyki jakości.
    Zwraca słownik kompatybilny z uruchom_pipeline_na_wycinku oraz pole ensemble_details.
    """
    kandydaci = []
    for silnik in backends:
        try:
            r = uruchom_pipeline_na_wycinku(
                wycinek_bgr, ocr_silnik=silnik, preprocessuj=preprocessuj
            )
            tekst_oczyszczony = (r.get("tekst_oczyszczony") or "").strip().upper()
            ocena = ocena_jakosci_tablicy(tekst_oczyszczony)
            typ_tablicy = (r.get("typ_tablicy") or "").lower()
            region = (r.get("region") or "").lower()
            if tekst_oczyszczony:
                ocena += min(len(tekst_oczyszczony), 8) * 0.35
            if "dyplom" in typ_tablicy and tekst_oczyszczony.startswith("W"):
                ocena += 6.0
            if "nieokreślony" not in region:
                ocena += 2.0
            if len(tekst_oczyszczony) <= 3:
                ocena -= 8.0
            r["wynik_zespolu"] = round(ocena, 3)
            kandydaci.append(r)
        except Exception as e:
            kandydaci.append(
                {
                    "tekst_oczyszczony": "",
                    "typ_tablicy": "Nieokreślony",
                    "region": "Nieokreślony",
                    "info_koloru": {},
                    "silnik_ocr": silnik,
                    "wynik_zespolu": -999.0,
                    "error": str(e),
                }
            )

    if not kandydaci:
        return {
            "tekst_oczyszczony": "",
            "typ_tablicy": "Nieokreślony",
            "region": "Nieokreślony",
            "info_koloru": {},
            "silnik_ocr": "ensemble",
            "szczegoly_zespolu": [],
        }

    najlepszy = max(kandydaci, key=lambda x: float(x.get("wynik_zespolu", -999.0)))
    wyjscie = dict(najlepszy)
    wyjscie["silnik_ocr"] = "ensemble"
    wyjscie["zwyciezca_zespolu"] = najlepszy.get("silnik_ocr", "")
    wyjscie["szczegoly_zespolu"] = kandydaci
    return wyjscie


def wybierz_losowy_obraz(katalog_test="data/test"):
    exts = {".jpg", ".jpeg", ".png"}
    p = Path(katalog_test)
    if not p.is_dir():
        print(f"Błąd: folder {katalog_test} nie istnieje!")
        exit(1)
    files = [f for f in p.rglob("*") if f.is_file() and f.suffix.lower() in exts]
    if not files:
        print(f"W folderze {katalog_test} nie ma zdjęć!")
        exit(1)
    return str(random.choice(files))


def wczytaj_model(sciezka_modelu="models/fasterrcnn_polish_plates.pth"):
    model = fasterrcnn_resnet50_fpn(weights=None)
    in_features = model.roi_heads.box_predictor.cls_score.in_features
    model.roi_heads.box_predictor = FastRCNNPredictor(in_features, 2)
    
    try:
        state = torch.load(sciezka_modelu, map_location="cpu")
        model.load_state_dict(state, strict=False)
    except Exception as e:
        print(f"Nie udało się załadować modelu: {e}")
        print("Sprawdź, czy istnieje plik:", sciezka_modelu)
        exit(1)
    
    model.eval()
    return model


def uruchom_bez_gui(
    sciezka_obrazu: str,
    prog_pewnosci=0.5,
    model=None,
    preprocessuj: bool = False,
    ocr_silnik: str | None = None,
):
    """Uruchamia cały potok bez okna graficznego. Zwraca słownik (m.in. tekst_oczyszczony, typ_tablicy, region, ocr_silnik) lub None przy braku detekcji."""
    silnik_ocr = rozwiaz_silnik_ocr(ocr_silnik)
    device = torch.device("cpu")
    if model is None:
        model = wczytaj_model()
    model.to(device)
    detekcja = pobierz_wycinek_tablicy_z_obrazu(sciezka_obrazu, prog_pewnosci=prog_pewnosci, model=model)
    if detekcja is None:
        return None
    wycinek_bgr, _, _ = detekcja
    wynik = uruchom_pipeline_na_wycinku(
        wycinek_bgr, ocr_silnik=ocr_silnik, preprocessuj=preprocessuj
    )
    return {
        "tekst_oczyszczony": wynik["tekst_oczyszczony"],
        "typ_tablicy": wynik["typ_tablicy"],
        "region": wynik["region"],
        "silnik_ocr": wynik["silnik_ocr"],
    }


def uruchom_cli(sciezka_obrazu=None, prog_pewnosci=0.5, show=True, preprocessuj=False, ocr_silnik: str | None = None):
    if sciezka_obrazu is None:
        sciezka_obrazu = wybierz_losowy_obraz()
    
    print(f"Przetwarzamy zdjęcie: {Path(sciezka_obrazu).name}")

    device = torch.device("cpu")
    print("Urządzenie:", device)

    model = wczytaj_model()
    model.to(device)

    detekcja = pobierz_wycinek_tablicy_z_obrazu(sciezka_obrazu, prog_pewnosci=prog_pewnosci, model=model)
    if detekcja is None:
        print(f"Nie znaleziono tablic z pewnością > {prog_pewnosci}")
        return

    wycinek_bgr, (xmin, ymin, xmax, ymax), img_np = detekcja
    silnik_ocr = rozwiaz_silnik_ocr(ocr_silnik)
    wynik = uruchom_pipeline_na_wycinku(
        wycinek_bgr, ocr_silnik=ocr_silnik, preprocessuj=preprocessuj
    )
    tekst_oczyszczony = wynik["tekst_oczyszczony"]
    typ_tablicy = wynik["typ_tablicy"]
    region = wynik["region"]
    info_koloru = wynik["info_koloru"]
    
    print("\n" + "═" * 50)
    print(f"Silnik OCR:             {silnik_ocr}")
    print(f"Rozpoznany tekst:      {tekst_oczyszczony}")
    print(f"Typ tablicy:            {typ_tablicy}")
    print(f"Region:                 {region if region else 'Nieokreślony'}")
    print(f"Kolor tła:              {info_koloru.get('background_desc', '—')}")
    print(f"Kolor znaków:           {info_koloru.get('text_desc', '—')}")
    print("═" * 50 + "\n")
    
    if show:
        fig, ax = plt.subplots(figsize=(12, 8))
        try:
            fig.canvas.manager.set_window_title("Rozpoznawanie tablicy rejestracyjnej")
        except Exception:
            pass
        ax.imshow(img_np)
        
        rect = patches.Rectangle(
            (xmin, ymin), xmax - xmin, ymax - ymin,
            linewidth=3, edgecolor='red', facecolor='none'
        )
        ax.add_patch(rect)
        
        region_display = region if region and "Nieokreślony" not in region else "region nieokreślony"
        ax.set_title(
            f"Numer: {tekst_oczyszczony}   |   Typ: {typ_tablicy}   |   Region: {region_display}   |   OCR: {silnik_ocr}",
            fontsize=12,
        )
        ax.axis("off")
        plt.tight_layout()
        plt.show()


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--image", type=str, default=None, help="Ścieżka do zdjęcia")
    parser.add_argument("--prog_pewnosci", type=float, default=0.5)
    parser.add_argument("--preprocess", action="store_true", help="Czyszczenie obrazu przed OCR")
    parser.add_argument(
        "--ocr",
        type=str,
        default=None,
        choices=["keras", "easyocr", "tesseract", "ensemble"],
        help="Silnik OCR (nadpisuje PLATE_OCR_BACKEND). Domyślnie: env PLATE_OCR_BACKEND lub keras.",
    )
    args = parser.parse_args()

    if args.ocr == "ensemble":
        if args.image is None:
            args.image = wybierz_losowy_obraz()
        model = wczytaj_model()
        detekcja = pobierz_wycinek_tablicy_z_obrazu(args.image, prog_pewnosci=args.prog_pewnosci, model=model)
        if detekcja is None:
            print(f"Nie znaleziono tablic z pewnością > {args.prog_pewnosci}")
            raise SystemExit(0)
        wycinek_bgr, _, _ = detekcja
        wynik = uruchom_pipeline_zespol(wycinek_bgr, preprocessuj=args.preprocess)
        print("\n" + "═" * 50)
        print("Silnik OCR:             ensemble")
        print(f"Zwycięzca:              {wynik.get('zwyciezca_zespolu', '—')}")
        print(f"Rozpoznany tekst:       {wynik.get('tekst_oczyszczony', '')}")
        print(f"Typ tablicy:            {wynik.get('typ_tablicy', '')}")
        print(f"Region:                 {wynik.get('region', '')}")
        print("═" * 50 + "\n")
    else:
        uruchom_cli(
            sciezka_obrazu=args.image,
            prog_pewnosci=args.prog_pewnosci,
            show=True,
            preprocessuj=args.preprocess,
            ocr_silnik=args.ocr,
        )