"""Sprawdzian rozbioru treści aktu prawa miejscowego na jednostki redakcyjne.

Wszystkie fragmenty są przepisane z rzeczywistych aktów z dzienników urzędowych
województw (`pdftotext -layout`), razem z wcięciami, jakie zostawia skład PDF-a.
Wcięcia są tu istotne: na nich opiera się odcięcie podpisu i rozpoznanie nagłówka
tabeli, więc nie wolno ich „poprawiać”.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lokalne_jednostki as lj

# Porozumienie międzygminne, małopolskie 2023 poz. 641 — ustęp pierwszy stoi
# w tym samym wierszu co znacznik paragrafu, punkty są wyliczeniem w ustępie.
POROZUMIENIE = """
    § 1. 1. Gmina Łapanów powierza Gminie Gdów realizację zadania publicznego w zakresie świadczenia usług
na rzecz osób z zaburzeniami psychicznymi zamieszkałych na terenie Gminy Łapanów przez Środowiskowy
Dom Samopomocy w Zagórzanach, zwany dalej ŚDS, a Gmina Gdów realizację tego zadania przyjmuje.
   2. ŚDS jest placówką pobytu dziennego o charakterze ponadgminnym przeznaczoną dla osób z zaburzeniami
psychicznymi, zaliczonych do:
    1) przewlekle psychicznie chorych,
    2) z niepełnosprawnością intelektualną w stopniu lekkim, znacznym i umiarkowanym,
    3) wykazujących inne przewlekłe zaburzenia czynności psychicznych.
   3. ŚDS będzie przyjmował osoby, o których mowa w ust. 2, w miarę wolnych miejsc.
    § 2. 1. Wniosek o skierowanie do ŚDS wraz z wymaganą dokumentacją będzie składany w Gminnym
Ośrodku Pomocy Społecznej w Łapanowie.
      2. Decyzję o skierowaniu do ŚDS wydaje Gminny Ośrodek Pomocy Społecznej w Gdowie.
    § 3. Dowóz uczestników z terenu Gminy Łapanów skierowanych do ŚDS zapewni Gmina Gdów.

                   Wójt Gminy Gdów
                    Zbigniew Wojas
"""

# Uchwała o opłacie targowej, podlaskie — cztery poziomy zagnieżdżenia.
OPLATA_TARGOWA = """
    § 1. Wprowadza się na terenie gminy Kleszczele opłatę targową.
    § 2. 1. Ustala się dzienne stawki opłaty targowej w następującej wysokości:
    1) handel naręczny (sprzedaż z kosza, skrzyni, wiadra) w wysokości 3,00 zł;
    2) sprzedaż z samochodu osobowego, namiotu lub stolika, w tym:
    a) artykułów przemysłowych w wysokości 10,00 zł,
    b) płodów rolnych w wysokości 5,00 zł;
    3) sprzedaż z samochodu dostawczego oraz przyczepy lub wozu konnego.
    2. W przypadku, gdy dla danej sprzedaży właściwa jest więcej niż jedna stawka opłaty targowej,
stosuje się stawkę niższą.
    § 3. Terminem płatności opłaty targowej jest dzień, w którym dokonywana jest sprzedaż.
"""

# Uchwała budżetowa, łódzkie 2022 poz. — tabele dołączone pod własnymi nagłówkami,
# w tabeli `§` oznacza paragraf klasyfikacji budżetowej, a `Rozdział` jej rozdział.
UCHWALA_BUDZETOWA = """
   § 1. Zwiększa się plan dochodów budżetowych o kwotę 209 181,00 zł, zgodnie z tabelą Nr 1 do
niniejszej uchwały.
   § 2. Zwiększa się plan wydatków budżetowych o kwotę 249 181,00 zł, zgodnie z tabelą Nr 2 do
niniejszej uchwały.
  § 3. Uchwała wchodzi w życie z dniem podjęcia.

                                                               Przewodniczący Rady Gminy
                                                                      Jan Kowalski

                                                          Tabela Nr 1 do uchwały Nr XLIV/251/2022
   Dział 801 Oświata i wychowanie
      Rozdział 80153 Zapewnienie uczniom prawa do bezpłatnego dostępu
         § 4210 Zakup materiałów i wyposażenia                        12 000,00
         § 4240 Zakup środków dydaktycznych                            3 500,00
                                                          Tabela Nr 2 do uchwały Nr XLIV/251/2022
   Dział 852 Pomoc społeczna
         § 3110 Świadczenia społeczne                                 40 000,00
"""

# Uchwała o pomniku przyrody, lubuskie 2025 poz. 2374 — załącznik bez numeru.
POMNIK_PRZYRODY = """
    § 1. Uznaje się za pomnik przyrody aleję drzew w miejscowości Gryżyna.
   § 2. W odniesieniu do obiektu wymienionego w § 1 wprowadza się następujące zakazy:
   1) niszczenia, uszkadzania lub przekształcania obiektu lub obszaru;
   2) uszkadzania i zanieczyszczania gleby;
   3) umieszczania tablic reklamowych.
  § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia w Dzienniku Urzędowym
Województwa Lubuskiego.
                                                                            Przewodniczący Rady Gminy
                                                                                        Tomasz Kotlarz

                                                                                      Załącznik
                                                                       do uchwały nr X/63/2025
                                                                           Rady Gminy Bytnica
Wykaz drzew wyznaczonych do wycinki:
      Dąb szypułkowy – Quecus robur; obwód 430 cm; wysokość 22 m.
"""

# Sprawozdanie komisji bezpieczeństwa, podkarpackie 2023 poz. 1553 — numerowane
# wyliczenia są, paragrafów nie ma. Taki akt nie ma budowy przepisu.
SPRAWOZDANIE = """
     Komisja Bezpieczeństwa i Porządku w myśl art. 38a ust. 1 ustawy o samorządzie powiatowym
  jest organem powołanym w celu realizacji zadań Starosty w zakresie zwierzchnictwa nad
  powiatowymi służbami, inspekcjami i strażami.
II. ZADANIA KOMISJI
       Do zadań komisji należy:
 1) ocena zagrożeń porządku publicznego i bezpieczeństwa obywateli na terenie powiatu,
 2) opiniowanie pracy Policji i innych powiatowych służb, inspekcji i straży,
 3) przygotowywanie projektu powiatowego programu zapobiegania przestępczości.
III. SKŁAD KOMISJI
   1. Jan Pelczar - Starosta Krośnieński,
   2. Piotr Przytocki - Prezydent Miasta Krosna.
"""


def _po_sciezce(wynik):
    return {j.sciezka: j for j in wynik.jednostki}


def test_ustep_pierwszy_w_wierszu_paragrafu():
    """`§ 1. 1. Gmina…` — ustęp 1 jest jednostką, nie początkiem zdania paragrafu."""
    w = lj.segmentuj(POROZUMIENIE)
    assert w.powod_odrzucenia is None
    j = _po_sciezce(w)
    assert j["§ 1 ust. 1"].tekst.startswith("Gmina Łapanów powierza")
    assert j["§ 1"].tekst == ""  # cały przepis stoi w ustępach


def test_hierarchia_rodzicow():
    w = lj.segmentuj(POROZUMIENIE)
    j = w.jednostki
    po_sciezce = _po_sciezce(w)
    punkt = po_sciezce["§ 1 ust. 2 pkt 2"]
    assert j[punkt.rodzic].sciezka == "§ 1 ust. 2"
    ustep = j[punkt.rodzic]
    assert j[ustep.rodzic].sciezka == "§ 1"
    assert j[ustep.rodzic].rodzic is None


def test_wiersze_zlamane_sa_sklejane():
    """Treść jednostki ma być jednym ciągiem, bez złamań z `pdftotext -layout`."""
    w = lj.segmentuj(POROZUMIENIE)
    tekst = _po_sciezce(w)["§ 1 ust. 1"].tekst
    assert "\n" not in tekst
    assert "świadczenia usług na rzecz osób" in tekst
    assert tekst.endswith("Gmina Gdów realizację tego zadania przyjmuje.")


def test_podpis_nie_wchodzi_do_ostatniego_paragrafu():
    w = lj.segmentuj(POROZUMIENIE)
    assert "Zbigniew Wojas" not in _po_sciezce(w)["§ 3"].tekst


def test_cztery_poziomy():
    w = lj.segmentuj(OPLATA_TARGOWA)
    assert w.powod_odrzucenia is None
    j = _po_sciezce(w)
    assert j["§ 2 ust. 1 pkt 2 lit. b"].tekst == "płodów rolnych w wysokości 5,00 zł;"
    assert j["§ 2 ust. 1 pkt 2 lit. a"].poziom == "litera"
    # litera b zamyka się przed punktem 3, punkt 3 wisi przy ustępie 1
    punkt3 = j["§ 2 ust. 1 pkt 3"]
    assert w.jednostki[punkt3.rodzic].sciezka == "§ 2 ust. 1"
    # ustęp 2 zamyka wyliczenie i wraca pod paragraf 2
    ustep2 = j["§ 2 ust. 2"]
    assert w.jednostki[ustep2.rodzic].sciezka == "§ 2"


def test_kolejnosc_rosnie_bez_luk():
    w = lj.segmentuj(OPLATA_TARGOWA)
    assert [j.kolejnosc for j in w.jednostki] == list(range(1, len(w.jednostki) + 1))


def test_tabela_budzetowa_nie_daje_paragrafow():
    """`§ 4210` to paragraf klasyfikacji budżetowej, nie jednostka redakcyjna."""
    w = lj.segmentuj(UCHWALA_BUDZETOWA)
    assert w.powod_odrzucenia is None
    paragrafy = [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"]
    assert paragrafy == ["1", "2", "3"]
    assert w.miara["zalacznikow"] == 2
    zalaczniki = [j for j in w.jednostki if j.poziom == "zalacznik"]
    assert [z.oznaczenie for z in zalaczniki] == ["tabela 1", "tabela 2"]
    assert "4210" in zalaczniki[0].tekst
    assert all(z.rodzic is None for z in zalaczniki)


def test_tabela_powolana_w_zdaniu_nie_urywa_korpusu():
    """„zgodnie z tabelą Nr 1 do niniejszej uchwały” stoi w treści, nie jest nagłówkiem."""
    w = lj.segmentuj(UCHWALA_BUDZETOWA)
    assert "zgodnie z tabelą Nr 1" in _po_sciezce(w)["§ 1"].tekst


def test_zalacznik_bez_numeru():
    w = lj.segmentuj(POMNIK_PRZYRODY)
    assert w.powod_odrzucenia is None
    zal = [j for j in w.jednostki if j.poziom == "zalacznik"]
    assert len(zal) == 1
    assert zal[0].sciezka == "zał. 1"
    assert "Dąb szypułkowy" in zal[0].tekst
    assert "Dąb szypułkowy" not in _po_sciezce(w)["§ 3"].tekst


def test_odwolanie_do_paragrafu_w_srodku_zdania_nie_jest_znacznikiem():
    w = lj.segmentuj(POMNIK_PRZYRODY)
    assert _po_sciezce(w)["§ 2"].tekst.startswith("W odniesieniu do obiektu wymienionego w § 1")


def test_sprawozdanie_idzie_do_kolejki():
    """Wyliczenia bez paragrafów to nie budowa przepisu — nie tniemy na domysł."""
    w = lj.segmentuj(SPRAWOZDANIE)
    assert w.jednostki == []
    assert w.powod_odrzucenia == "brak znacznika paragrafu w korpusie"


def test_pusty_tekst_idzie_do_kolejki():
    w = lj.segmentuj("   \n\n  ")
    assert w.jednostki == []
    assert "korpus krótszy" in w.powod_odrzucenia


def test_paragraf_poza_kolejnoscia_odklada_akt():
    """Numeracja jest sprawdzianem: po § 1 nie przychodzi § 7.

    Znacznik poza kolejnością nie tnie, ale zostaje w treści — a znacznik, który
    został w treści, znaczy lukę w numeracji źródła. Cały akt idzie do kolejki.
    """
    tekst = (
        "    § 1. Ustala się regulamin utrzymania czystości i porządku na terenie gminy Bytnica.\n"
        "    § 7. Ten wiersz nie jest siódmym paragrafem, bo drugiego paragrafu jeszcze nie było.\n"
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy Bytnica oraz Sekretarzowi Gminy.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert w.powod_odrzucenia == "znacznik paragrafu został w treści jednostki — luka w numeracji"


def test_paragraf_wtracony_nowelizacja():
    """Po § 1 wolno przyjąć § 1a — tak oznacza się jednostkę wtrąconą."""
    tekst = (
        "    § 1. Ustala się stawkę podstawową w wysokości 30 zł miesięcznie od osoby.\n"
        "    § 1a. Ustala się stawkę podwyższoną w wysokości 90 zł miesięcznie od osoby.\n"
        "    § 2. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "1a", "2"]


def test_jednostka_dluzsza_niz_prog_odklada_akt():
    """Tabela wstawiona pod paragraf bez nagłówka — odkładamy, nie zgadujemy granic."""
    tekst = "    § 1. Ustala się plan wydatków.\n" + ("   pozycja tabeli 1 000,00 zł\n" * 400)
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert "dłuższa niż próg" in w.powod_odrzucenia


def test_znacznik_bez_tresci_odklada_akt():
    tekst = (
        "    § 1. Ustala się regulamin utrzymania czystości i porządku na terenie gminy.\n"
        "    § 2.\n"
        "    § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia w Dzienniku\n"
        "Urzędowym Województwa Lubuskiego, z mocą obowiązującą od dnia 1 stycznia 2026 roku.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert w.powod_odrzucenia == "znacznik bez treści i bez jednostek podrzędnych"


def test_odrzucony_akt_nie_zostawia_ani_jednego_wiersza():
    for tekst in (SPRAWOZDANIE, "   ", "§ 2. Sam drugi paragraf bez pierwszego, więc bez rozbioru."):
        w = lj.segmentuj(tekst)
        if w.powod_odrzucenia:
            assert w.jednostki == []


def test_paragraf_wpleciony_w_wiersz():
    """`… jak w załączniku nr 3 . § 5.1. Tworzy się rezerwę …` — § 5 nie może zginąć."""
    tekst = (
        "   § 4. Ustala się przychody budżetu w łącznej kwocie 7 238 419,00 zł jak w\n"
        "załączniku nr 3 . § 5. 1. Tworzy się rezerwę ogólną w wysokości 70 000,00 zł.\n"
        "   2. Tworzy się rezerwę celową na zarządzanie kryzysowe w wysokości 65 000,00 zł.\n"
        "   § 6. Ustala się limity wydatków na zadania inwestycyjne realizowane w roku 2024.\n"
    )
    w = lj.segmentuj("   § 1. Ustala się plan dochodów budżetu w łącznej wysokości 35 192 636,00 zł.\n"
                     "   § 2. Ustala się plan wydatków budżetu w łącznej wysokości 42 431 055,00 zł.\n"
                     "   § 3. Deficyt budżetu zostanie pokryty przychodami z kredytów i pożyczek.\n" + tekst)
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3", "4", "5", "6"]
    j = _po_sciezce(w)
    assert j["§ 4"].tekst.endswith("jak w załączniku nr 3 .")
    assert j["§ 5 ust. 1"].tekst.startswith("Tworzy się rezerwę ogólną")


def test_odwolanie_do_paragrafu_w_srodku_wiersza_nie_dzieli():
    """`o którym mowa w § 1` nie jest znacznikiem, bo § 1 już był."""
    tekst = (
        "   § 1. Ustala się regulamin dostarczania wody na terenie gminy Bogatynia.\n"
        "   § 2. Wykonanie uchwały, o której mowa w § 1, powierza się Burmistrzowi Miasta.\n"
        "   § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia w dzienniku.\n"
    )
    w = lj.segmentuj(tekst)
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]
    assert "o której mowa w § 1" in _po_sciezce(w)["§ 2"].tekst


def test_powolanie_paragrafu_nie_jest_znacznikiem():
    """`§ 2 ust. 1 otrzymuje brzmienie:` to zdanie uchwały zmieniającej, nie znacznik."""
    tekst = (
        "    § 1. W Uchwale Nr XLIV/374/18 Rady Gminy Ornontowice z dnia 30 maja 2018 r. w sprawie\n"
        "ustalenia wysokości opłat za korzystanie z wychowania przedszkolnego\n"
        "    § 2 ust. 1 otrzymuje nowe brzmienie:\n"
        "    „§ 2. 1. Za każdą rozpoczętą godzinę faktycznego pobytu dziecka w przedszkolu\n"
        "przekraczającą wymiar, odpłatność wynosi 1,44 zł.”.\n"
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy Ornontowice.\n"
        "    § 3. Uchwała podlega ogłoszeniu w Dzienniku Urzędowym Województwa Śląskiego.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]
    j = _po_sciezce(w)
    assert "otrzymuje nowe brzmienie" in j["§ 1"].tekst
    assert j["§ 2"].tekst.startswith("Wykonanie uchwały powierza się")


def test_przeskok_numeru_bez_znacznika_w_korpusie_wchodzi():
    """Po § 2 przychodzi § 4, a trójki nie ma nigdzie — numeracja źródła jest dziurawa.

    Luka jest w numerach, nie w treści: skoro znacznika § 3 nie ma w akcie, nie ma
    też przepisu, który mógłby przepaść. Akt wchodzi z numeracją taką, jaką nadał
    mu wydawca.
    """
    tekst = (
        "    § 1. Przedmiotem niniejszego Porozumienia jest utrzymanie grobów wojennych.\n"
        "    § 2. Przyjmujący przyjmuje do wykonania zadania wymienione w § 1 porozumienia.\n"
        "    § 4. Porozumienie sporządzono w wersji elektronicznej w trzech egzemplarzach.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "4"]


def test_przeskok_gdy_pominiety_numer_stoi_w_korpusie_nadal_odklada():
    """Stary przypadek: § 3 stoi w akcie, tylko nie tam, gdzie go oczekiwano.

    To wada kolejności czytania, nie dziura w numeracji źródła. Przeskoku nie wolno
    przyjąć, bo znacznik istnieje — akt zostaje w kolejce.
    """
    tekst = (
        "    § 1. Ustala się zasady udzielania dotacji celowej na wymianę pieców.\n"
        "    § 3. Dotacja przysługuje po zawarciu umowy z Gminą.\n"
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy Szastarka.\n"
        "    § 4. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert "luka w numeracji" in w.powod_odrzucenia


def test_przeskok_ponad_prog_nadal_odklada():
    """Po § 1 przychodzi § 6 — to nie jest pomyłka redakcyjna, tylko urwany akt."""
    tekst = (
        "    § 1. Ustala się stawki opłaty targowej na terenie Gminy Czempiń dla osób\n"
        "fizycznych, osób prawnych oraz jednostek organizacyjnych nieposiadających\n"
        "osobowości prawnej, dokonujących sprzedaży na targowiskach gminnych.\n"
        "    § 6. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia\n"
        "w Dzienniku Urzędowym Województwa Wielkopolskiego.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert "luka w numeracji" in w.powod_odrzucenia


def test_paragraf_bez_znaku_paragrafu_zostaje_odzyskany():
    """Pominiętemu numerowi zginął znak §, a wiersz otwiera własną treść.

    `3. Dla terenów oznaczonych…` to paragraf, któremu skład zjadł `§`. Przeskok
    wchłonąłby go w treść paragrafu poprzedniego, czyli cicho zgubił przepis.
    Trzeci przebieg dopisuje znak, bo numer wiersza jest dokładnie tym, którego
    numeracja oczekuje — paragraf wraca jako własna jednostka.
    """
    tekst = (
        "    § 1. Dla terenu oznaczonego symbolem K.1 MN ustala się przeznaczenie.\n"
        "    § 2. Dla terenu oznaczonego symbolem K.2 MN ustala się przeznaczenie.\n"
        "    3. Dla terenów oznaczonych symbolami K.3 ZI, K.4 ZI ustala się zieleń izolacyjną.\n"
        "    § 4. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3", "4"]
    assert w.jednostki[2].tekst.startswith("Dla terenów oznaczonych symbolami K.3")


def test_goly_numer_poza_kolejnoscia_nie_dostaje_znaku():
    """Wiersz `4.` po § 1 jest pominiętym numerem, ale nie tym oczekiwanym (2).

    Znaku nie dopisujemy: dopisanie zrobiłoby z wyliczenia paragraf i zostawiło
    lukę 2, 3. Akt zostaje w kolejce do ręki.
    """
    tekst = (
        "    § 1. Dla terenu oznaczonego symbolem K.1 MN ustala się przeznaczenie.\n"
        "    4. Dla terenów oznaczonych symbolami K.3 ZI ustala się zieleń izolacyjną.\n"
        "    § 5. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert w.powod_odrzucenia is not None


def test_przytoczenie_w_cudzyslowie_zostaje_w_paragrafie_zmieniajacym():
    """Uchwała zmieniająca: `§ 4. otrzymuje brzmienie: „§ 4. …”` — przytoczenie nie tnie."""
    tekst = (
        "    § 1. W uchwale nr XI/94/2019 Rady Gminy Walim z dnia 29 października 2019 r.\n"
        "wprowadza się następujące zmiany:\n"
        "    1) § 4. otrzymuje brzmienie: „§ 4. 1. Stypendium za wyniki w nauce może być\n"
        "przyznane uczniowi, który uzyskał średnią ocen co najmniej 4,75.”.\n"
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy Walim.\n"
        "    § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]
    assert "Stypendium za wyniki w nauce" in _po_sciezce(w)["§ 1 pkt 1"].tekst


def test_przytoczenie_w_cudzyslowie_prostym():
    """Skład PDF-a bywa daje cudzysłów prosty — przytoczenie rozpoznajemy tak samo."""
    tekst = (
        "    § 1. W uchwale nr XIV/97/2020 wprowadza się zmianę:\n"
        "    3) § 10. otrzymuje brzmienie \"§ 10. Ustala się dotacje udzielone z budżetu gminy\n"
        "w wysokości 120 000 zł.\".\n"
        "    § 2. Wykonanie uchwały powierza się Burmistrzowi.\n"
        "    § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]


def test_przytoczenie_bez_cudzyslowu_po_zwrocie_zmieniajacym():
    """`…który w pkt 3 otrzymuje brzmienie: § 6. Odpłatność…` — cytat bez cudzysłowu."""
    tekst = (
        "    § 1. Ustala się odpłatność za pobyt w mieszkaniu chronionym.\n"
        "    § 2. Zmienia się § 6 uchwały nr XIX/120/2020 Rady Gminy Jemielno z dnia\n"
        "23 września 2020 roku, który w pkt 3 otrzymuje brzmienie: § 6. Odpłatność za pobyt\n"
        "w mieszkaniu chronionym ustala kierownik ośrodka pomocy społecznej.\n"
        "    § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]


def test_przeskok_w_srodku_wiersza_tez_wchodzi():
    """Znacznik po przeskoku bywa wpleciony w wiersz — sprawdzian ma być ten sam."""
    tekst = (
        "    § 1. Ustala się stawki podatku od nieruchomości na rok 2020.\n"
        "    § 2. Wykonanie uchwały powierza się Prezydentowi Miasta Legnicy. § 4. Traci moc\n"
        "uchwała nr XXVI/254/16 Rady Miejskiej Legnicy z dnia 28 listopada 2016 r.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "4"]


def test_powtorzony_numer_paragrafu_nadal_odklada():
    """Źródło ma dwa razy § 3 — to nadal wada materiału, nie przytoczenie."""
    tekst = (
        "    § 1. Podwyższa się kryterium dochodowe do 150 %.\n"
        "    § 2. Zwalnia się z opłaty właścicieli nieruchomości zamieszkałych.\n"
        "    § 3. Wykonanie uchwały powierza się Wójtowi Gminy Złotoryja. § 3. Uchwała wchodzi\n"
        "w życie po upływie 14 dni od dnia ogłoszenia w Dzienniku Urzędowym.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert "luka w numeracji" in w.powod_odrzucenia


def test_akt_zmieniajacy_powoluje_cudza_numeracje_bez_cudzyslowu():
    """`wprowadza się następujące zmiany: § 11. ust. 2 …` — cudza numeracja, nie luka."""
    tekst = (
        "    § 1. W uchwale nr XIII/80/19 Rady Gminy Wądroże Wielkie z dnia 30 grudnia 2019 r.\n"
        "wprowadza się następujące zmiany: § 11. ust. 2 otrzymuje brzmienie: opłata za pojemnik\n"
        "o pojemności 1100 l wynosi 54 zł.\n"
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy Wądroże Wielkie.\n"
        "    § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]


def test_zwykly_akt_z_luka_nie_korzysta_z_ulgi_dla_zmieniajacych():
    """Akt, który niczego nie zmienia, z luką w numeracji nadal idzie do kolejki."""
    tekst = (
        "    § 1. Ustala się regulamin dostarczania wody i odprowadzania ścieków na terenie\n"
        "gminy, określający zasady przyłączania nieruchomości do sieci wodociągowej.\n"
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy, który przedstawi radzie\n"
        "sprawozdanie z jej realizacji. § 7. Uchwała wchodzi w życie po upływie 14 dni\n"
        "od dnia ogłoszenia w Dzienniku Urzędowym Województwa Dolnośląskiego.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.jednostki == []
    assert "luka w numeracji" in w.powod_odrzucenia


def test_zywa_pagina_dziennika_nie_jest_trescia():
    """Pagina powtarzana na każdej stronie, po OCR bez liter, odpada przed rozbiorem."""
    tekst = (
        "    § 1. Ustala się stawki opłat za gospodarowanie odpadami komunalnymi.\n"
        "Dz enn k U zędowy Wo ewódz wa Do noś ąsk ego\n"
        "– 30 – Poz 35\n"
        "    § 2. Wykonanie uchwały powierza się Burmistrzowi Miasta.\n"
        "    § 3. Uchwała wchodzi w życie po upływie 14 dni od dnia ogłoszenia.\n"
    )
    w = lj.segmentuj(tekst)
    assert w.powod_odrzucenia is None
    assert "Dz enn k" not in " ".join(j.tekst for j in w.jednostki)


# ── blok tabelaryczny wsunięty pod paragraf bez nagłówka załącznika ─────────────

def _akt_z_tabela(wiersze_tabeli: str) -> str:
    return (
        "    § 1. Ustala się zmiany w planie dochodów budżetu gminy na rok 2020 zgodnie\n"
        "z poniższym zestawieniem.\n"
        + wiersze_tabeli +
        "    § 2. Wykonanie uchwały powierza się Wójtowi Gminy.\n"
        "    § 3. Uchwała wchodzi w życie z dniem podjęcia.\n"
    )


TABELA = (
    "    Dział   Rozdział     §        Nazwa                       Zwiększenia\n"
    "    600                           Transport i łączność           15 000,00\n"
    "            60016                 Drogi publiczne gminne         15 000,00\n"
    "                        4300      Zakup usług pozostałych        15 000,00\n"
)


def test_blok_tabelaryczny_idzie_do_zalacznika_a_akt_przechodzi():
    """Tabela bez nagłówka nie jest treścią przepisu — wychodzi z korpusu osobno."""
    tekst = _akt_z_tabela(TABELA * 30)
    w = lj.segmentuj(tekst, "zmiany w planie dochodów budżetu gminy na rok 2020")
    assert w.powod_odrzucenia is None
    assert [j.oznaczenie for j in w.jednostki if j.poziom == "paragraf"] == ["1", "2", "3"]
    tabele = [j for j in w.jednostki
              if j.poziom == "zalacznik" and j.oznaczenie.startswith("tabela bez nagłówka")]
    assert len(tabele) == 1
    assert "Drogi publiczne gminne" in tabele[0].tekst
    assert "Drogi publiczne gminne" not in " ".join(
        j.tekst for j in w.jednostki if j.poziom == "paragraf")


def test_blok_ze_znacznikiem_paragrafu_nie_jest_wycinany():
    """Warunek twardy: blok niosący znacznik paragrafu zostaje w korpusie."""
    tabela = TABELA.replace("    600  ", "    § 7. ")
    w = lj.segmentuj(_akt_z_tabela(tabela * 30), None)
    assert w.powod_odrzucenia in lj.POWODY_TABELI


def test_wyciecie_nie_rusza_aktu_ktory_i_tak_przechodzi():
    """Rozbiór idzie drugi raz wyłącznie po odrzuceniu bramką tabelaryczną."""
    tekst = _akt_z_tabela(TABELA)
    w = lj.segmentuj(tekst, None)
    assert w.powod_odrzucenia is None
    assert not [j for j in w.jednostki if str(j.oznaczenie).startswith("tabela bez")]
    assert "Drogi publiczne gminne" in " ".join(
        j.tekst for j in w.jednostki if j.poziom == "paragraf")


def test_stary_przypadek_nadal_trafia_do_kolejki():
    """Jednostka przerośnięta tekstem, który nie jest tabelą, nadal idzie do kolejki."""
    zdanie = ("Na terenie oznaczonym symbolem MN dopuszcza się zabudowę mieszkaniową "
              "jednorodzinną wraz z niezbędną infrastrukturą techniczną. ")
    w = lj.segmentuj(_akt_z_tabela(zdanie * 200 + "\n"), None)
    assert w.jednostki == []
    assert w.powod_odrzucenia in lj.POWODY_TABELI


def test_przedmiot_aktu_musi_zostac_w_czesci_zachowanej():
    """Bramka metryki: blok niosący przedmiot aktu nie jest tabelą do wycięcia."""
    tekst = _akt_z_tabela(TABELA * 30)
    w = lj.segmentuj(tekst, "Drogi publiczne gminne zestawienie zwiększeń 60016 4300")
    assert w.powod_odrzucenia in lj.POWODY_TABELI
