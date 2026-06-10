"""
GUI — rozpoznawanie tablic.

Ważne:
- NumPy musi być < 2 (keras-ocr / imgaug).
- OCR (w tym pierwsze pobranie wag keras-ocr) działa w osobnym wątku;
  wątek Tkinter tylko co ~120 ms sprawdza kolejkę — okno i pasek postępu
  „żyją”, nawet gdy pobieranie/ładowanie modeli trwa kilka minut.

Uruchomienie: python gui.py
"""
from __future__ import annotations

import logging
import os
import queue
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import numpy as np

if int(np.__version__.split(".")[0]) >= 2:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "NumPy 2.x",
        "keras-ocr wymaga NumPy 1.x.\n\n"
        "W aktywnym venv wykonaj:\n"
        "  pip install \"numpy>=1.24,<2\" \"opencv-python>=4.8,<4.12\"\n\n"
        "Potem ponownie: python gui.py",
    )
    sys.exit(1)


def _ensure_ocr_python_packages() -> None:
    """
    EasyOCR, keras-ocr i pytesseract muszą być w tym samym interpreterze co gui.py.
    Bez tego błąd pojawiałby się dopiero po detekcji (np. „No module named 'pytesseract'”).
    """
    import importlib.util

    checks = (
        ("pytesseract", "pytesseract"),
        ("easyocr", "easyocr"),
        ("keras_ocr", "keras-ocr"),
    )
    missing = [pip for mod, pip in checks if importlib.util.find_spec(mod) is None]
    if not missing:
        return
    root = tk.Tk()
    root.withdraw()
    exe = sys.executable
    missing_line = ", ".join(missing)
    messagebox.showerror(
        "Brak pakietów OCR",
        "Brakuje pakietów pip — wszystkie trzy silniki OCR wymagają ich w tym samym Pythonie:\n"
        f"  {missing_line}\n\n"
        f"Aktywny interpreter:\n{exe}\n\n"
        "Zainstaluj (w katalogu projektu):\n"
        f'  "{exe}" -m pip install -r requirements.txt\n\n'
        "VS Code / Cursor: Command Palette → „Python: Select Interpreter” → wybierz:\n"
        "  .venv_new/bin/python\n"
        "(tak jest ustawione w .vscode/settings.json — zob. też README.md).",
    )
    sys.exit(1)


_ensure_ocr_python_packages()

import matplotlib

matplotlib.use("TkAgg")

import matplotlib.patches as patches
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
from PIL import Image

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

from detector_metrics import formatuj_linie_metryk_detektora, wczytaj_metryki_detektora
from ocr_eval_metrics import formatuj_linie_metryk_ocr, wczytaj_metryki_ewaluacji_ocr
from inference import (
    pobierz_wycinek_tablicy_z_obrazu,
    wczytaj_model,
    wybierz_losowy_obraz,
    uruchom_pipeline_zespol,
    uruchom_pipeline_na_wycinku,
)
from ocr.text_utils import formatuj_podsumowanie_metryk

log = logging.getLogger(__name__)

# Pojedyncze silniki — wybór z listy. Ensemble osobno (przycisk).
OCR_SINGLE_CHOICES = [
    ("EasyOCR", "easyocr"),
    ("keras-ocr", "keras"),
    ("Tesseract", "tesseract"),
]
ENSEMBLE_LABEL = "Ensemble (3 OCR)"
ENSEMBLE_BACKEND = "ensemble"

OCR_POLL_MS = 120
OCR_TIMEOUT_SEC = 900


def _katalog_glowny_projektu() -> str:
    return os.path.dirname(os.path.abspath(__file__))


class AplikacjaTablic(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Rozpoznawanie tablicy rejestracyjnej — wybór OCR")
        self.geometry("1100x820")
        self.minsize(900, 650)

        self._model = None
        self._model_lock = threading.Lock()
        self._current_path: str | None = None
        self._worker_busy = False
        self._job_started_at = 0.0
        self._ocr_queue: queue.Queue | None = None
        self._ocr_deadline = 0.0
        self._ocr_meta: dict | None = None
        self._ostatnia_hipoteza: str = ""

        self._build_ui()
        self.after(400, self._rozgrzej_detekcje_w_tle)

    def _build_ui(self):
        top = ttk.Frame(self, padding=8)
        top.pack(side=tk.TOP, fill=tk.X)

        ttk.Label(top, text="Silnik OCR:").pack(side=tk.LEFT, padx=(0, 6))
        self._ocr_var = tk.StringVar(value="EasyOCR")
        self._ocr_combo = ttk.Combobox(
            top,
            textvariable=self._ocr_var,
            values=[lbl for lbl, _ in OCR_SINGLE_CHOICES],
            state="readonly",
            width=22,
        )
        self._ocr_combo.pack(side=tk.LEFT, padx=(0, 12))
        self._ocr_combo.bind("<<ComboboxSelected>>", lambda _e: self._odswiez_etykiety_metryk())

        ttk.Button(top, text="Wybierz zdjęcie…", command=self._pick_file).pack(side=tk.LEFT, padx=4)
        ttk.Button(top, text="Losowe z data/test", command=self._pick_random).pack(side=tk.LEFT, padx=4)
        self._go_btn = ttk.Button(top, text="Sprawdź", command=self._sprawdz)
        self._go_btn.pack(side=tk.LEFT, padx=4)
        self._go_ensemble_btn = ttk.Button(
            top,
            text=ENSEMBLE_LABEL,
            command=self._sprawdz_ensemble,
        )
        self._go_ensemble_btn.pack(side=tk.LEFT, padx=4)

        self._prog = ttk.Progressbar(top, mode="indeterminate", length=140)
        self._prog.pack(side=tk.LEFT, padx=8)

        self._status = ttk.Label(
            top,
            text="Ładowanie detekcji w tle… (EasyOCR domyślnie — mniej „zawieszeń” przy pierwszym uruchomieniu)",
            wraplength=400,
        )
        self._status.pack(side=tk.LEFT, padx=(8, 0))

        metrics_row = ttk.Frame(self, padding=(8, 2))
        metrics_row.pack(side=tk.TOP, fill=tk.X)
        self._metrics_label = ttk.Label(
            metrics_row,
            text="",
            wraplength=1020,
            font=("TkDefaultFont", 9),
            foreground="#363636",
        )
        self._metrics_label.pack(side=tk.TOP, anchor="w")
        self._ocr_metrics_label = ttk.Label(
            metrics_row,
            text="",
            wraplength=1020,
            font=("TkDefaultFont", 9),
            foreground="#204a70",
        )
        self._ocr_metrics_label.pack(side=tk.TOP, anchor="w", pady=(2, 0))
        self._odswiez_etykiety_metryk()

        self._path_label = ttk.Label(self, text="", padding=(8, 4))
        self._path_label.pack(side=tk.TOP, fill=tk.X)

        ref_frame = ttk.LabelFrame(self, text="Wzorzec do oceny (CER + WER)", padding=(8, 6))
        ref_frame.pack(side=tk.TOP, fill=tk.X, padx=8, pady=(0, 4))
        ref_row = ttk.Frame(ref_frame)
        ref_row.pack(side=tk.TOP, fill=tk.X)
        ttk.Label(ref_row, text="Poprawna rejestracja:").pack(side=tk.LEFT, padx=(0, 8))
        self._zmienna_wzorzec = tk.StringVar(value="")
        self._ref_entry = ttk.Entry(ref_row, textvariable=self._zmienna_wzorzec, width=40)
        self._ref_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self._wer_label = ttk.Label(
            ref_frame,
            text="CER / WER: — (po „Sprawdź” pojawi się odczyt, CER = błędy w znakach, WER słowny tylko przy wielu tokenach).",
            wraplength=1000,
            font=("TkDefaultFont", 9),
            justify=tk.LEFT,
        )
        self._wer_label.pack(side=tk.TOP, anchor="w", pady=(6, 0))
        self._zmienna_wzorzec.trace_add("write", lambda *_: self._odswiez_etykiete_metryk())
        self._odswiez_etykiete_metryk()

        self._fig = Figure(figsize=(10, 6.5), dpi=100)
        self._ax = self._fig.add_subplot(111)
        self._canvas = FigureCanvasTkAgg(self._fig, master=self)
        self._canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=8, pady=(0, 8))

        self._ax.text(
            0.5,
            0.5,
            "1) Wybierz zdjęcie — pojawi się podgląd.\n"
            "2) Wpisz poprawną rejestrację w polu wzoru.\n"
            "3) „Sprawdź” (jeden silnik) albo „Ensemble (3 OCR)” — wtedy startuje detekcja i OCR.\n"
            "Pasek obok obraca się podczas pracy; pierwsze uruchomienie keras/EasyOCR może pobierać modele.",
            ha="center",
            va="center",
            transform=self._ax.transAxes,
            fontsize=10,
            color="#555",
        )
        self._ax.axis("off")
        self._fig.tight_layout()
        self._canvas.draw()

    def _id_silnika_ocr(self) -> str:
        label = self._ocr_var.get()
        for lbl, bid in OCR_SINGLE_CHOICES:
            if lbl == label:
                return bid
        return "easyocr"

    def _odswiez_etykiete_metryk(self) -> None:
        ref = (self._zmienna_wzorzec.get() or "").strip()
        if not ref and not (self._ostatnia_hipoteza or "").strip():
            self._wer_label.configure(
                text="CER / WER: — (po „Sprawdź” zobaczysz CER i ewent. WER względem wzoru)."
            )
            return
        if not ref:
            self._wer_label.configure(
                text="CER / WER: — (wpisz poprawną rejestrację w polu powyżej przed „Sprawdź”)."
            )
            return
        self._wer_label.configure(text=formatuj_podsumowanie_metryk(ref, self._ostatnia_hipoteza or ""))

    def _odswiez_etykiety_metryk(self) -> None:
        root = _katalog_glowny_projektu()
        self._metrics_label.configure(text=formatuj_linie_metryk_detektora(wczytaj_metryki_detektora(root)))
        ocr_data = wczytaj_metryki_ewaluacji_ocr(root)
        id_silnika = self._id_silnika_ocr()
        self._ocr_metrics_label.configure(
            text=formatuj_linie_metryk_ocr(ocr_data, id_silnika)
        )

    def _etykieta_silnika_ocr(self, silnik: str) -> str:
        if silnik == ENSEMBLE_BACKEND:
            return ENSEMBLE_LABEL
        for lbl, bid in OCR_SINGLE_CHOICES:
            if bid == silnik:
                return lbl
        return silnik

    def _pokaz_podglad(self, path: str) -> None:
        """Podgląd pełnego zdjęcia — bez detekcji; OCR dopiero po „Sprawdź”."""
        self._ax.clear()
        err_msg = None
        try:
            img = np.array(Image.open(path).convert("RGB"))
            self._ax.imshow(img)
            self._ax.set_title(
                "Wpisz poprawną rejestrację w polu wzorców, potem kliknij „Sprawdź” lub Ensemble.",
                fontsize=10,
                color="#333",
            )
        except Exception as e:
            err_msg = str(e)
            self._ax.text(
                0.5,
                0.5,
                f"Nie udało się wczytać pliku.\n{err_msg}",
                ha="center",
                va="center",
                transform=self._ax.transAxes,
                fontsize=10,
                color="darkred",
            )
            self._ax.set_title("Błąd wczytywania", fontsize=10, color="darkred")
        self._ax.axis("off")
        self._fig.tight_layout()
        self._canvas.draw()
        self._ostatnia_hipoteza = ""
        self._odswiez_etykiete_metryk()
        if err_msg:
            self._status.configure(text="Błąd odczytu pliku (ścieżka w nagłówku).")
        else:
            self._status.configure(
                text="Zdjęcie w oknie — wpisz wzorzec, potem „Sprawdź” (lub Ensemble)."
            )

    def _pick_file(self):
        path = filedialog.askopenfilename(
            title="Wybierz zdjęcie",
            filetypes=[
                ("Obrazy", "*.jpg *.jpeg *.png *.webp *.bmp"),
                ("Wszystkie", "*.*"),
            ],
        )
        if path:
            self._current_path = path
            self._path_label.configure(text=path)
            self._zmienna_wzorzec.set("")
            self._pokaz_podglad(path)

    def _pick_random(self):
        try:
            p = wybierz_losowy_obraz(os.path.join(_katalog_glowny_projektu(), "data", "test"))
        except SystemExit:
            messagebox.showerror("Błąd", "Folder data/test nie istnieje lub jest pusty.")
            return
        self._current_path = p
        self._path_label.configure(text=p)
        self._zmienna_wzorzec.set("")
        self._pokaz_podglad(p)

    def _rozgrzej_detekcje_w_tle(self):
        def load():
            t0 = time.time()
            try:
                import torch

                torch.set_num_threads(max(1, min(4, os.cpu_count() or 4)))
                with self._model_lock:
                    if self._model is None:
                        self._model = wczytaj_model()
                    self._model.eval()
                dt = time.time() - t0
                self.after(
                    0,
                    lambda: self._status.configure(
                        text=f"Detekcja gotowa ({dt:.1f} s). Wybierz zdjęcie, wpisz wzór, „Sprawdź”."
                    ),
                )
            except Exception as e:
                log.exception("warmup")
                self.after(0, lambda: self._status.configure(text=f"Błąd detekcji: {e}"))

        threading.Thread(target=load, daemon=True).start()

    def _rysuj_samo_wykrycie(self, img_np, xmin, ymin, xmax, ymax, ocr_label: str):
        self._ax.clear()
        self._ax.imshow(img_np)
        self._ax.add_patch(
            patches.Rectangle(
                (xmin, ymin), xmax - xmin, ymax - ymin,
                linewidth=3, edgecolor="red", facecolor="none",
            )
        )
        self._ax.set_title(
            f"Tablica wykryta — OCR ({ocr_label}) w osobnym wątku (pasek = trwa praca)…",
            fontsize=10,
        )
        self._ax.axis("off")
        self._fig.tight_layout()
        self._canvas.draw()

    def _sprawdz(self):
        self._sprawdz_z_silnikiem(self._id_silnika_ocr())

    def _sprawdz_ensemble(self):
        self._sprawdz_z_silnikiem(ENSEMBLE_BACKEND)

    def _sprawdz_z_silnikiem(self, silnik: str):
        path = self._current_path
        if not path:
            messagebox.showinfo("Info", "Najpierw wybierz zdjęcie lub „Losowe z data/test”.")
            return
        ref = (self._zmienna_wzorzec.get() or "").strip()
        if not ref:
            messagebox.showinfo(
                "Wzorzec",
                "Najpierw wpisz poprawną rejestrację w sekcji wzorców, "
                "potem kliknij „Sprawdź”.",
            )
            return
        if self._worker_busy:
            return

        path = os.path.abspath(path)
        if not os.path.isfile(path):
            messagebox.showerror("Błąd", f"Brak pliku: {path}")
            return

        ocr_label = self._etykieta_silnika_ocr(silnik)

        self._worker_busy = True
        self._job_started_at = time.time()
        self._go_btn.configure(state=tk.DISABLED)
        self._go_ensemble_btn.configure(state=tk.DISABLED)
        self._status.configure(text="Detekcja tablicy (PyTorch) w tle…")
        self.update_idletasks()

        def detect_only():
            err = None
            detekcja = None
            try:
                import torch

                torch.set_num_threads(max(1, min(4, os.cpu_count() or 4)))
                with self._model_lock:
                    if self._model is None:
                        self._model = wczytaj_model()
                    self._model.eval()
                    model = self._model
                detekcja = pobierz_wycinek_tablicy_z_obrazu(path, prog_pewnosci=0.5, model=model)
            except Exception as e:
                err = e

            if err is not None:
                self.after(0, lambda e=err: self._zakoncz_blad_modelu(e))
                return
            if detekcja is None:
                self.after(0, lambda p=path: self._zakoncz_brak_detekcji(p))
                return

            wycinek_bgr, (xmin, ymin, xmax, ymax), img_np = detekcja
            crop_copy = np.ascontiguousarray(wycinek_bgr.copy())
            img_copy = np.ascontiguousarray(img_np.copy())
            self.after(
                0,
                lambda: self._uruchom_watek_ocr(
                    crop_copy, xmin, ymin, xmax, ymax, img_copy, silnik, ocr_label
                ),
            )

        threading.Thread(target=detect_only, daemon=True).start()

    def _uruchom_watek_ocr(
        self,
        wycinek_bgr,
        xmin,
        ymin,
        xmax,
        ymax,
        img_np,
        silnik: str,
        ocr_label: str,
    ):
        self._rysuj_samo_wykrycie(img_np, xmin, ymin, xmax, ymax, ocr_label)
        self._status.configure(
            text=f"OCR ({ocr_label}) — trwa (pierwszy keras może pobierać pliki ~100MB+; pasek się rusza)…"
        )
        self._prog.start(14)
        self.update_idletasks()

        self._ocr_queue = queue.Queue(maxsize=1)
        self._ocr_deadline = time.time() + OCR_TIMEOUT_SEC
        self._ocr_meta = {
            "ocr_label": ocr_label,
            "img_np": img_np,
            "xmin": xmin,
            "ymin": ymin,
            "xmax": xmax,
            "ymax": ymax,
            "t0": time.time(),
        }

        def ocr_work():
            try:
                if silnik == ENSEMBLE_BACKEND:
                    wynik = uruchom_pipeline_zespol(wycinek_bgr, preprocessuj=False)
                else:
                    wynik = uruchom_pipeline_na_wycinku(
                        wycinek_bgr, ocr_silnik=silnik, preprocessuj=False
                    )
                self._ocr_queue.put(("ok", wynik, time.time()))
            except Exception as e:
                self._ocr_queue.put(("err", e, time.time()))

        threading.Thread(target=ocr_work, daemon=True).start()
        self.after(OCR_POLL_MS, self._odpytaj_wynik_ocr)

    def _odpytaj_wynik_ocr(self):
        meta = self._ocr_meta
        q = self._ocr_queue
        if meta is None or q is None:
            self._zatrzymaj_pasek()
            self._zwolnij_worker()
            return

        if time.time() > self._ocr_deadline:
            self._zatrzymaj_pasek()
            self._zakoncz_blad_ocr(
                TimeoutError(
                    f"Przekroczono {OCR_TIMEOUT_SEC}s — przerwano. "
                    "Spróbuj EasyOCR albo sprawdź internet przy pierwszym keras-ocr."
                ),
                meta["ocr_label"],
                meta["img_np"],
                meta["xmin"],
                meta["ymin"],
                meta["xmax"],
                meta["ymax"],
            )
            self._ocr_meta = None
            self._ocr_queue = None
            self._zwolnij_worker()
            return

        try:
            kind, payload, t1 = q.get_nowait()
        except queue.Empty:
            self.after(OCR_POLL_MS, self._odpytaj_wynik_ocr)
            return

        self._zatrzymaj_pasek()
        ocr_label = meta["ocr_label"]
        img_np = meta["img_np"]
        xmin, ymin, xmax, ymax = meta["xmin"], meta["ymin"], meta["xmax"], meta["ymax"]
        dt = t1 - meta["t0"]
        self._ocr_meta = None
        self._ocr_queue = None

        if kind == "ok":
            self._zakoncz_sukces(payload, ocr_label, extra_seconds=dt)
        else:
            self._zakoncz_blad_ocr(payload, ocr_label, img_np, xmin, ymin, xmax, ymax)
        self._zwolnij_worker()

    def _zatrzymaj_pasek(self):
        try:
            self._prog.stop()
        except tk.TclError:
            pass

    def _zwolnij_worker(self):
        self._worker_busy = False
        self._go_btn.configure(state=tk.NORMAL)
        self._go_ensemble_btn.configure(state=tk.NORMAL)

    def _zakoncz_blad_modelu(self, e: Exception):
        self._zatrzymaj_pasek()
        self._zwolnij_worker()
        messagebox.showerror("Błąd modelu detekcji", str(e))
        self._status.configure(text="Błąd ładowania / detekcji.")

    def _zakoncz_brak_detekcji(self, path: str):
        self._zatrzymaj_pasek()
        self._zwolnij_worker()
        self._ax.clear()
        try:
            self._ax.imshow(np.array(Image.open(path).convert("RGB")))
        except Exception:
            pass
        self._ax.set_title("Nie wykryto tablicy.", color="darkred")
        self._ax.axis("off")
        self._fig.tight_layout()
        self._canvas.draw()
        self._ostatnia_hipoteza = ""
        self._odswiez_etykiete_metryk()
        self._status.configure(text="Brak detekcji tablicy.")

    def _zakoncz_blad_ocr(self, e: Exception, ocr_label: str, img_np, xmin, ymin, xmax, ymax):
        err_short = str(e)
        if len(err_short) > 120:
            err_short = err_short[:117] + "…"
        self._ax.clear()
        self._ax.imshow(img_np)
        self._ax.add_patch(
            patches.Rectangle(
                (xmin, ymin), xmax - xmin, ymax - ymin,
                linewidth=3, edgecolor="orange", facecolor="none",
            )
        )
        self._ax.set_title(
            f"Błąd OCR ({ocr_label}): {err_short}",
            fontsize=10,
            color="darkred",
        )
        self._ax.axis("off")
        self._fig.tight_layout()
        self._canvas.draw()
        self._ostatnia_hipoteza = ""
        self._odswiez_etykiete_metryk()
        messagebox.showerror(
            "Błąd OCR",
            f"{e}\n\n"
            "NumPy<2, łatka keras-ocr (Dense), binarka Tesseract; pierwszy raz — pobieranie modeli.",
        )
        self._status.configure(text="Błąd OCR.")

    def _zakoncz_sukces(self, wynik: dict, ocr_label: str, extra_seconds: float = 0.0):
        tekst_oczyszczony = wynik["tekst_oczyszczony"]
        typ_tablicy = wynik["typ_tablicy"]
        region = wynik["region"]
        ensemble_suffix = ""
        if wynik.get("silnik_ocr") == "ensemble":
            winner = wynik.get("zwyciezca_zespolu", "")
            if winner:
                winner_label = self._etykieta_silnika_ocr(winner)
                ensemble_suffix = f" (winner: {winner_label})"
        if not region or "Nieokreślony" in region:
            region_show = "region nieokreślony"
        else:
            region_show = region
        self._ostatnia_hipoteza = tekst_oczyszczony or ""
        self._odswiez_etykiete_metryk()
        self._ax.set_title(
            f"Numer: {tekst_oczyszczony or '—'}  |  Typ: {typ_tablicy}  |  Region: {region_show}  |  OCR: {ocr_label}{ensemble_suffix}",
            fontsize=11,
            color="black",
        )
        self._canvas.draw()
        total = time.time() - self._job_started_at
        details = wynik.get("szczegoly_zespolu") or []
        detail_line = ""
        if details:
            pieces = []
            for d in details:
                b = self._etykieta_silnika_ocr(d.get("silnik_ocr", ""))
                txt = (d.get("tekst_oczyszczony") or "—")
                pieces.append(f"{b}: {txt}")
            detail_line = " | " + " ; ".join(pieces[:3])
        self._status.configure(
            text=f"Gotowe — {ocr_label}{ensemble_suffix} (OCR: {extra_seconds:.1f}s; razem: {total:.1f}s){detail_line}"
        )


def main():
    os.chdir(_katalog_glowny_projektu())
    logging.basicConfig(level=logging.INFO)
    plt.rcParams["font.size"] = 10
    app = AplikacjaTablic()
    app.mainloop()


if __name__ == "__main__":
    main()

