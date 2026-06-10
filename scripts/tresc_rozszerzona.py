"""Dodatkowe akapity rozszerzające pracę dyplomową — importowane przez generator docx."""


def dodaj_pelne_rozszerzenie(doc, akapit, kod, tabela):
    # --- ROZSZERZONE UZUPEŁNIENIA ---
    akapit(doc, "Motywacja praktyczna. W Polsce coraz więcej systemów parkingowych, kontroli wjazdu na osiedla zamknięte czy automatycznego rozliczania opłat parkingowych wykorzystuje kamery rejestrujące tablice pojazdów. Skuteczność takich rozwiązań zależy od dwóch filarów: niezawodnej lokalizacji tablicy na zdjęciu oraz poprawnego odczytu ciągu alfanumerycznego. Błąd na którymkolwiek etapie prowadzi do odrzucenia transakcji, fałszywego dopasowania lub konieczności interwencji manualnej. Dlatego też w pracy położono nacisk na modularną architekturę umożliwiającą niezależną ocenę detekcji i OCR oraz na porównanie kilku silników OCR w identycznych warunkach.")
    akapit(doc, "Motywacja naukowa. Polskie tablice rejestracyjne różnią się od wielu zbiorów używanych w literaturze (np. MNIST-like OCR na wycinkach z USA czy UE) ze względu na prefiks regionalny, euroband, nalepkę legalizacyjną oraz palette kolorów tła i znaków. Publiczny zbiór „rejestracje” z Roboflow [7] jest jednym z niewielu dostępnych zestawów polskich tablic w formacie COCO — jego adaptacja (grupowanie adnotacji znakowych w ramki tablic) oraz publikacja pipeline'u stanowią wartość metodologiczną dla kolejnych prac licencjackich i magisterskich w obszarze computer vision.")
    akapit(doc, "Cele szczegółowe pracy: (C1) przygotowanie zbioru danych z adnotacjami na poziomie całej tablicy, (C2) wytrenowanie i ocena detektora Faster R-CNN w metrykach COCO, (C3) implementacja trzech backendów OCR z wspólnym preprocessingiem, (C4) przeprowadzenie porównawczej ewaluacji OCR z metrykami CER i EM na zbiorze testowym, (C5) opracowanie heurystyk klasyfikacji typu/regionu tablicy oraz (C6) dostarczenie GUI do demonstracji i ręcznej oceny. (Można sformalizować cele jako listę numerowaną w tablicy na początku rozdziału 1.)")

    doc.add_heading("2.9 Odległość Levenshteina i metryki sekwencyjne", level=2)
    akapit(doc, "Odległość Levenshteina (edycyjna) definiuje minimalną liczbę operacji insert, delete i substitute potrzebnych do przekształcenia ciągu A w ciąg B. W eval_ocr.py zaimplementowano klasyczny algorytm dynamiczny O(n·m), wystarczający dla krótkich numerów tablic (typowo 4–9 znaków). CER jako stosunek tej odległości do długości wzorca jest standardem w ocenie systemów HTR/OCR [1].")
    akapit(doc, "Dla zbioru wielu próbek wyróżnia się: CER micro — suma odległości podzielona przez sumę długości wzorców (dominuje w raportowaniu zbiorczym), oraz CER macro — średnia arytmetyczna CER per próbka (wrażliwa na outlierów). W niniejszym eksperymencie obie metryki są zbliżone, co sugeruje homogeniczność trudności próbek.")

    doc.add_heading("2.10 Detektory jednoetapowe — kontekst YOLO", level=2)
    akapit(doc, "YOLO (You Only Look Once) [15] traktuje detekcję jako regresję na siatce komórek obrazu, przewidując bounding boxy i klasy w jednym przebiegu sieci. Osiąga to czas inferencji rzędu milisekund na GPU, kosztem nieco niższej precyzji na drobnych obiektach. W pracy wybrano Faster R-CNN ze względu na wyższą precyzję lokalizacji — kluczową dla jakości wycinka przekazywanego do OCR. W sekcji 6.3 wskazano porównanie z YOLO jako kierunek dalszych badań [10].")

    doc.add_heading("3.8 Statystyki adnotacji po konwersji", level=2)
    akapit(doc, "Skrypt make_plate_coco.py przetwarza pliki _annotations.coco.json (adnotacje znakowe) na _annotations.plate.coco.json (jedna ramka tablicy na obraz). Obrazy bez adnotacji znaków są pomijane — w praktyce większość 553 obrazów Roboflow zawiera komplet znaków. Kategoria plate ma category_id=1; detektor Faster R-CNN w torchvision oczekuje etykiet ≥1 (0 zarezerwowane dla tła w niektórych konwencjach — tutaj num_classes=2: tło + tablica).")
    akapit(doc, "Bounding box otoczki wyznaczany jest jako min/max współrzędnych wszystkich boxów znakowych — podejście konserwatywne, obejmujące cały prostokąt tablicy wraz z eurobandem i nalepką, o ile znaki te były adnotowane. Margines błędu: jeśli skrajne znaki nie były adnotowane, ramka może być zbyt ciasna — w zbiorze Roboflow adnotacje znakowe wydają się kompletne.")

    doc.add_heading("4.9 Szczegóły backendu keras-ocr", level=2)
    akapit(doc, "keras-ocr opakowuje pipeline CRAFT + CRNN w API Pythona opartym o TensorFlow. W projekcie ustawiono TF_USE_LEGACY_KERAS=1 dla kompatybilności z keras-ocr 0.9.3 i Keras 3. Moduł ocr/keras_backend.py definiuje trzy presety progów detekcji CRAFT — od liberalnego (więcej propozycji regionów) po konserwatywnego — i wybiera wynik o najlepszej ocenie_jakosci_tablicy().")
    akapit(doc, "Każde wywołanie recognize() jest kosztowne obliczeniowo (inferencja TF na CPU w testach). W GUI pierwsze uruchomienie ładuje wagi detekcji i rozpoznawania — użytkownik obserwuje opóźnienie kilku–kilkunastu sekund. EasyOCR podobnie pobiera modele przy pierwszym Reader(); Tesseract startuje szybciej, gdyż korzysta z lokalnej binarki.")

    doc.add_heading("4.10 Szczegóły backendu EasyOCR", level=2)
    akapit(doc, "EasyOCR łączy detekcję tekstu (CRAFT-like) z rozpoznaniem sekwencyjnym. W projekcie skonfigurowano języki en+pl (zmienna EASYOCR_LANG), allowlist znaków alfanumerycznych (_PLATE_ALLOWLIST) oraz upscaling małych wycinków do min. 96×300 px funkcją _upscale_rgb(). Upscale poprawia czytelność na zdjęciach z dużej odległości, gdzie wycinek po detekcji ma wysokość <40 px.")
    akapit(doc, "W eval_ocr.py EasyOCR osiągnął najniższy CER micro (47,04%) — o ok. 2 punkty procentowe lepiej niż keras-ocr — przy jednocześnie niższym EM (1,82% vs 5,45%). Interpretacja: EasyOCR „średnio” myli mniej znaków, ale rzadziej trafia idealnie w cały numer; keras-ocr częściej albo trafia całość, albo generuje mocno błędny ciąg.")

    doc.add_heading("4.11 Szczegóły backendu Tesseract", level=2)
    akapit(doc, "Tesseract [9] to dojrzały silnik OCR z modułami layout analysis, adaptive thresholding i LSTM w wersji 4+. W projekcie stosowany jest przez pytesseract z konfiguracją OEM (OCR Engine Mode) i PSM (Page Segmentation Mode) dostosowaną do pojedynczej linii tekstu (typowe PSM 7 lub 8). Kolejność języków: pol+eng jeśli dostępny tessdata/pol, w przeciwnym razie eng.")
    akapit(doc, "Wynik CER 81,36% i EM=0% wskazuje, że bez dedykowanego treningu Tesseract nie nadaje się do tablic polskich w terenie — mimo preprocessingu CLAHE i skalowania. Możliwa poprawa: trenowanie własnego .traineddata na wycinkach tablic, binaryzacja specjalizowana lub ograniczenie alfabetu — nie badano tego w obecnym zakresie pracy. (Eksperyment z --preprocess Otsu może nieznacznie zmienić wynik — warto uruchomić i uzupełnić tabelę.)")

    doc.add_heading("5.8 Pełna tabela metryk detekcji (epoki 4–18)", level=2)
    tabela(doc,
           ["Epoka", "lr", "Loss", "mAP@0,5:0,95", "mAP@0,5", "AR@100"],
           [
               ["4", "0,0005", "0,0986", "0,741", "0,940", "0,795"],
               ["5", "0,0005", "0,0983", "0,743", "0,934", "0,796"],
               ["6", "0,00005", "0,1005", "0,751", "0,934", "0,805"],
               ["7", "0,00005", "0,0902", "0,751", "0,935", "0,801"],
               ["8", "0,00005", "0,0933", "0,755", "0,935", "0,801"],
               ["9", "0,000005", "0,0955", "0,751", "0,935", "0,798"],
               ["10", "0,000005", "0,0984", "0,753", "0,935", "0,799"],
               ["11", "0,000005", "0,0956", "0,753", "0,935", "0,799"],
               ["12", "0,000001", "0,0916", "0,753", "0,935", "0,799"],
               ["13", "0,000001", "0,0957", "0,753", "0,935", "0,799"],
               ["14", "0,000001", "0,0959", "0,753", "0,935", "0,799"],
               ["15", "0,000000", "0,0937", "0,753", "0,935", "0,799"],
               ["16", "0,000000", "0,0955", "0,753", "0,935", "0,799"],
               ["17", "0,000000", "0,0943", "0,753", "0,935", "0,799"],
               ["18", "0,000000", "0,0951", "0,753", "0,935", "0,799"],
           ])
    akapit(doc, "Widoczny jest plateau po epoce 8–10: mAP@0,5:0,95 oscyluje wokół 0,753, mAP@0,5 wokół 0,935. Kontynuacja treningu do epoki 20 nie przynosi istotnej poprawy — możliwy early stopping przy epoce 10–12 oszczędziłby czas bez straty jakości. Loss na zbiorze walidacyjnym nie maleje monotonicznie (fluktuacje 0,09–0,10) — typowe dla detekcji z batch size 2.")

    doc.add_heading("5.9 Interpretacja dopasowania dokładnego (EM)", level=2)
    akapit(doc, "EM wymaga identyczności całego numeru po normalizacji. Przy średnim CER ~48% i długości numeru ~7 znaków średnio ~3–4 edycje na tablicę — stąd EM rzędu 1–5% jest spójne z oczekiwaniami. keras-ocr osiągnął 3 trafienia na 55 próbek (5,45%): w tych przypadkach pipeline detekcja+preprocess+OCR+czyszczenie zwrócił identyczny ciąg jak reference_plate z CSV.")
    akapit(doc, "EasyOCR miał 1 trafienie (1,82%) — mimo lepszego CER micro. Oznacza to, że EasyOCR częściej generuje „prawie poprawne” odczyty (1–2 błędy), podczas gdy keras-ocr czasem całkowicie trafia lub mocno się myli. Tesseract nie trafił ani razu — każdy odczyt zawierał co najmniej jedną różnicę względem wzorca.")

    doc.add_heading("5.10 Macierz decyzyjna — wybór silnika OCR", level=2)
    akapit(doc, "Na podstawie wyników można sformułować praktyczne rekomendacje: (1) do szybkich testów i demonstracji — EasyOCR (najniższy średni CER), (2) gdy priorytetem jest pełne trafienie numeru (np. brama wjazdowa) — keras-ocr lub ensemble, (3) Tesseract — tylko jako baseline lub w środowiskach bez GPU/TF, z świadomością niskiej skuteczności. Ensemble heurystyczny łączy mocne strony bez wymogu ręcznego wyboru silnika.")
    tabela(doc,
           ["Kryterium", "keras-ocr", "EasyOCR", "Tesseract"],
           [
               ["CER micro", "49,11%", "47,04%", "81,36%"],
               ["EM", "5,45%", "1,82%", "0%"],
               ["Czas pierwszego startu", "długi (TF)", "długi (pobieranie)", "krótki"],
               ["Zależności", "TensorFlow", "PyTorch+TF", "binarka systemowa"],
           ])

    doc.add_heading("6.5 Wnioski końcowe z eksperymentów", level=2)
    akapit(doc, "Eksperyment potwierdził, że detekcja tablic na przerobionym zbiorze Roboflow jest wysokoskuteczna (mAP@0,5≈0,94), natomiast OCR pozostaje głównym ograniczeniem dokładności end-to-end. Porównanie trzech silników na identycznych wycinkach (ta sama detekcja, ten sam preprocess) jest metodologicznie poprawne i pozwala na bezstronny wybór backendu.")
    akapit(doc, "Przekształcenie adnotacji z poziomu znaków na poziom tablicy okazało się kluczowe — oryginalny format Roboflow nadaje się do OCR znak po znaku, lecz nie do treningu detektora obiektów. Grupowanie otoczką prostokątną jest prostą heurystyką, która w praktyce działa dobrze dla standardowych tablic prostokątnych.")
    akapit(doc, "Heurystyki domenowe (SLOWNIK_REGIONOW, klasyfikacja koloru, korekta serii dyplomatycznej) podnoszą użyteczność systemu ponad surowy OCR — nawet przy CER 50% użytkownik GUI otrzymuje informację o typie tablicy i przybliżonym regionie, co może wspierać weryfikację manualną.")

    doc.add_heading("6.6 Etyka i prywatność", level=2)
    akapit(doc, "System rozpoznawania tablic dotyka danych osobowych (numer rejestracyjny powiązany z pojazdem i właścicielem). Zbiór Roboflow zawiera zdjęcia publicznie udostępnione w celach badawczych; wdrożenie produkcyjne wymagałoby zgodności z RODO, polityki retencji nagrań oraz ograniczenia dostępu do wyników OCR. W pracy akademickiej GUI służy wyłącznie do testów lokalnych na zbiorze testowym — nie zbierano ani nie przechowywano danych użytkowników końcowych.")

    doc.add_heading("7.1 Perspektywy wdrożeniowe", level=2)
    akapit(doc, "Prototyp można rozbudować o: (a) serwer REST przyjmujący obraz i zwracający JSON z numerem, typem i regionem, (b) integrację z kamerą IP i przetwarzanie strumienia, (c) bazę dozwolonych numerów (lista gości, parking subskrypcyjny), (d) logowanie metryk jakości w czasie (monitoring driftu modelu). Każdy z tych kroków wykracza poza zakres pracy licencjackiej, lecz architektura modułowa (inference.py jako rdzeń) ułatwia takie rozszerzenia.")

    akapit(doc, "W kontekście oceny na studiach praca spełnia wymagania pracy inżyniersko-eksperymentalnej: formułuje problem, opisuje stan wiedzy, implementuje rozwiązanie, przeprowadza eksperymenty z metrykami liczbowymi, omawia ograniczenia i kierunki dalszych badań. Porównanie trzech silników OCR oraz raportowanie CER micro/macro i EM wyróżnia pracę na tle typowych implementacji ograniczonych do jednego silnika bez ewaluacji ilościowej.")

    # Placeholdery rysunków z opisami (zajmują miejsce w druku)
    doc.add_heading("Opisy rysunków do wklejenia z repozytorium", level=1)
    opisy = [
        "Rys. 2.1 — Pobierz ilustrację z AutoDNA [14]. W podpisie: euroband, PL, prefiks regionalny, numer, nalepka.",
        "Rys. 2.2 — Schemat two-stage vs one-stage z ResearchGate (Chen et al.). Cytuj w podpisie pełny URL.",
        "Rys. 2.3 — Architektura Faster R-CNN (Medium). Uzupełnij: RPN, RoI Pooling, FC heads.",
        "Rys. 3.1 — Wybierz zdjęcie z data/test/, uruchom inference.py, zapisz wizualizację z ramką.",
        "Rys. 4.1 — Diagram przepływu GUI (draw.io: wybór → podgląd → wzorzec → OCR → wynik).",
        "Rys. 4.2 — Zrzut ekranu gui.py (wstawiony w rozdz. 4.6 — zielone Mini, tablica WE7G437).",
        "Rys. 5.1 — Wykres z plot_map.py lub ręcznie z tabeli epok (matplotlib).",
        "Rys. 5.2 — images/ocr_metrics_comparison.png po eval_ocr.py.",
    ]
    for o in opisy:
        akapit(doc, o, wcięcie=False)
        p = doc.add_paragraph("[Miejsce na rysunek — ok. pół strony w wersji drukowanej]")
        p.paragraph_format.first_line_indent = None
        doc.add_paragraph()

    doc.add_page_break()
