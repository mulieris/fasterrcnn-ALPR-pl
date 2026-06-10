# Rozpoznawanie polskich tablic rejestracyjnych

Pipeline: **Faster R-CNN** (detekcja) → **OCR** (EasyOCR / keras-ocr / Tesseract) → region i typ tablicy (kolor, `SLOWNIK_REGIONOW`).

Konwencja kodu: **nazwy funkcji i zmiennych projektowych po polsku** (`snake_case`); API bibliotek (PyTorch, COCO) bez zmian.

## Wymagania

- **Python 3.11 lub 3.12** (TensorFlow / keras-ocr: NumPy &lt; 2)
- Wagi detektora: `models/fasterrcnn_polish_plates.pth` (poza Git — patrz `.gitignore`)
- Zbiór testowy: `data/test/`

### Środowisko `.venv_new`

```bash
cd "/Users/kasperka/Desktop/praca dyplomowa"
python3.12 -m venv .venv_new
source .venv_new/bin/activate
pip install -r requirements.txt
```

**Tesseract (system):** `brew install tesseract`  
**OpenCV po EasyOCR:** jeśli `cv2.cvtColor` znika — `pip uninstall -y opencv-python-headless` i `pip install "opencv-python>=4.8,<4.12"`.

## Uruchomienie

```bash
source .venv_new/bin/activate
python gui.py
```

GUI: wybór zdjęcia → **podgląd** → wpis **wzorca** → **Sprawdź** (lub Ensemble) → wynik + **CER/WER**.

CLI:

```bash
python inference.py
python inference.py --image data/test/15731095_jpg.rf.7f12afda35af944f7aa674425af30718.jpg --prog_pewnosci 0.5
python inference.py --ocr ensemble
```

## Ewaluacja OCR (metryki do pracy i GUI)

CSV: `data/eval_ocr_references.csv` (`path`, `reference_plate`).

```bash
python eval_ocr.py --csv data/eval_ocr_references.csv
```

Wyniki:

- `images/ocr_metrics_comparison.png` — wykres porównawczy  
- `images/ocr_metrics.png` — kopia (README / praca)  
- `images/ocr_eval_metrics.csv` — tabela liczbowa  
- `data/ocr_metrics.json` — skrót do paska w GUI  
- `data/przyklady_ocr_wiersze.tex` — fragment tabeli LaTeX (przykłady)
- `data/tabela_ocr_wyniki.tex` — tabela zbiorcza (`python scripts/csv_do_tabeli_ocr_tex.py` po eval)

## Główne moduły (API po polsku)

| Moduł | Rola |
|--------|------|
| `gui.py` — `AplikacjaTablic` | Interfejs, CER/WER vs wzorzec |
| `inference.py` | `pobierz_wycinek_tablicy_z_obrazu`, `uruchom_pipeline_na_wycinku`, `uruchom_pipeline_zespol`, `wczytaj_model` |
| `eval_ocr.py` | `uruchom_ewaluacje`, `cer_dla_probki`, `dopasowanie_dokladne` |
| `train.py` | `ZbiorTablicPolskich`, `trenuj_jedna_epoke`, `ewaluu_model` |
| `ocr/text_utils.py` | `oczysc_tekst_tablicy`, `wspolczynnik_bledu_znakow`, `formatuj_podsumowanie_metryk` |
| `plate_regions.py` | `SLOWNIK_REGIONOW` |

Trening: `python train.py` (20 epok w skrypcie; zapis `models/fasterrcnn_polish_plates.pth`).
