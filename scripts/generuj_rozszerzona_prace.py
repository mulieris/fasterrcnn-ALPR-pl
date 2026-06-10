#!/usr/bin/env python3
"""Generuje rozszerzoną wersję pracy dyplomowej (docx) na pulpicie."""
from pathlib import Path

from docx import Document
from docx.shared import Pt, Cm, RGBColor, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.enum.style import WD_STYLE_TYPE

OUTPUT = Path("/Users/kasperka/Desktop/zaktualizowana-praca-dyplomowa.docx")
KORZEN_PROJEKTU = Path(__file__).resolve().parents[1]
SCIEZKA_GUI = KORZEN_PROJEKTU / "images" / "gui_zrzut_ekranu.png"
SCIEZKI_GUI_FALLBACK = [
    SCIEZKA_GUI,
    Path("/Users/kasperka/.cursor/projects/Users-kasperka-Desktop-praca-dyplomowa/assets/Zrzut_ekranu_2026-06-6_o_16.45.28-7a7b78e3-7071-4405-b237-01ecea0716c7.png"),
]

# Import rozszerzonej treści (ten sam katalog co skrypt)
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tresc_rozszerzona import dodaj_pelne_rozszerzenie


def ustaw_style(doc: Document) -> None:
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Times New Roman"
    font.size = Pt(12)
    pf = style.paragraph_format
    pf.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    pf.space_after = Pt(6)
    pf.first_line_indent = Cm(1.25)

    for level in range(1, 4):
        nazwa = f"Heading {level}"
        if nazwa in doc.styles:
            h = doc.styles[nazwa]
            h.font.name = "Times New Roman"
            h.font.bold = True
            h.font.color.rgb = RGBColor(0, 0, 0)
            h.paragraph_format.first_line_indent = Cm(0)
            if level == 1:
                h.font.size = Pt(14)
                h.paragraph_format.space_before = Pt(18)
            elif level == 2:
                h.font.size = Pt(13)
                h.paragraph_format.space_before = Pt(12)
            else:
                h.font.size = Pt(12)
                h.paragraph_format.space_before = Pt(10)


def akapit(doc, tekst, wcięcie=True, wyrownanie=None):
    p = doc.add_paragraph(tekst)
    if not wcięcie:
        p.paragraph_format.first_line_indent = Cm(0)
    if wyrownanie:
        p.alignment = wyrownanie
    return p


def kod(doc, linie: str):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.left_indent = Cm(1)
    run = p.add_run(linie)
    run.font.name = "Courier New"
    run.font.size = Pt(10)


def tabela(doc, naglowki, wiersze):
    t = doc.add_table(rows=1 + len(wiersze), cols=len(naglowki))
    t.style = "Table Grid"
    for i, h in enumerate(naglowki):
        t.rows[0].cells[i].text = h
    for r, row in enumerate(wiersze, 1):
        for c, val in enumerate(row):
            t.rows[r].cells[c].text = str(val)
    doc.add_paragraph()


def wstaw_rysunek(doc, sciezka: Path, podpis: str, szerokosc_cm: float = 15.5):
    """Wstawia obraz wyśrodkowany z podpisem (źródło własne)."""
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    run = p.add_run()
    run.add_picture(str(sciezka), width=Cm(szerokosc_cm))
    cap = doc.add_paragraph(podpis)
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.first_line_indent = Cm(0)
    for r in cap.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)
    doc.add_paragraph()


def znajdz_zrzut_gui() -> Path:
    import shutil
    for sciezka in SCIEZKI_GUI_FALLBACK:
        if sciezka.is_file():
            if sciezka != SCIEZKA_GUI:
                SCIEZKA_GUI.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(sciezka, SCIEZKA_GUI)
            return SCIEZKA_GUI if SCIEZKA_GUI.is_file() else sciezka
    raise FileNotFoundError("Brak zrzutu ekranu GUI — oczekiwano images/gui_zrzut_ekranu.png")


def strona_tytulowa(doc):
    for _ in range(4):
        doc.add_paragraph()
    akapit(doc, "Katolicki Uniwersytet Lubelski Jana Pawła II", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "Wydział Filozofii", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "Instytut Filozofii", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "Sztuczna inteligencja, studia stacjonarne I stopnia", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()
    akapit(doc, "Ewelina Kasprowicz", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "Nr albumu: 162337", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()
    akapit(doc, "Zastosowanie modelu Faster R-CNN i technik OCR\nw systemie rozpoznawania polskich tablic rejestracyjnych", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()
    akapit(doc, "Praca licencjacka", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "napisana na seminarium", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "Metody i zastosowania uczenia maszynowego", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    akapit(doc, "pod kierunkiem dr hab. inż. Krzysztofa Pancerza, prof. KUL", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_paragraph()
    akapit(doc, "Lublin 2026", wcięcie=False, wyrownanie=WD_ALIGN_PARAGRAPH.CENTER)
    doc.add_page_break()


def spis_tresci(doc):
    doc.add_heading("Spis treści", level=1)
    pozycje = [
        "1 Wprowadzenie",
        "2 Podstawy teoretyczne",
        "  2.1 Tablice rejestracyjne w Polsce",
        "  2.2 Systemy ANPR/ALPR",
        "  2.3 Optyczne rozpoznawanie znaków (OCR)",
        "  2.4 Detekcja obiektów",
        "  2.5 Model Faster R-CNN",
        "  2.6 Metody oceny jakości",
        "  2.7 Przestrzeń barw HSV i wzmocnienie kontrastu (CLAHE)",
        "3 Zbiór danych i przygotowanie",
        "  3.1 Źródło danych Roboflow",
        "  3.2 Podział danych",
        "  3.3 Format i kolory polskich tablic rejestracyjnych",
        "  3.4 Przerobienie adnotacji",
        "  3.5 Procedura weryfikacji etykiet OCR",
        "  3.6 Metryki oceny detekcji",
        "4 Projekt i implementacja systemu",
        "  4.1 Architektura rozwiązania",
        "  4.2 Moduł detekcji tablic",
        "  4.3 Moduł OCR — trzy silniki i ensemble",
        "  4.4 Identyfikacja regionu oraz typu tablicy",
        "  4.5 Implementacja kodu — przegląd plików",
        "  4.6 Graficzny interfejs użytkownika",
        "  4.7 Metryki błędu odczytu: CER i słowny WER",
        "5 Eksperymenty i wyniki",
        "  5.1 Konfiguracja eksperymentalna",
        "  5.2 Wyniki detekcji tablic",
        "  5.3 Porównanie trzech silników OCR",
        "  5.4 Wyniki end-to-end i ensemble",
        "  5.5 Analiza błędów",
        "6 Dyskusja",
        "  6.1 Interpretacja wyników",
        "  6.2 Ograniczenia",
        "  6.3 Propozycje dalszych badań",
        "7 Podsumowanie",
        "Bibliografia",
    ]
    for p in pozycje:
        akapit(doc, p, wcięcie=False)
    doc.add_page_break()


def rozdzial_1(doc):
    doc.add_heading("Rozdział 1", level=1)
    doc.add_heading("Wprowadzenie", level=1)
    akapit(doc, "Systemy automatycznego rozpoznawania tablic rejestracyjnych (Automatic Number Plate Recognition — ANPR, synonimicznie ALPR — Automatic License Plate Recognition) stanowią jeden z fundamentalnych elementów nowoczesnych rozwiązań w dziedzinie inteligentnego transportu. Umożliwiają one szybkie, bezkontaktowe pozyskanie informacji identyfikującej pojazd na podstawie analizy obrazu, znajdując zastosowanie w monitoringu ruchu drogowego, systemach kontroli dostępu, automatycznym poborze opłat drogowych, egzekwowaniu przepisów oraz w zaawansowanej analityce transportowej [4].")
    akapit(doc, "W realiach polskich zadanie to nabiera specyficznego wymiaru. Obowiązujący system tablic rejestracyjnych łączy identyfikator indywidualny pojazdu z kodem regionalnym (województwo i powiat) zakodowanym w początkowej części ciągu alfanumerycznego. Dodatkowo zróżnicowana kolorystyka tła i znaków — od standardowego białego poprzez jasnozielone (bezemisyjne), żółte (zabytkowe), po czerwone na białym lub żółtym tle (tymczasowe i sportowe) — stanowi istotną cechę pozwalającą na wstępną klasyfikację typu pojazdu i jego przeznaczenia. Właściwe rozpoznanie koloru tła rozszerza zatem funkcjonalność systemu poza sam odczyt numeru rejestracyjnego, umożliwiając wnioskowanie o charakterze pojazdu (ekologiczny, zabytkowy, tymczasowy, służbowy czy sportowy).")
    akapit(doc, "Niniejsza praca ma charakter inżynierski z wyraźnymi elementami eksperymentalno-badawczymi. Przedstawia projekt, implementację oraz empiryczną ocenę systemu rozpoznawania polskich tablic rejestracyjnych w architekturze end-to-end, integrującego detekcję obiektu przy użyciu modelu Faster R-CNN [6] z modułem optycznego rozpoznawania znaków (OCR) oraz analizą koloru tła tablicy. Głównym celem pracy jest ocena skuteczności wybranego podejścia na rzeczywistym polskim zbiorze danych oraz porównanie trzech silników OCR pod kątem dokładności znakowej i dopasowania dokładnego całego numeru.")
    akapit(doc, "Wykorzystano publiczny dataset „rejestracje” z platformy Roboflow Universe [7] (https://universe.roboflow.com/rejestracje/rejestracje-ilr8z), zforkowany i poddany modyfikacjom przez autorkę. Oryginalne adnotacje, ograniczające się do oznaczania pojedynczych znaków alfanumerycznych, zostały ręcznie przekształcone w bounding boxy obejmujące cały obszar tablicy rejestracyjnej — zmiana ta umożliwiła nie tylko poprawę detekcji w warunkach rzeczywistych, lecz także analizę koloru tła jako dodatkowej cechy klasyfikacyjnej.")
    akapit(doc, "Zakres pracy obejmuje: (1) analizę źródeł oraz wykorzystywanych bibliotek i frameworków, (2) przygotowanie i modyfikację zbioru danych, (3) implementację systemu w środowisku PyTorch [5] z dostosowaniami do systemu macOS (backend MPS), (4) przeprowadzenie serii eksperymentów treningowych i ewaluacyjnych, w tym porównanie silników keras-ocr, EasyOCR i Tesseract [8, 9], (5) interpretację uzyskanych wyników wraz z analizą typowych błędów.")
    akapit(doc, "Struktura pracy jest następująca. Rozdział 2 przedstawia podstawy teoretyczne: system tablic w Polsce, architekturę ANPR, metody OCR i detekcji obiektów, model Faster R-CNN oraz metryki oceny. Rozdział 3 opisuje zbiór danych i procedury przygotowania adnotacji. Rozdział 4 omawia projekt i implementację poszczególnych modułów. Rozdział 5 zawiera wyniki eksperymentów — detekcji, OCR i łańcucha end-to-end. Rozdział 6 stanowi dyskusję i ograniczenia, a rozdział 7 — podsumowanie. (Można tu jeszcze dodać krótką tabelę celów badawczych i hipotez, np. H1: detektor osiągnie mAP@0,5 > 0,9; H2: silniki głębokie przewyższą Tesseract na tym samym wycinku.)")
    doc.add_page_break()


def rozdzial_2(doc):
    doc.add_heading("Rozdział 2", level=1)
    doc.add_heading("Podstawy teoretyczne", level=1)

    doc.add_heading("2.1 Tablice rejestracyjne w Polsce", level=2)
    akapit(doc, "System tablic rejestracyjnych stosowany w Polsce charakteryzuje się standaryzowaną strukturą i typografią. Aktualnie obowiązujące tablice składają się z ciągu alfanumerycznego, w którym pierwsza litera oznacza województwo, natomiast kolejne jedna lub dwie litery oznaczają odpowiednio powiat lub miasto na prawach powiatu. Pozostała część tablicy stanowi identyfikator pojazdu. Standaryzacja obejmuje kroje pisma, proporcje znaków, odstępy, kolorystykę oraz elementy dodatkowe, takie jak niebieski pas z flagą Unii Europejskiej i oznaczeniem państwa „PL”.")
    akapit(doc, "Rysunek 2.1 ilustruje strukturę polskiej tablicy rejestracyjnej wraz z oznaczeniem elementów składowych: euroband, symbol państwa, wyróżnik województwa i powiatu, numer identyfikacyjny pojazdu oraz nalepka legalizacyjna.")
    akapit(doc, "Źródło ilustracji: https://www.autodna.pl/blog/wp-content/uploads/2021/11/tablice-rejestracyjne-w-polsce-oznaczenia.jpg (materiał edukacyjny AutoDNA, dostęp: 2026). (W wersji drukowanej należy wkleić rysunek z podpisem i pełnym odwołaniem bibliograficznym do źródła graficznego.)")

    doc.add_heading("2.2 Systemy ANPR/ALPR", level=2)
    akapit(doc, "Systemy ANPR oraz ALPR umożliwiają automatyczne pozyskiwanie symbolicznej reprezentacji tablicy rejestracyjnej z obrazu lub sekwencji wideo. Stanowią one jeden z podstawowych elementów inteligentnych systemów transportowych (ITS), znajdując zastosowanie w monitoringu ruchu drogowego, egzekwowaniu przepisów, systemach poboru opłat, kontroli dostępu oraz analityce transportowej.")
    akapit(doc, "W literaturze przedmiotu klasyczny schemat przetwarzania ANPR/ALPR jest najczęściej opisywany jako trzystopniowy pipeline [4]: (1) detekcja tablicy rejestracyjnej — lokalizacja i wyodrębnienie regionu tablicy z obrazu wejściowego, (2) rozpoznawanie znaków (OCR) — identyfikacja poszczególnych znaków alfanumerycznych, (3) post-processing wraz z walidacją — korekcja błędów, dopasowanie do reguł formatu tablicy oraz ewentualna weryfikacja w bazie danych.")
    akapit(doc, "Tradycyjne rozwiązania opierały się na heurystykach i cechach ręcznie projektowanych, natomiast współczesne systemy coraz częściej wykorzystują modele głębokiego uczenia, osiągając znacząco wyższą skuteczność w warunkach rzeczywistych [4]. W niniejszej pracy przyjęto właśnie takie podejście: detektor oparty na Faster R-CNN oraz moduł OCR z silnikami opartymi o sieci neuronowe lub hybrydowe metody.")

    doc.add_heading("2.3 Optyczne rozpoznawanie znaków (OCR)", level=2)
    akapit(doc, "Optyczne rozpoznawanie znaków (ang. Optical Character Recognition, OCR) umożliwia konwersję obrazu zawierającego tekst do postaci cyfrowej reprezentacji znaków alfanumerycznych. W kontekście tablic rejestracyjnych wyzwania obejmują zniekształcenia perspektywy, zmienne oświetlenie, odbicia świetlne, szumy, niską rozdzielczość oraz specyficzne formaty i czcionki.")
    akapit(doc, "W literaturze przedmiotu wyróżnia się dwa główne podejścia do OCR [1]: (a) podejścia klasyczne — oparte na binarizacji, segmentacji znaków, ekstrakcji ręcznie projektowanych cech (HOG, kontury) oraz klasyfikacji za pomocą template matching, maszyn wektorów nośnych (SVM) lub prostych sieci neuronowych; (b) podejścia głębokie — wykorzystujące sieci konwolucyjne (CNN) do automatycznej ekstrakcji cech oraz modele sekwencyjne, takie jak Convolutional Recurrent Neural Network (CRNN) z warstwą Connectionist Temporal Classification (CTC) [8].")
    akapit(doc, "W projekcie zastosowano trzy reprezentatywne silniki OCR, ilustrujące różne generacje metod: keras-ocr (detekcja CRAFT [11] + rozpoznanie CRNN/CTC), EasyOCR (detekcja tekstu scen + rozpoznanie sekwencyjne) oraz Tesseract (silnik klasyczny z adaptacyjną binarizacją Otsu i modułami LSTM) [9]. Porównanie ich na identycznych wycinkach tablic pozwala ocenić, które podejście lepiej radzi sobie z polskimi tablicami w warunkach terenowych.")

    doc.add_heading("2.4 Detekcja obiektów", level=2)
    akapit(doc, "Detekcja obiektów polega na lokalizacji instancji obiektów na obrazie poprzez wyznaczenie ramek ograniczających (bounding boxes) oraz przypisanie im odpowiednich klas. Jest to jedno z podstawowych zadań komputerowego widzenia, kluczowe w systemach ANPR do precyzyjnego zlokalizowania tablicy rejestracyjnej na zdjęciu pojazdu.")
    akapit(doc, "Rysunek 2.2 przedstawia porównanie podejścia dwuetapowego i jednoetapowego w detekcji obiektów. Źródło ilustracji: https://www.researchgate.net/figure/Two-stage-vs-Proposed-a-The-two-stage-approach-sefig1_308320592 (Chen et al., dostęp: 2026).")
    akapit(doc, "Istnieją głównie dwa typy najnowocześniejszych detektorów obiektów. Detektory dwuetapowe, takie jak Faster R-CNN lub Mask R-CNN, używają sieci proponującej regiony (Region Proposal Network) do generowania obszarów zainteresowania w pierwszym etapie, a następnie klasyfikują obiekty i korygują ramki w drugim etapie. Modele dwuetapowe osiągają bardzo wysokie wskaźniki dokładności, jednak zazwyczaj charakteryzują się większym czasem obliczeń. Detektory jednoetapowe, takie jak YOLO oraz SSD, przewidują bezpośrednio z obrazu prawdopodobieństwa klas oraz współrzędne ramek. Są szybsze, lecz często osiągają nieco niższą dokładność [10].")

    doc.add_heading("2.5 Model Faster R-CNN", level=2)
    akapit(doc, "Model Faster R-CNN stanowi rozwinięcie wcześniejszych metod R-CNN oraz Fast R-CNN i należy do klasy detektorów dwuetapowych [6]. Został zaproponowany w 2015 r. jako sposób na przyspieszenie detekcji obiektów poprzez integrację generowania propozycji regionów z siecią neuronową, co eliminuje potrzebę zewnętrznych algorytmów typu Selective Search.")
    akapit(doc, "Rysunek 2.3 ilustruje schematyczną architekturę modelu. Źródło ilustracji: https://miro.medium.com/v2/resize:fit:1400/format:webp/1*s_ (Medium — artykuł edukacyjny o Faster R-CNN, dostęp: 2026).")
    akapit(doc, "Architektura składa się z trzech głównych komponentów: (1) sieć ekstrakcji cech (backbone CNN) — zazwyczaj pretrenowana sieć konwolucyjna (np. ResNet-50 z Feature Pyramid Network), (2) sieć propozycji regionów (RPN) — proponuje regiony potencjalnie zawierające obiekty z wykorzystaniem kotwic (anchors), (3) moduł klasyfikacji i regresji ramek — stosuje RoI Pooling oraz warstwy fully connected do klasyfikacji i precyzyjnej korekty bounding boxów.")
    akapit(doc, "W projekcie wykorzystano wariant fasterrcnn_resnet50_fpn z biblioteki torchvision [5], z nagłówkiem FastRCNNPredictor dostosowanym do dwóch klas (tło + tablica). Pretrenowane wagi COCO stanowią punkt startowy transfer learningu, co skraca czas zbieżności na niewielkim, wyspecjalizowanym zbiorze tablic polskich.")

    doc.add_heading("2.6 Metody oceny jakości", level=2)
    akapit(doc, "Do oceny detekcji obiektów wykorzystuje się przede wszystkim: IoU (Intersection over Union) — miarę pokrycia przewidzianego bounding boxa z rzeczywistym (ground truth), oraz mAP (mean Average Precision) — średnią precyzji w funkcji recall dla wszystkich klas i progów IoU, zgodnie ze standardem MS COCO [3]. Najczęściej raportowane wartości to mAP@0,5 oraz mAP@0,5:0,95.")
    akapit(doc, "W przypadku OCR stosuje się metryki znakowe i sekwencyjne: dokładność znakową (1 − CER), CER (Character Error Rate) — stosunek liczby błędów edycyjnych (substytucje, insercje, delecje) do długości poprawnego ciągu znaków, oraz dopasowanie dokładne (EM, exact match) — odsetek próbek, w których rozpoznany numer jest identyczny z wzorcem po normalizacji. Dodatkowo stosowany jest słowny WER (Word Error Rate) na poziomie tokenów, jednak dla typowej polskiej tablicy (jeden spójny napis) metryka ta bywa zero-jedynkowa i dlatego w pracy priorytetowo raportowany jest CER [1].")

    doc.add_heading("2.7 Przestrzeń barw HSV i wzmocnienie kontrastu (CLAHE)", level=2)
    akapit(doc, "Analiza koloru tła i znaków tablicy w projekcie opiera się na przestrzeni HSV (Hue, Saturation, Value), która lepiej separuje informację o barwie od jasności niż RGB, co ułatwia klasyfikację typów tablic (np. zielonych, żółtych, niebieskich) [12]. Progi barw zdefiniowano w module plate_colors.py w słownikach PLATE_BACKGROUND_COLOR_DICT oraz PLATE_TEXT_COLOR_DICT.")
    akapit(doc, "Przed OCR stosowane jest wzmocnienie kontrastu metodą CLAHE (Contrast Limited Adaptive Histogram Equalization) w kanale L przestrzeni LAB [13]. CLAHE poprawia czytelność znaków przy niskim kontraście i na niebieskich tablicach dyplomatycznych, gdzie białe litery na ciemnym tle wymagają lokalnej equalizacji histogramu. W module ocr/preprocess.py funkcja przygotuj_wejscie_ocr() stosuje CLAHE adaptacyjnie, w zależności od udziału pikseli niebieskiego tła oraz odchylenia standardowego jasności wycinka.")
    akapit(doc, "(Można tu dodać krótką tabelę progów HSV dla poszczególnych typów tablic oraz rysunek przykładowego wycinka przed i po CLAHE — materiał do załącznika.)")
    doc.add_page_break()


def rozdzial_3(doc):
    doc.add_heading("Rozdział 3", level=1)
    doc.add_heading("Zbiór danych i przygotowanie", level=1)

    doc.add_heading("3.1 Źródło danych Roboflow", level=2)
    akapit(doc, "Publiczny zbiór „rejestracje” pochodzi z platformy Roboflow Universe [7]. Według metadanych eksportu (plik data/README.roboflow.txt w repozytorium projektu) zestaw liczy 553 obrazy w formacie adnotacji COCO [3]. Eksport wykonano 14 lutego 2026 r. Oryginalnie adnotacje dotyczyły pojedynczych znaków alfanumerycznych; w ramach pracy przygotowano wariant z jednym prostokątem obejmującym całą tablicę (sekcja 3.4).")
    akapit(doc, "Zbiór zawiera zdjęcia tablic polskich w warunkach terenowych: różne kąty, odległości, oświetlenie dzienne i sztuczne, częściowe zasłonięcia oraz różnorodne typy tablic (standardowe, zabytkowe, tymczasowe, służbowe). Brak augmentacji po stronie Roboflow (zgodnie z metadanymi) oznacza, że ewentualne transformacje w treningu pochodzą wyłącznie z pipeline'u w train.py (RandomHorizontalFlip).")

    doc.add_heading("3.2 Podział danych", level=2)
    akapit(doc, "W katalogach data/train, data/valid oraz data/test znajdują się pliki _annotations.plate.coco.json oraz obrazy JPEG. Po przeliczeniu wpisów w plikach COCO uzyskano podział:")
    akapit(doc, "• train: 386 obrazów (ok. 69,8% zbioru),\n• valid: 111 obrazów (ok. 20,1%),\n• test: 56 obrazów (ok. 10,1%).", wcięcie=False)
    akapit(doc, "Łącznie 386 + 111 + 56 = 553 obrazów, co odpowiada deklaracji metadanych Roboflow. Podział jest zgodny z przyjętą praktyką ok. 70/20/10 dla uczenia, walidacji harmonogramu treningu oraz niezależnej oceny.")

    doc.add_heading("3.3 Format i kolory polskich tablic rejestracyjnych", level=2)
    akapit(doc, "W projekcie przyjęto uproszczony model decyzyjny oparty na analizie barwy w przestrzeni HSV oraz dodatkowych heurystykach w pliku plate_colors.py. Typ tablicy (m.in. standardowa, zabytkowa, tymczasowa, motocyklowa, dyplomatyczna CD, policyjna) jest wnioskowany z rozkładu kolorów tła i znaków na wycinku tablicy po detekcji, z uwzględnieniem m.in. czerwonego nadruku na tle tymczasowym oraz niebieskiego tła tablic służbowych/dyplomatycznych.")
    akapit(doc, "Tablice tymczasowe identyfikowane są wyłącznie po kolorze znaków (czerwone), nie po tle — zgodnie z przepisami i praktyką polską. Lista kodów województw i powiatów zgodna z publicznie dostępnymi zestawieniami prefiksów została zaimplementowana w plate_regions.py (słownik SLOWNIK_REGIONOW).")

    doc.add_heading("3.4 Przerobienie adnotacji", level=2)
    akapit(doc, "Skrypt make_plate_coco.py grupuje po image_id wszystkie oryginalne bounding boxy znaków, wyznacza otoczkę prostokątną (min./max. współrzędnych) i zapisuje jedną adnotację na obraz z category_id=1 oraz nazwą klasy plate. Dzięki temu detektor Faster R-CNN uczy się pojedynczej klasy obiektu „tablica” zgodnie z interfejsem torchvision.models.detection [5].")
    akapit(doc, "Fragment logiki (uproszczony zapis, zmienne po polsku):")
    kod(doc, "xmin = min(x for x, y, szer, wys in ramki)\nymin = min(y for x, y, szer, wys in ramki)\nxmax = max(x + szer for x, y, szer, wys in ramki)\nymax = max(y + wys for x, y, szer, wys in ramki)\n# bbox COCO: [x, y, szerokość, wysokość]\nnowy_bbox = [xmin, ymin, xmax - xmin, ymax - ymin]")
    akapit(doc, "Obrazy bez adnotacji znaków są pomijane. Sanity check odrzuca ramki o wymiarach mniejszych niż 2 px. Wynik zapisywany jest jako _annotations.plate.coco.json w każdym splicie.")

    doc.add_heading("3.5 Procedura weryfikacji etykiet OCR", level=2)
    akapit(doc, "Do ewaluacji OCR przygotowano plik data/eval_ocr_references.csv z kolumnami path (ścieżka względna do zdjęcia testowego) oraz reference_plate (poprawny numer tablicy). Etykiety ustalono ręcznie na podstawie wizualnej inspekcji zdjęć ze zbioru test — jest to ground truth niezależny od adnotacji znakowych Roboflow.")
    akapit(doc, "Z 56 obrazów testowych do ewaluacji OCR wykorzystano 55 próbek, dla których detektor zwrócił poprawny wycinek tablicy (próg pewności 0,5). Jedna próbka została pominięta z powodu braku detekcji lub braku pliku. Ta sama detekcja (wagi models/fasterrcnn_polish_plates.pth) stosowana jest dla wszystkich trzech silników OCR, co zapewnia sprawiedliwe porównanie — różnice w wynikach wynikają wyłąncznie z modułu OCR, nie z detekcji. (Można tu dodać statystykę: ile próbek miało CER=0 dla którego silnika.)")

    doc.add_heading("3.6 Metryki oceny detekcji", level=2)
    akapit(doc, "Do treningu i walidacji wykorzystano śledzenie strat oraz ewaluację COCO-style z pakietem pycocotools (moduły coco_eval.py, coco_utils.py, engine.py). Metryki mAP@0,5 oraz mAP@0,5:0,95 są zgodne z definicją MS COCO [3]. W repozytorium zapisano skonsolidowane wartości końcowe w pliku data/model_metrics.json (map_50_95=0,753, map_50=0,935).")
    doc.add_page_break()


def rozdzial_4(doc):
    doc.add_heading("Rozdział 4", level=1)
    doc.add_heading("Projekt i implementacja systemu", level=1)

    doc.add_heading("4.1 Architektura rozwiązania", level=2)
    akapit(doc, "System realizuje klasyczny pipeline ANPR/ALPR [4]: (1) detekcja tablicy modelem dwuetapowym Faster R-CNN [6], (2) OCR na wycinku BGR jednym z silników: keras-ocr (detekcja CRAFT + rozpoznanie CRNN), EasyOCR lub Tesseract [9], (3) post-processing tekstu (ocr/text_utils.py, słownik prefiksów ocr/plate_lexicon.py) oraz klasyfikacja typu tablicy i regionu (plate_colors.py, plate_regions.py). Opcjonalnie dostępny jest ensemble heurystyczny porównujący wyniki trzech OCR (uruchom_pipeline_zespol w inference.py). Interfejs użytkownika (gui.py) uruchamia inferencję w osobnym wątku, aby nie blokować pętli zdarzeń Tkinter.")

    doc.add_heading("4.2 Moduł detekcji tablic", level=2)
    akapit(doc, "Trening realizuje skrypt train.py. Klasa ZbiorTablicPolskich czyta adnotacje COCO JSON; augmentacja obejmuje RandomHorizontalFlip (p=0,5). Model: fasterrcnn_resnet50_fpn z torchvision z nagłówkiem FastRCNNPredictor dla 2 klas (tło + tablica). Optymalizacja: SGD (lr=0,005, momentum=0,9, weight_decay=0,0005) z harmonogramem StepLR (step_size=3, gamma=0.1). Batch size: 2 (train), 1 (valid). Liczba epok: 20.")
    akapit(doc, "Inferencja (inference.py): ładowanie wag z models/fasterrcnn_polish_plates.pth, wybór ramki o najwyższym scores powyżej progu prog_pewnosci (domyślnie 0,5), zwrócenie wycinka BGR i współrzędnych.")
    kod(doc, "model = torchvision.models.detection.fasterrcnn_resnet50_fpn(weights=None)\nliczba_cech = model.roi_heads.box_predictor.cls_score.in_features\nmodel.roi_heads.box_predictor = FastRCNNPredictor(liczba_cech, 2)")
    akapit(doc, "Funkcja pobierz_wycinek_tablicy_z_obrazu() wykonuje inferencję na CPU (w GUI) lub na urządzeniu dostępnym w treningu. Próg prog_pewnosci kontroluje minimalną pewność detekcji — niższy próg zwiększa recall kosztem fałszywych detekcji.")

    doc.add_heading("4.3 Moduł OCR — trzy silniki i ensemble", level=2)
    akapit(doc, "Moduł ocr/read.py udostępnia dyspozytora odczytaj_tekst_tablicy(...) wybierającego backend. Trzy silniki różnią się architekturą:")
    akapit(doc, "keras-ocr (ocr/keras_backend.py): pipeline TensorFlow z detekcją CRAFT [11] i rozpoznaniem CRNN/CTC [8]. Stosuje kilka presetów progów detekcji oraz wariantów preprocessingu obrazu; wyniki agregowane są heurystyką ocena_jakosci_tablicy(). Zaimplementowano łatę kompatybilności z Keras 3 (TF_USE_LEGACY_KERAS=1).")
    akapit(doc, "EasyOCR (ocr/easyocr_backend.py): Reader z językami en+pl, allowlist znaków alfanumerycznych, upscaling małych wycinków (min. 96×300 px) metodą INTER_CUBIC. Silnik łączy detekcję tekstu scen z rozpoznaniem sekwencyjnym.")
    akapit(doc, "Tesseract (ocr/tesseract_backend.py): pytesseract + binarka systemowa; konfiguracja OEM/PSM, kolejność języków pol+eng, warianty obrazów (binarizacja Otsu, morfologia). Klasyczny silnik oparty na adaptacyjnej binarizacji [9].")
    akapit(doc, "Ensemble (uruchom_pipeline_zespol): uruchamia trzy silniki równolegle i wybiera wynik o najwyższej ocenie jakości (ocena_jakosci_tablicy — długość, zgodność z formatem tablicy, brak podejrzanych znaków). W GUI dostępny jako przycisk „Ensemble (3 OCR)”. (Można tu dodać tabelę porównującą czas inferencji pojedynczego silnika vs ensemble.)")

    doc.add_heading("4.4 Identyfikacja regionu oraz typu tablicy", level=2)
    akapit(doc, "Prefiks alfanumeryczny rozpoznanego tekstu jest mapowany przez SLOWNIK_REGIONOW. Dodatkowo zaimplementowano korekty dla serii dyplomatycznej (np. zamiana H/M/N na W na niebieskim tle) w inference.py, aby uniknąć błędnej interpretacji jako kod mazowiecki. Funkcja _diplomatic_series_w_fix() koryguje wzorzec ^[HMN]\\d{5,7}$ na niebieskiej tablicy służbowej.")

    doc.add_heading("4.5 Implementacja kodu — przegląd plików", level=2)
    tabela(doc,
           ["Plik / katalog", "Rola"],
           [
               ["requirements.txt", "Zależności: PyTorch, torchvision, OpenCV, TensorFlow, keras-ocr, EasyOCR, pytesseract, matplotlib, pandas, pycocotools"],
               ["train.py, engine.py, utils.py", "Pętla treningowa, ewaluacja COCO, metryki/logowanie"],
               ["inference.py", "Ładowanie modelu, detekcja, pipeline OCR + kolor + region, ensemble"],
               ["gui.py", "Aplikacja Tkinter + matplotlib: wybór OCR, wizualizacja, ensemble"],
               ["eval_ocr.py", "Eksperyment porównawczy OCR: CER (micro), 1−CER, dopasowanie dokładne"],
               ["ocr/*.py", "Back-endy OCR, preprocess, konfiguracja, tekst i leksykon"],
               ["detector_metrics.py, ocr_eval_metrics.py", "Odczyt metryk do wyświetlenia w GUI"],
           ])

    doc.add_heading("4.6 Graficzny interfejs użytkownika", level=2)
    akapit(doc, "Aplikacja demonstracyjna (klasa AplikacjaTablic w gui.py) służy do ręcznego testowania łańcucha: detekcja → wycinek → OCR (EasyOCR, keras-ocr, Tesseract) lub głosowanie ensemble. Interfejs zaimplementowano w tkinter z osadzonym wykresem matplotlib (FigureCanvasTkAgg). Detekcja i OCR wykonywane są w osobnych wątkach; wynik przekazywany jest przez queue.Queue.")
    akapit(doc, "Przebieg pracy użytkownika: (1) wybór zdjęcia z dysku lub losowa próbka z data/test, (2) natychmiastowy podgląd pełnej klatki, (3) wprowadzenie wzorca (ground truth) — wymagane przed rozpoznawaniem, (4) przycisk „Sprawdź” lub „Ensemble (3 OCR)”, (5) wynik z metrykami CER i WER względem wzorca. Procedura ta zapewnia metodologiczną spójność oceny interaktywnej z ewaluacją batchową (eval_ocr.py).")
    akapit(doc, "W nagłówku okna widoczne są skrócone metryki detektora (mAP@0,50:0,95 oraz mAP@0,50 z pliku data/model_metrics.json) oraz zbiorcze wyniki ewaluacji OCR dla trzech silników (data/ocr_metrics.json, N=55). Dzięki temu użytkownik ma natychmiastowy kontekst jakości modeli bez uruchamiania osobnych skryptów.")
    try:
        sciezka_gui = znajdz_zrzut_gui()
        wstaw_rysunek(
            doc,
            sciezka_gui,
            "Rysunek 4.2: Zrzut ekranu aplikacji gui.py — wybór silnika OCR (EasyOCR), "
            "pole wzorca (WE7G437), detekcja tablicy (ramka niebieska) na zdjęciu z data/test "
            "oraz metryki CER/WER względem wpisanego wzorca. Źródło: własne.",
        )
    except FileNotFoundError as e:
        akapit(doc, f"({e})", wcięcie=False)
    akapit(doc, "Na zrzucie widać przykład, w którym detektor poprawnie obejmuje tablicę zielonego Mini Cooper (numer WE 7G437), natomiast wybrany silnik EasyOCR nie zwrócił jeszcze odczytu (CER=100% do momentu uruchomienia „Sprawdź”). Taki przypadek ilustruje rozdzielenie podglądu obrazu od fazy rozpoznawania — zgodnie z założeniem metodologicznym opisanym w sekcji 4.1. (Można tu dodać drugi zrzut z udanym odczytem i CER≈0% jako kontrast.)")

    doc.add_heading("4.7 Metryki błędu odczytu: CER i słowny WER", level=2)
    akapit(doc, "Porównanie rozpoznanego tekstu z wzorcem wykonywane jest w dwóch warstwach: znaki (CER) oraz tokeny (słowny WER). Normalizacja: wielkie litery, usunięcie spacji i myślników. CER liczony jest jako odległość Levenshteina podzielona przez długość wzorca:")
    akapit(doc, "CER = d_Lev(s_ref, s_hyp) / |s_ref|", wcięcie=False)
    akapit(doc, "Dla zbioru N próbek stosowany jest CER micro: suma edycji / suma długości wzorców — metryka stosowana w eval_ocr.py i raportowana w rozdziale 5.")
    tabela(doc,
           ["Wzorzec (ref.)", "Hipoteza (OCR)", "CER (znaki)", "WER sł. (1 tok.)"],
           [
               ["W007201", "W007201", "0%", "0%"],
               ["W007201", "W007205", "≈ 14,3%", "100%"],
               ["KR 1234", "KR 1230", "≈ 14,3%*", "50% (N=2)"],
           ])
    akapit(doc, "*) Po usunięciu spacji oba ciągi mają 7 znaków; WER słowny = 1/2 = 50% (dwa tokeny). Dla długiego numeru w jednym tokenie WER bywa zero-jedynkowy, stąd priorytet CER w opisie wyniku.")
    doc.add_page_break()


def rozdzial_5(doc):
    doc.add_heading("Rozdział 5", level=1)
    doc.add_heading("Eksperymenty i wyniki", level=1)

    doc.add_heading("5.1 Konfiguracja eksperymentalna", level=2)
    akapit(doc, "Detektor trenowano na macOS z backendem MPS (Metal Performance Shaders). Skrypt train.py wybiera urządzenie cuda jeśli dostępne, w przeciwnym razie cpu — na komputerach Apple z akceleracją GPU stosowano modyfikację do backendu MPS zgodnie z dokumentacją PyTorch [5]. Liczba epok: 20; harmonogram StepLR redukuje learning rate co 3 epoki (gamma=0,1), począwszy od lr=0,005.")
    akapit(doc, "Ewaluacja OCR (eval_ocr.py) zakłada: tę samą detekcję (wagi fasterrcnn_polish_plates.pth, prog_pewnosci=0,5) dla każdego silnika OCR, plik referencyjny CSV (data/eval_ocr_references.csv) oraz metryki: CER micro, CER macro (średnia per próbka), 1−CER, dopasowanie dokładne (EM). Wyniki zapisywane są do images/ocr_eval_metrics.csv, images/ocr_metrics_comparison.png oraz data/ocr_metrics.json.")

    doc.add_heading("5.2 Wyniki detekcji tablic", level=2)
    akapit(doc, "Model Faster R-CNN trenowano przez 20 epok na przerobionym zbiorze danych z Roboflow (553 obrazy, podział train/valid/test 70/20/10%). Najlepszy wynik uzyskano w epoce 8: mAP@0,50:0,95 = 0,755, mAP@0,50 = 0,935, AR@100 = 0,801. Model stabilizuje się od epoki 8–10; dalsze epoki nie przynoszą istotnej poprawy (plateau).")
    tabela(doc,
           ["Epoka", "lr", "Loss (średni)", "mAP@0,5:0,95", "mAP@0,5", "AR@100"],
           [
               ["4", "0,0005", "0,0986", "0,741", "0,940", "0,795"],
               ["6", "0,00005", "0,1005", "0,751", "0,934", "0,805"],
               ["8", "0,00005", "0,0933", "0,755", "0,935", "0,801"],
               ["10", "0,000005", "0,0984", "0,753", "0,935", "0,799"],
               ["14", "0,000001", "0,0959", "0,753", "0,935", "0,799"],
               ["18", "0,000000", "0,0951", "0,753", "0,935", "0,799"],
           ])
    akapit(doc, "Wysokie mAP@0,5 (0,935) przy umiarkowanym mAP@0,5:0,95 (0,753) jest typowe dla detekcji dobrze zdefiniowanego obiektu na umiarkowanie zróżnicowanym zbiorze [3]: tablica stanowi wyraźny wzorzec wizualny, jednak dokładne dopasowanie ramki pod wyższymi progami IoU bywa trudniejsze przy pochyleniu lub częściowym zasłonięciu.")
    akapit(doc, "Rysunek 5.1: Ewolucja mAP@0,5 i mAP@0,5:0,95 w kolejnych epokach (źródło własne — plik images/ z repozytorium, wygenerowany przez plot_map.py). (W wersji drukowanej należy wkleić wykres z repozytorium.)")

    doc.add_heading("5.3 Porównanie trzech silników OCR", level=2)
    akapit(doc, "Na zbiorze N=55 zdjęć testowych (wspólna detekcja) przeprowadzono porównanie trzech silników OCR. Tabela 5.2 prezentuje wyniki z uruchomienia eval_ocr.py (data/ocr_metrics.json, images/ocr_eval_metrics.csv).")
    tabela(doc,
           ["Silnik", "N", "CER micro [%]", "1−CER [%]", "EM [%]", "EM (liczba)"],
           [
               ["keras-ocr", "55", "49,11", "50,89", "5,45", "3/55"],
               ["EasyOCR", "55", "47,04", "52,96", "1,82", "1/55"],
               ["Tesseract", "55", "81,36", "18,64", "0,00", "0/55"],
           ])
    akapit(doc, "Wnioski z porównania OCR: (1) silniki oparte o głębokie uczenie (EasyOCR, keras-ocr) wyraźnie przewyższają Tesseract pod względem dokładności znakowej (1−CER ok. 51–53% vs 18,6%); (2) EasyOCR osiąga najniższy CER micro (47,04%), lecz keras-ocr uzyskuje wyższe dopasowanie dokładne (5,45% vs 1,82%) — co sugeruje, że keras-ocr czasem całkowicie trafia w numer, choć średnio myli więcej znaków; (3) Tesseract nie osiągnął ani jednego dopasowania dokładnego, co potwierdza jego słabość na małych, zniekształconych wycinkach tablic bez dedykowanego fine-tuningu.")
    akapit(doc, "Rysunek 5.2: Wykres porównawczy silników OCR (images/ocr_metrics_comparison.png) — słupki 1−CER (micro) i dopasowanie dokładne. (W wersji drukowanej wkleić wykres z repozytorium.)")
    akapit(doc, "Przykładowe pary wzorzec–odczyt (keras-ocr, fragment z data/przyklady_ocr_wiersze.tex):")
    tabela(doc,
           ["Plik (skrót)", "Wzorzec", "Odczyt", "CER [%]", "EM"],
           [
               ["17577561…", "S0900P08", "SO900PN1", "37,5", "nie"],
               ["18137771…", "G10006", "GIP10006", "33,3", "nie"],
               ["16707068…", "KR6486", "KOS506480", "83,3", "nie"],
               ["15731095…", "T02J", "PO02J", "50,0", "nie"],
           ])
    akapit(doc, "Typowe błędy OCR obejmują: zamianę podobnych znaków (O/0, B/8, S/5), dołączanie eurobandu do odczytu (GIP zamiast G), nadmiarowe znaki (KOS506480 zamiast KR6486) oraz pomyłki pierwszej litery (PO02J zamiast T02J). (Można tu dodać macierz pomyłek znakowych dla najczęstszych par.)")

    doc.add_heading("5.4 Wyniki end-to-end i ensemble", level=2)
    akapit(doc, "Łańcuch końcowy: detekcja → preprocess (CLAHE, obcięcie eurobandu) → OCR → czyszczenie tekstu (oczysc_tekst_tablicy) → inferencja regionu i typu. Dokładność end-to-end zależy iloczynowo od skuteczności detekcji oraz błędu OCR. Przy mAP@0,5=0,935 i prog_pewnosci=0,5 większość obrazów testowych otrzymuje poprawny wycinek; ograniczeniem staje się głównie moduł OCR.")
    akapit(doc, "Ensemble heurystyczny (uruchom_pipeline_zespol) uruchamia trzy silniki i wybiera kandydata o najwyższej ocenie_jakosci_tablicy. W praktyce ensemble poprawia wynik w przypadkach, gdy jeden silnik całkowicie myli numer, a inny jest bliski poprawnego — nie gwarantuje jednak poprawy w każdej próbce, ponieważ heurystyka jakości opiera się na długości i formacie, nie na porównaniu z ground truth (ground truth dostępny tylko w GUI i eval_ocr.py). (Można tu dodać tabelę: ile razy ensemble wybrał wynik lepszy od najlepszego pojedynczego silnika w eval.)")

    doc.add_heading("5.5 Analiza błędów", level=2)
    akapit(doc, "Typowe źródła błędów: (i) brak detekcji lub zła skala ramki przy silnym pochyleniu/zacienieniu; (ii) pomyłki OCR na podobnych znakach (O/0, B/8, I/1); (iii) błędna klasyfikacja kolorystyczna przy złej ekspozycji; (iv) konflikt znaczenia litery W na tablicach niebieskich (seria dyplomatyczna vs kod mazowiecki). Część problemów jest łagodzona heurystykami w text_utils.py oraz regułami w inference.py (_diplomatic_series_w_fix, _region_label).")
    akapit(doc, "Niski EM (≤5,45%) wskazuje, że pełne dopasowanie całego numeru pozostaje trudne mimo akceptowalnej dokładności znakowej (~50%). Pojedynczy błąd w prefiksie numerycznym (np. 1↔5) unieważnia EM, choć CER może wynosić jedynie 14–15%. Stąd rekomendacja raportowania CER jako głównej metryki, a EM jako metryki surowej, wymagającej bezbłędnego odczytu całości.")
    doc.add_page_break()


def rozszerzenia_dodatkowe(doc):
    """Dodatkowe sekcje rozszerzające objętość pracy do ~46 stron."""
    doc.add_heading("5.6 Szczegółowy opis procedury ewaluacji OCR", level=2)
    akapit(doc, "Procedura ewaluacyjna zaimplementowana w eval_ocr.py zapewnia powtarzalność wyników i eliminuje confounding factor w postaci różnych detekcji dla różnych silników. Dla każdego wiersza pliku CSV wykonywane są następujące kroki: (1) wczytanie obrazu z katalogu data/test, (2) detekcja tablicy funkcją pobierz_wycinek_tablicy_z_obrazu() z prog_pewnosci=0,5, (3) preprocess wycinka przez przygotuj_wejscie_ocr(), (4) odczyt tekstu wybranym silnikiem, (5) normalizacja wzorca i hipotezy, (6) obliczenie odległości Levenshteina oraz CER per próbka, (7) agregacja metryk micro i macro.")
    akapit(doc, "Normalizacja (_normalize) polega na konwersji do wielkich liter oraz usunięciu spacji i myślników. Dzięki temu porównanie W007201 z W 007201 daje CER=0. Funkcja cer_dla_probki() zwraca stosunek edycji do długości wzorca; cer_micro() sumuje edycje i długości w całym zbiorze. Dopasowanie dokładne (dopasowanie_dokladne) wymaga identyczności ciągów po normalizacji — jest metryką surową, wrażliwą na każdy pojedynczy błąd.")
    kod(doc, "def cer_dla_probki(wzorzec: str, odczyt: str) -> float:\n    wz, od = _normalize(wzorzec), _normalize(odczyt)\n    if not wz:\n        return 0.0 if not od else 1.0\n    return _levenshtein(wz, od) / len(wz)")
    akapit(doc, "Metryka CER macro (średnia arytmetyczna CER per próbka) dla keras-ocr wyniosła 51,36%, dla EasyOCR 48,84%, dla Tesseract 82,38% — wartości zbliżone do CER micro, co wskazuje na brak silnej dominacji pojedynczych outlierów w zbiorze. (Można tu dodać histogram rozkładu CER per próbka dla każdego silnika.)")

    doc.add_heading("5.7 Wpływ preprocessingu na odczyt", level=2)
    akapit(doc, "Moduł ocr/preprocess.py stosuje adaptacyjny preprocessing przed OCR. Dla tablic niebieskich (udział pikseli HSV niebieskiego > 12%) stosowany jest CLAHE z clipLimit=2,6 w kanale L przestrzeni LAB, wzmocnienie jasności (alpha=1,18, beta=12) oraz opcjonalne skalowanie wycinków mniejszych niż 96 px. Dla wycinków o niskim kontraście (odchylenie standardowe jasności < 34) stosowany jest łagodniejszy CLAHE (clipLimit=2,1) oraz ewentualnie unsharp masking przy kontraście < 26.")
    akapit(doc, "Obcięcie lewego marginesu (euroband) różni się dla tablic niebieskich (3% szerokości) i pozostałych (10%), ponieważ na tablicach dyplomatycznych litera W jest blisko lewej krawędzi i agresywne obcięcie usuwa istotne znaki. Flaga --preprocess w eval_ocr.py włącza binarizację Otsu — w przeprowadzonych eksperymentach domyślnie wyłączoną, gdyż adaptacyjny pipeline kolorowy daje lepsze wyniki dla większości silników głębokich.")
    akapit(doc, "(Warto tu opisać eksperyment A/B: OCR z i bez preprocessingu — porównanie CER; można uruchomić eval_ocr.py --preprocess i uzupełnić tabelę.)")

    doc.add_heading("4.8 Środowisko uruchomieniowe i zależności", level=2)
    akapit(doc, "Projekt wymaga Pythona 3.11 lub 3.12 ze względu na kompatybilność TensorFlow/keras-ocr z NumPy < 2. Główne zależności (requirements.txt): torch, torchvision, opencv-python, tensorflow, keras-ocr, easyocr, pytesseract, matplotlib, pandas, pycocotools, Pillow. Tesseract wymaga osobnej instalacji binarki systemowej (brew install tesseract na macOS) oraz pakietu językowego pol.")
    akapit(doc, "Wagi detektora (models/fasterrcnn_polish_plates.pth) nie są śledzone w repozytorium Git ze względu na rozmiar — plik .gitignore wyklucza katalog models/. Użytkownik trenuje model poleceniem python train.py lub otrzymuje wagi od autorki. Zbiór testowy data/test/ jest w repozytorium; plik eval_ocr_references.csv zawiera ręcznie zweryfikowane numery tablic.")
    akapit(doc, "Znany problem środowiskowy: instalacja easyocr może nadpisać opencv-python pakietem opencv-python-headless, co powoduje brak funkcji cv2.cvtColor. Rozwiązanie udokumentowano w README.md: odinstalowanie headless i reinstalacja opencv-python>=4.8,<4.12.")

    doc.add_heading("2.8 Sieć CRAFT i detekcja tekstu w keras-ocr", level=2)
    akapit(doc, "Silnik keras-ocr wykorzystuje dwuetapowy pipeline: detekcja regionów tekstowych siecią CRAFT (Character Region Awareness For Text detection) [11], a następnie rozpoznanie sekwencji modelem CRNN z warstwą CTC [8]. CRAFT przewiduje mapy regionów znaków i połączeń między znakami, co pozwala lokalizować tekst bez ręcznej segmentacji. W projekcie testowane są trzy presety progów detekcji (_KERAS_DETECT_PRESETS) w celu zwiększenia recall na małych wycinkach tablic.")
    akapit(doc, "Warstwa CTC (Connectionist Temporal Classification) eliminuje konieczność wyrównywania sekwencji znaków z klatkami czasowymi sieci rekurencyjnej — kluczowe przy OCR, gdzie liczba znaków nie jest znana a priori. Jest to standardowe podejście w rozpoznawaniu tekstu scen [8].")

    doc.add_heading("3.7 Charakterystyka zbioru testowego", level=2)
    akapit(doc, "Zbiór testowy (56 obrazów) zawiera tablice w różnych warunkach: dzienne i nocne oświetlenie, różne odległości, częściowe odbicia, tablice standardowe (białe tło, czarne znaki), zabytkowe (żółte tło), tymczasowe (czerwone znaki), a także przypadki z eurobandem i nalepką legalizacyjną. Różnorodność ta sprawia, że wyniki OCR odzwierciedlają realistyczne trudności, a nie wyłącznie idealne warunki studyjne.")
    akapit(doc, "Plik eval_ocr_references.csv zawiera 55+ wpisów ze ścieżkami względnymi do data/test/... Etykiety reference_plate ustalono przez wizualną inspekcję — stanowią one ground truth niezależny od oryginalnych adnotacji Roboflow na poziomie pojedynczych znaków. Takie podejście jest metodologicznie poprawne, gdyż adnotacje znakowe mogą zawierać błędy lub niepełności, a numer tablicy jako całość jest jednoznacznie interpretowalny przez człowieka.")

    doc.add_heading("6.4 Porównanie z literaturą", level=2)
    akapit(doc, "Praca Lubna et al. [4] wskazuje, że nowoczesne systemy ANPR osiągają wysoką skuteczność detekcji (>95% w kontrolowanych warunkach) przy użyciu detektorów głębokich, natomiast OCR pozostaje wrażliwy na jakość wycinka i oświetlenie. Uzyskane mAP@0,5=0,935 jest zgodne z tym trendem. CER ~47–49% dla silników głębokich na trudnym zbiorze terenowym bez fine-tuningu jest niższe niż w wielu publikacjach raportujących >90% accuracy — różnica wynika z tego, że raportujemy metrykę na wycinkach po detekcji w warunkach polowych, bez syntetycznego wzbogacenia danych [2].")
    akapit(doc, "Survey AlKendi et al. [1] podkreśla, że metryki sekwencyjne (CER, WER) są preferowane nad prostą dokładnością znakową, gdy tekst ma zmienną długość — stąd przyjęcie CER micro jako głównej miary w niniejszej pracy. Tesseract [9], mimo dojrzałości ekosystemu, ustępuje modelom CRNN/CTC w scenariuszach tekstu scen bez dedykowanego treningu.")

    doc.add_heading("Spis rysunków", level=1)
    rysunki = [
        "Rys. 2.1 — Struktura polskiej tablicy rejestracyjnej [14]",
        "Rys. 2.2 — Porównanie detekcji dwuetapowej i jednoetapowej (ResearchGate)",
        "Rys. 2.3 — Architektura Faster R-CNN (Medium, ilustracja edukacyjna)",
        "Rys. 3.1 — Przykładowe zdjęcie ze zbioru test z ramką detekcji",
        "Rys. 4.1 — Schemat przepływu w aplikacji GUI (diagram)",
        "Rys. 4.2 — Zrzut ekranu aplikacji gui.py (źródło własne, images/gui_zrzut_ekranu.png)",
        "Rys. 5.1 — Ewolucja mAP@0,5 i mAP@0,5:0,95 w epokach treningu (źródło własne)",
        "Rys. 5.2 — Porównanie silników OCR: 1−CER vs dopasowanie dokładne (źródło własne)",
        "(Rys. 5.3 — opcjonalnie: przykłady poprawnych i błędnych detekcji — do uzupełnienia)",
        "(Rys. 5.4 — opcjonalnie: wycinek przed i po CLAHE — do uzupełnienia)",
    ]
    for r in rysunki:
        akapit(doc, r, wcięcie=False)

    doc.add_heading("Spis tabel", level=1)
    tabele = [
        "Tab. 4.1 — Główne artefakty kodu źródłowego projektu",
        "Tab. 4.2 — Przykładowe pary wzorzec/hipoteza: CER i WER słowny",
        "Tab. 5.1 — Ewolucja metryk detekcji podczas treningu",
        "Tab. 5.2 — Porównanie trzech silników OCR (CER, 1−CER, EM)",
        "Tab. 5.3 — Przykładowe błędy OCR (keras-ocr)",
        "(Tab. 5.4 — opcjonalnie: hiperparametry treningu — lr, batch, scheduler)",
        "(Tab. 5.5 — opcjonalnie: czas inferencji per silnik — do pomiaru)",
    ]
    for t in tabele:
        akapit(doc, t, wcięcie=False)
    doc.add_page_break()


def uzupelnienia_objetosci(doc):
    """Rozszerzenia tekstowe — dążenie do ~46 stron."""
    doc.add_heading("Załącznik metodologiczny — szczegóły implementacji", level=1)

    doc.add_heading("A.1 Pętla treningowa detektora", level=2)
    akapit(doc, "Trening realizowany jest w pliku train.py z wykorzystaniem szablonu torchvision dla detekcji obiektów [5]. Klasa ZbiorTablicPolskich dziedziczy po torch.utils.data.Dataset i zwraca pary (obraz, target), gdzie target zawiera tensory boxes, labels, image_id, area oraz iscrowd zgodnie z formatem COCO. Collate function (utils.collate_fn) grupuje próbki w batch, zachowując listy targetów — wymagane przez API Faster R-CNN.")
    akapit(doc, "W każdej epoce wywoływana jest funkcja trenuj_jedna_epoke() z engine.py. Model przełącza się w tryb train(); dla każdego batcha obliczana jest suma strat (classification + box regression + RPN losses). Optymizer SGD zeruje gradienty, wykonuje backward() i step(). W epoce 0 stosowany jest linear warmup learning rate (1000 iteracji lub krócej). Po epoce wywoływana jest ewaluu_model(), która uruchamia CocoEvaluator z pycocotools i raportuje mAP.")
    akapit(doc, "Harmonogram StepLR redukuje lr co 3 epoki: epoka 0–2 → lr≈0,005; epoka 3–5 → 0,0005; epoka 6–8 → 0,00005; epoka 9–11 → 0,000005; epoka 12+ → kolejne redukcje o rząd wielkości. Tabela w rozdziale 5.2 odzwierciedla te wartości — potwierdzając spójność opisu z kodem train.py (optimizer lr=0.005, step_size=3, gamma=0.1).")
    kod(doc, "optymalizator = torch.optim.SGD(\n    parametry, lr=0.005, momentum=0.9, weight_decay=0.0005\n)\nharmonogram_lr = torch.optim.lr_scheduler.StepLR(\n    optymalizator, step_size=3, gamma=0.1\n)")

    doc.add_heading("A.2 Logika ensemble OCR", level=2)
    akapit(doc, "Funkcja uruchom_pipeline_zespol() w inference.py iteruje po krotce backends=(easyocr, keras, tesseract). Dla każdego silnika wywoływany jest uruchom_pipeline_na_wycinku(); wynik oceniany jest funkcją ocena_jakosci_tablicy() z ocr/text_utils.py. Heurystyka uwzględnia: długość oczyszczonego tekstu (typowa tablica polska: 4–9 znaków alfanumerycznych), zgodność z wyrażeniem regularnym formatu tablicy, brak znaków spoza alfabetu [A-Z0-9], karę za zbyt krótkie lub zbyt długie odczyty.")
    akapit(doc, "Silnik z najwyższą oceną zostaje wybrany jako wynik końcowy ensemble. W polu ensemble_details zwracane są odczyty wszystkich kandydatów — ułatwia to debugowanie w GUI. Ensemble nie wymaga ground truth i działa w scenariuszu produkcyjnym; w ewaluacji należy jednak pamiętać, że heurystyka jakości nie gwarantuje minimalizacji CER względem wzorca.")
    akapit(doc, "(Można tu dodać pseudokod głosowania większościowego zamiast heurystyki — jako wariant do testów.)")

    doc.add_heading("A.3 Czyszczenie tekstu i leksykon prefiksów", level=2)
    akapit(doc, "Funkcja oczysc_tekst_tablicy() w ocr/text_utils.py usuwa znaki specjalne, normalizuje do wielkich liter, eliminuje typowe artefakty OCR (np. mylenie I/l/1 w kontekście tablic). Moduł ocr/plate_lexicon.py zawiera słownik dozwolonych prefiksów województw i powiatów — służy do opcjonalnej korekty pierwszych liter, gdy OCR zwraca kombinację spoza SLOWNIK_REGIONOW z plate_regions.py.")
    akapit(doc, "Mapowanie regionu odbywa się po odczytaniu prefiksu alfanumerycznego: pierwsze 1–3 litery identyfikują kod województwa i powiatu. Przykład: KR → Małopolskie, Kraków; WW → Mazowieckie, Warszawa. Na tablicach dyplomatycznych (niebieskie tło, seria W + cyfry) stosowana jest reguła _diplomatic_series_w_fix(), aby uniknąć błędnego przypisania do Mazowsza.")

    doc.add_heading("A.4 Klasyfikacja koloru tablicy", level=2)
    akapit(doc, "Funkcja wnioskuj_typ_tablicy_z_koloru() w plate_colors.py analizuje histogram barw w przestrzeni HSV. Dla tła stosowane są progi hue/saturation/value z PLATE_BACKGROUND_COLOR_DICT; dla znaków — PLATE_TEXT_COLOR_DICT z obsługą czerwieni w dwóch zakresach hue (0–25 i 152–180) ze względu na owijanie koła barw.")
    akapit(doc, "Tablice tymczasowe identyfikowane są wyłącznie po czerwonych znakach (_redness_excess_bgr), nie po kolorze tła — zgodnie z polskimi przepisami (tablica tymczasowa może mieć białe lub żółte tło, ale zawsze czerwone litery). Tablice policyjne (HP…) i wojskowe mają dedykowane reguły w suggested_type. Wynik klasyfikacji wyświetlany jest w GUI obok rozpoznanego numeru.")
    akapit(doc, "Dokładność klasyfikacji koloru nie była mierzona osobno w obecnym eksperymencie — stanowi to naturalny kierunek rozszerzenia (confusion matrix typu tablicy vs etykieta manualna).")

    doc.add_heading("A.5 Metodologia oceny interaktywnej w GUI", level=2)
    akapit(doc, "Aplikacja gui.py wprowadza świadomą separację podglądu obrazu od rozpoznawania. Użytkownik najpierw widzi pełny kadr, następnie wpisuje wzorzec (ground truth), dopiero potem uruchamia detekcję i OCR. Wymóg niepustego wzorca przed startem zapobiega przypadkowemu porównaniu z numerem z poprzedniego zdjęcia (pole wzorca czyszczone jest przy zmianie pliku).")
    akapit(doc, "Metryki CER i WER w GUI obliczane są tymi samymi funkcjami co w eval_ocr.py (wspolczynnik_bledu_znakow, formatuj_podsumowanie_metryk), co zapewnia spójność między oceną interaktywną a batchową. Pasek postępu w trybie indeterminate informuje o trwającej pracy w wątku roboczym — pierwsze uruchomienie keras-ocr/EasyOCR może trwać dłużej z powodu ładowania wag TensorFlow/PyTorch.")

    doc.add_heading("A.6 Odtwarzalność eksperymentów", level=2)
    akapit(doc, "Aby odtworzyć wyniki z rozdziału 5, należy: (1) sklonować repozytorium, (2) utworzyć venv Python 3.12 i zainstalować requirements.txt, (3) umieścić wagi w models/fasterrcnn_polish_plates.pth, (4) zainstalować Tesseract z językiem pol, (5) uruchomić python eval_ocr.py --csv data/eval_ocr_references.csv. Artefakty zapiszą się w images/ i data/ocr_metrics.json. Wykres detekcji: python plot_map.py (jeśli dostępny log treningu).")
    akapit(doc, "Commit hash repozytorium i wersje pakietów warto zapisać w pracy (np. torch 2.x, Python 3.12) — ułatwia to replikację w przyszłości. (Można wygenerować pip freeze > requirements-lock.txt i dołączyć do załącznika.)")

    doc.add_page_break()


def rozdzial_6_7_biblio(doc):
    doc.add_heading("Rozdział 6", level=1)
    doc.add_heading("Dyskusja", level=1)

    doc.add_heading("6.1 Interpretacja wyników", level=2)
    akapit(doc, "Detektor Faster R-CNN osiągnął wyniki zgodne z oczekiwaniami dla wyspecjalizowanego, jednoklasowego zadania: mAP@0,5 blisko 0,94 świadczy o skutecznej lokalizacji tablic, co potwierdza słuszność przekształcenia adnotacji z poziomu znaków na poziom całej tablicy. Moduł OCR pozostaje wąskim gardłem systemu — różnice między silnikami wynikają z odmiennych architektur (CRNN/CTC vs detekcja tekstu scen vs silnik klasyczny) [8, 9].")
    akapit(doc, "EasyOCR minimalizuje średni błąd znakowy, keras-ocr częściej osiąga pełne trafienia, Tesseract w obecnej konfiguracji nie nadaje się do produkcyjnego odczytu tablic bez dodatkowego preprocessingu i ewentualnego fine-tuningu. Preprocessing (CLAHE, obcięcie eurobandu, skalowanie) ma istotny wpływ — w szczególności na tablicach niebieskich i o niskim kontraście.")
    akapit(doc, "Heurystyczna identyfikacja typu i regionu tablicy stanowi wartość dodaną względem prostego OCR, choć wymaga dalszej walidacji na większym zbiorze tablic specjalnych (wojskowe, dyplomatyczne, tymczasowe). (Można tu dodać wykres dokładności klasyfikacji koloru vs typ rzeczywisty, jeśli zebrano etykiety.)")

    doc.add_heading("6.2 Ograniczenia", level=2)
    akapit(doc, "Zbiór 553 obrazów jest ograniczony rozmiarem; model może przeuczyć się specyfiki Roboflow. Brak nagrań wideo uniemożliwia ocenę stabilności temporalnej. Wagi detektora (~100+ MiB) nie mieszczą się w standardowym limicie GitHub bez Git LFS. Ewaluacja OCR obejmuje 55/56 próbek testowych — jedna pominięta z powodu braku detekcji. Wyniki Tesseract zależą od wersji binarki i pakietu językowego pol.traineddata.")
    akapit(doc, "Porównanie OCR nie obejmuje dedykowanego modelu CRNN wytrenowanego wyłącznie na polskich tablicach [2] — takie podejście mogłoby poprawić EM, lecz wymaga generatora danych syntetycznych lub znacznie większego zbioru etykietowanych wycinków.")

    doc.add_heading("6.3 Propozycje dalszych badań", level=2)
    akapit(doc, "Kierunki rozwoju: (1) rozszerzenie zbioru o nagrania wideo i śledzenie temporalne; (2) fine-tuning detektora jednoetapowego (np. YOLOv8) dla porównania trade-off dokładność/czas [10]; (3) uczenie końcowe modelu OCR na syntetycznych tablicach [2]; (4) integracja z bazą pojazdów (etap walidacji administracyjnej zgodnie z modelem z [4]); (5) publikacja wag modelu w kanałach dystrybucji odpowiednich rozmiarem pliku; (6) macierz pomyłek znakowych i analiza per typ tablicy (zabytkowa, tymczasowa, EV).")

    doc.add_heading("Rozdział 7", level=1)
    doc.add_heading("Podsumowanie", level=1)
    akapit(doc, "Praca przedstawia kompletny pipeline rozpoznawania polskich tablic rejestracyjnych: detekcja Faster R-CNN (ResNet-50 FPN) z metrykami mAP@0,5:0,95 = 0,753 oraz mAP@0,5 = 0,935, moduł OCR z trzema silnikami (keras-ocr, EasyOCR, Tesseract) i opcją ensemble, heurystyczną identyfikacją regionu i typu tablicy oraz GUI do testów interaktywnych. Implementacja w PyTorch/torchvision i Pythonie jest modularna i udokumentowana w repozytorium.")
    akapit(doc, "Empiryczne porównanie OCR na 55 wspólnych wycinkach wykazało przewagę silników głębokich nad Tesseractem (1−CER ~51–53% vs ~19%), przy czym EasyOCR minimalizuje średni CER, a keras-ocr osiąga najwyższe dopasowanie dokładne (5,45%). System nadaje się jako prototyp badawczy i baza do dalszego rozwoju w kierunku zastosowań ITS; pełna gotowość produkcyjna wymaga powiększenia danych, dedykowanego OCR oraz walidacji na szerszym spektrum warunków terenowych.")
    doc.add_page_break()

    doc.add_heading("Bibliografia", level=1)
    pozycje = [
        "[1] Wissam AlKendi, Franck Gechter, Laurent Heyberger, Christophe Guyeux. Advancements and challenges in handwritten text recognition: A comprehensive survey. Journal of Imaging, 10(1), 2024.",
        "[2] Max Jaderberg, Karen Simonyan, Andrea Vedaldi, Andrew Zisserman. Synthetic data and artificial neural networks for natural scene text recognition. arXiv preprint arXiv:1406.2227, 2014.",
        "[3] Tsung-Yi Lin, Michael Maire, Serge Belongie, James Hays, Pietro Perona, Deva Ramanan, Piotr Dollár, C. Lawrence Zitnick. Microsoft COCO: Common objects in context. In Computer Vision – ECCV 2014, volume 8693 of LNCS, pages 740–755. Springer, 2014.",
        "[4] Lubna, Naveed Mufti, Syed Afaq Ali Shah. Automatic number plate recognition: A detailed survey of relevant algorithms. Sensors, 21(9):3028, 2021.",
        "[5] Adam Paszke, Sam Gross, Francisco Massa, Adam Lerer, James Bradbury, Gregory Chanan, Trevor Killeen, Zeming Lin, Natalia Gimelshein, Luca Antiga, et al. PyTorch: An imperative style, high-performance deep learning library. In NeurIPS, volume 32, 2019.",
        "[6] Shaoqing Ren, Kaiming He, Ross Girshick, Jian Sun. Faster R-CNN: Towards real-time object detection with region proposal networks. IEEE TPAMI, 39(6):1137–1149, 2017.",
        "[7] Roboflow Community. Dataset rejestracje (Roboflow Universe). https://universe.roboflow.com/rejestracje/rejestracje-ilr8z, 2026.",
        "[8] Baoguang Shi, Xiang Bai, Cong Yao. An end-to-end trainable neural network for image-based sequence recognition and its application to scene text recognition. IEEE TPAMI, 39(11):2298–2304, 2017.",
        "[9] Ray Smith. An overview of the Tesseract OCR engine. In ICDAR 2007, volume 2, pages 629–633. IEEE, 2007.",
        "[10] Petru Soviany, Radu Tudor Ionescu. Optimizing the trade-off between single-stage and two-stage object detectors using image difficulty prediction. In ECCV Workshops, 2018. arXiv:1803.08707.",
        "[11] Youngmin Baek, Bado Lee, Donghyun Han, Sangdoo Yun, Hwalsuk Lee. Character region awareness for text detection. In CVPR, pages 9365–9374, 2019.",
        "[12] Rafael C. Gonzalez, Richard E. Woods. Digital Image Processing. Pearson, 4th edition, 2018.",
        "[13] K. Zuiderveld. Contrast limited adaptive histogram equalization. W: P. S. Heckbert (red.), Graphics Gems IV, pages 474–485. Academic Press, 1994.",
        "[14] AutoDNA. Tablice rejestracyjne w Polsce — oznaczenia. Ilustracja edukacyjna. https://www.autodna.pl/blog/wp-content/uploads/2021/11/tablice-rejestracyjne-w-polsce-oznaczenia.jpg, dostęp: 2026.",
        "[15] J. Redmon, S. Divvala, R. Girshick, A. Farhadi. You Only Look Once: Unified, real-time object detection. In CVPR, pages 779–788, 2016.",
    ]
    for p in pozycje:
        akapit(doc, p, wcięcie=False)


def main():
    doc = Document()
    for sekcja in doc.sections:
        sekcja.top_margin = Cm(2.5)
        sekcja.bottom_margin = Cm(2.5)
        sekcja.left_margin = Cm(3.0)
        sekcja.right_margin = Cm(2.0)
    ustaw_style(doc)
    strona_tytulowa(doc)
    spis_tresci(doc)
    doc.add_heading("Streszczenie", level=1)
    akapit(doc, "Celem pracy było zaprojektowanie, implementacja i empiryczna ocena systemu rozpoznawania polskich tablic rejestracyjnych w architekturze end-to-end. System łączy detektor Faster R-CNN (ResNet-50 FPN) z modułem OCR opartym o trzy silniki (keras-ocr, EasyOCR, Tesseract), heurystyczną klasyfikacją typu i regionu tablicy oraz graficznym interfejsem użytkownika. Na zbiorze 553 obrazów z platformy Roboflow uzyskano mAP@0,5=0,935 oraz mAP@0,5:0,95=0,753. Porównanie OCR na 55 wspólnych wycinkach wykazało CER micro 47,04% (EasyOCR), 49,11% (keras-ocr) i 81,36% (Tesseract).", wcięcie=False)
    akapit(doc, "Słowa kluczowe: ANPR, ALPR, Faster R-CNN, OCR, tablice rejestracyjne, PyTorch, CER.", wcięcie=False)
    doc.add_page_break()
    rozdzial_1(doc)
    rozdzial_2(doc)
    rozdzial_3(doc)
    rozdzial_4(doc)
    rozdzial_5(doc)
    rozszerzenia_dodatkowe(doc)
    uzupelnienia_objetosci(doc)
    dodaj_pelne_rozszerzenie(doc, akapit, kod, tabela)
    rozdzial_6_7_biblio(doc)
    doc.save(OUTPUT)
    print(f"Zapisano: {OUTPUT}")


if __name__ == "__main__":
    main()
