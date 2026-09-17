"""Krok 3. Złożenie wykazu zbiorczego aktów prawnych.

Jeden wiersz na akt, nie na pozycję rejestru. Obwieszczenie ogłaszające tekst
jednolity nie jest osobnym aktem — jest kolejnym brzmieniem aktu macierzystego
i w wykazie występuje jako pozycja łańcucha, a nie jako własny wiersz.

Wynik: zrodla/01-akty-prawne/wykaz/akty-wykaz.jsonl
"""

import collections
import json
import os
import re
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from reguly import (  # noqa: E402
    KATALOG_WYCIAGU,
    KATALOG_WYNIKU,
    KATALOG_ZRODEL,
    PLIK_REJESTRU,
)

PLIK_WYKAZU = os.path.join(KATALOG_WYCIAGU, "akty-wykaz.jsonl")

# Typy aktów, które tworzą prawo. Reszta (obwieszczenia, komunikaty, listy,
# postanowienia o powołaniu) też trafia do wykazu, ale przy nich brak daty
# wejścia w życie nie jest wadą, bo jej po prostu nie mają.
TYPY_NORMATYWNE = {
    "Ustawa", "Rozporządzenie", "Dekret", "Uchwała", "Zarządzenie",
    "Umowa międzynarodowa", "Konwencja", "Protokół", "Traktat", "Układ",
    "Porozumienie", "Statut", "Przepisy", "Instrukcja",
}

# Czytelność maszynowa postaci tekstu. Liczy się to, ile pracy dzieli plik od
# gotowego do wyszukiwania tekstu jednostek redakcyjnych.
CZYTELNOSC = {
    "przepisane": 5,        # przepisany ręcznie ze skanu, bez warstwy OCR
    "nalegalu": 4,          # czysty Markdown z podziałem na artykuły
    "wersje-tekstow": 4,    # czysty tekst wyciągnięty przy poprzednim przebiegu
    "eli-sejm-html": 3,     # tekst w znacznikach, do odarcia jednym przejściem
    "eli-U": 2,             # PDF z warstwą tekstową
    "eli-T": 2,
    "eli-sejm-pdf": 2,
    "stara-baza-jednostki": 1,  # treść wtórna, bez świadectwa pochodzenia
    "eli-W": 0,             # format biurowy, treści nie oceniono
}

# Postać tekstu w rozumieniu ELI, przypisana korpusowi.
POSTAC = {
    "eli-U": "U",
    "eli-T": "T",
    "eli-W": "W",
    "eli-sejm-html": "H",
    "eli-sejm-pdf": "O",
    "nalegalu": "MD-CC0",
    "przepisane": "PRZEPISANY",
    "wersje-tekstow": "T-TXT",
    "stara-baza-jednostki": "JEDNOSTKI",
}

# Wady, które czynią plik bezużytecznym jako tekst aktu. Plik z taką wadą
# może zostać wybrany jako najlepszy tylko wtedy, gdy nie ma nic innego —
# i wtedy akt dostaje jawne oznaczenie, że najlepsze, co jest, jest złe.
WADY_DYSKWALIFIKUJACE = {
    "plik-pusty",
    "plik-nieodczytany",
    "strona-zapory",
    "zaslepka-html",
    "brak-tresci",
    "pdf-bez-warstwy-tekstowej",
    "belkot-ocr",
    "json-nieczytelny",
    "zstd-nieodczytany",
}

KLUCZ_ZMIENIAJACE = "Akty zmieniające"
KLUCZ_NOWELIZACJE_PO_TJ = "Nowelizacje po tekście jednolitym"

_DATA_Z_TYTULU = re.compile(
    r"z\s+dnia\s+(\d{1,2})\s+([a-ząćęłńóśźż]+)\s+((?:1[89]|20)\d{2})", re.IGNORECASE
)

# Własna data aktu stoi w tytule zaraz po nazwie rodzaju aktu i nazwie organu,
# a nazwa organu pisana jest wielkimi literami: „Rozporządzenie Ministra
# Finansów z dnia...". Jeżeli przed „z dnia" pojawia się wyraz małą literą,
# data należy już do aktu przywołanego — „Dekret w sprawie zmiany dekretu
# z dnia 30 grudnia 1918 r.", „Instrukcja do ordynacji wyborczej do Sejmu
# Ustawodawczego z dnia 28 listopada 1918 r.". Bez tego warunku co dziesiąty
# tytuł zmieniający dawał fałszywą niezgodność daty.
_WYRAZ_TYTULU = re.compile(r"[^\W\d_]+", re.UNICODE)
MIESIACE = {
    "stycznia": 1, "lutego": 2, "marca": 3, "kwietnia": 4, "maja": 5,
    "czerwca": 6, "lipca": 7, "sierpnia": 8, "września": 9,
    "października": 10, "listopada": 11, "grudnia": 12,
}


def data_z_tytulu(tytul):
    if not tytul:
        return None
    dopasowanie = _DATA_Z_TYTULU.search(tytul)
    if not dopasowanie:
        return None
    poprzedza = tytul[: dopasowanie.start()]
    wyrazy = _WYRAZ_TYTULU.findall(poprzedza)
    if not wyrazy or any(not wyraz[0].isupper() for wyraz in wyrazy):
        # Data dotyczy aktu przywołanego w tytule, nie tego aktu.
        return None
    dzien, miesiac, rok = dopasowanie.groups()
    numer = MIESIACE.get(miesiac.lower())
    if not numer:
        return None
    return f"{int(rok):04d}-{numer:02d}-{int(dzien):02d}"


def wczytaj_pliki():
    """ELI -> lista opisów plików. Jeden plik może należeć do kilku pozycji."""
    wedlug_eli = collections.defaultdict(list)
    for nazwa in ("indeks-plikow.jsonl", "indeks-starych.jsonl"):
        sciezka = os.path.join(KATALOG_WYNIKU, nazwa)
        if not os.path.exists(sciezka):
            continue
        with open(sciezka, encoding="utf-8") as plik:
            for wiersz in plik:
                wpis = json.loads(wiersz)
                for eli in wpis.get("eli") or []:
                    wedlug_eli[eli].append(wpis)
    return wedlug_eli


def wczytaj_hf():
    """ELI -> metryka z korpusu HuggingFace. Bierzemy wyłącznie metrykę:
    treść w tym zbiorze pochodzi w 42,6 % z OCR i dla rocznika 2000 jest
    nieczytelna w 98,9 % przypadków, więc do tekstu się nie nadaje."""
    sciezka = os.path.join(KATALOG_ZRODEL, "hf-poland-laws", "laws.parquet")
    if not os.path.exists(sciezka):
        return {}
    sys.path.insert(0, "/danaco/programy/srodowiska/dane/lib/python3.13/site-packages")
    try:
        import pyarrow.parquet as pq
    except ImportError:
        print("UWAGA: brak pyarrow — pomijam korpus HuggingFace")
        return {}
    tabela = pq.read_table(
        sciezka, columns=["eli", "law_status", "article_count", "date"]
    )
    wynik = {}
    for eli, status, artykulow, data in zip(
        tabela["eli"].to_pylist(),
        tabela["law_status"].to_pylist(),
        tabela["article_count"].to_pylist(),
        tabela["date"].to_pylist(),
    ):
        if not eli:
            continue
        klucz = eli.rsplit("/", 3)
        if len(klucz) == 4:
            identyfikator = "/".join(klucz[1:])
            wynik[identyfikator] = {
                "law_status": status,
                "article_count": artykulow,
                "date": data,
            }
    return wynik


def wczytaj_stara_baze():
    """ELI -> rekord starej bazy Danaco (skrót, dziedzina, rola tekstu jednolitego)."""
    wynik = {}
    sciezka_zrodel = os.path.join(KATALOG_WYCIAGU, "akty", "akty_zrodlo.0001.jsonl.zst")
    skrot_na_eli = {}
    if os.path.exists(sciezka_zrodel):
        proces = subprocess.run(["zstd", "-dc", sciezka_zrodel], capture_output=True)
        for wiersz in proces.stdout.decode("utf-8", "replace").splitlines():
            if wiersz.strip():
                rekord = json.loads(wiersz)
                if rekord.get("skrot") and rekord.get("eli"):
                    skrot_na_eli[rekord["skrot"]] = rekord["eli"]
    sciezka_aktow = os.path.join(KATALOG_WYCIAGU, "akty", "akty.0001.jsonl.zst")
    if not os.path.exists(sciezka_aktow):
        return wynik
    proces = subprocess.run(["zstd", "-dc", sciezka_aktow], capture_output=True)
    for wiersz in proces.stdout.decode("utf-8", "replace").splitlines():
        if not wiersz.strip():
            continue
        rekord = json.loads(wiersz)
        skrot = rekord.get("skrot")
        eli = skrot_na_eli.get(skrot, skrot if skrot and "/" in skrot else None)
        if not eli:
            continue
        wynik.setdefault(eli, []).append(
            {
                "skrot": skrot,
                "dziedzina": rekord.get("dziedzina"),
                "rola_tj": rekord.get("rola_tj"),
                "status": rekord.get("status"),
                "publikator": rekord.get("publikator"),
            }
        )
    return wynik


def data_ostatniej_nowelizacji(pozycja, dzis):
    """Daty nowelizacji aktu, z rozdzieleniem zmian już obowiązujących od
    ogłoszonych z odroczonym terminem.

    Rozdzielenie jest konieczne, bo rejestr zna zmiany wchodzące w życie za
    kilka lat (Kodeks cywilny ma wpis z datą 2028-11-01). Zmiana, która jeszcze
    nie weszła w życie, nie czyni dzisiejszego tekstu nieaktualnym — liczenie
    jej do aktualności oznaczałoby setki fałszywych ostrzeżeń przy aktach,
    których tekst jest w tej chwili poprawny."""
    zmieniajace = (pozycja.get("references") or {}).get(KLUCZ_ZMIENIAJACE) or []
    daty = [w.get("date") for w in zmieniajace if w.get("date")]
    obowiazujace = [d for d in daty if d <= dzis]
    przyszle = [d for d in daty if d > dzis]
    return {
        "ostatnia_obowiazujaca": max(obowiazujace) if obowiazujace else None,
        "najblizsza_przyszla": min(przyszle) if przyszle else None,
        "zmieniajacych": len(zmieniajace),
        "zmian_z_data": len(daty),
    }


def oceń_kandydata(
    wpis, eli_pliku, eli_najnowszy, data_odciecia, nowelizacja_po, kolejnosc
):
    """Ocena pojedynczego pliku jako kandydata na najlepszy tekst aktu."""
    korpus = wpis["korpus"]
    wady = set(wpis.get("wady") or [])
    wadliwy = bool(wady & WADY_DYSKWALIFIKUJACE)

    if korpus == "eli-U":
        # Typ U w ELI to tekst ujednolicony, utrzymywany przez wydawcę na stan
        # bieżący. To jedyna postać, przy której o aktualności nie trzeba
        # wnioskować z dat.
        stopien = 3
        powod = "tekst ujednolicony ELI (typ U) — wydawca utrzymuje go na stan bieżący"
    elif eli_pliku != eli_najnowszy:
        stopien = 0
        powod = (
            f"tekst pochodzi z pozycji {eli_pliku}, a najnowszą pozycją "
            f"łańcucha jest {eli_najnowszy}"
        )
    elif nowelizacja_po is True:
        stopien = 1
        powod = (
            f"tekst z najnowszej pozycji łańcucha ({eli_pliku}), ale po niej "
            f"weszły w życie nowelizacje (ostatnia {data_odciecia})"
        )
    elif nowelizacja_po is False:
        stopien = 2
        powod = (
            f"tekst z najnowszej pozycji łańcucha ({eli_pliku}); rejestr nie "
            f"wykazuje nowelizacji wchodzących w życie po tej pozycji"
        )
    else:
        stopien = 1
        powod = (
            "nie da się rozstrzygnąć aktualności: rejestr wykazuje nowelizacje "
            "bez daty wejścia w życie"
        )

    return {
        "korpus": korpus,
        "postac": POSTAC.get(korpus, "?"),
        "eli_pozycji": eli_pliku,
        "sciezka": wpis["sciezka"],
        "znakow": wpis.get("znakow"),
        "wady": sorted(wady),
        "_stopien": stopien,
        "_powod": powod,
        "_wadliwy": wadliwy,
        "_czytelnosc": 0 if wadliwy else CZYTELNOSC.get(korpus, 0),
        # Miejsce pozycji w łańcuchu. Akt bywa objęty kilkunastoma tekstami
        # jednolitymi i każdy ma własny plik ujednolicony; przy równym stopniu
        # aktualności bierzemy ten z najpóźniejszego obwieszczenia.
        "_kolejnosc": kolejnosc,
    }


def sprawdz_nienaruszalnosc():
    """Ścieżki plików, których rozmiar zmienił się po zaindeksowaniu.

    Katalog eli-T był w chwili skanu zasilany przez inne pobieranie. Porównanie
    rozmiaru jest tu lepsze od czasu zapisu, bo cały korpus pobrano tego samego
    dnia i czas zapisu nie odróżnia pliku gotowego od dopisywanego."""
    zmienione = set()
    sciezka = os.path.join(KATALOG_WYNIKU, "indeks-plikow.jsonl")
    with open(sciezka, encoding="utf-8") as plik:
        for wiersz in plik:
            wpis = json.loads(wiersz)
            if wpis.get("rozmiar") is None:
                continue
            try:
                if os.path.getsize(wpis["sciezka"]) != wpis["rozmiar"]:
                    zmienione.add(wpis["sciezka"])
            except OSError:
                zmienione.add(wpis["sciezka"])
    return zmienione


def main():
    start = time.time()
    with open(PLIK_REJESTRU, encoding="utf-8") as plik:
        rejestr = json.load(plik)
    with open(os.path.join(KATALOG_WYNIKU, "lancuchy.json"), encoding="utf-8") as plik:
        lancuchy = json.load(plik)
    with open(
        os.path.join(KATALOG_WYNIKU, "lancuchy-usterki.json"), encoding="utf-8"
    ) as plik:
        usterki_lancuchow = json.load(plik)
    cykle = set(usterki_lancuchow["cykle"])
    wielu_rodzicow = set(usterki_lancuchow["wielu_rodzicow"])
    niezgodne_zwrotne = {
        w["eli"] for w in usterki_lancuchow["niezgodnosci_odsylacza_zwrotnego"]
    }

    pliki = wczytaj_pliki()
    print(f"pozycji z plikiem: {len(pliki)}", flush=True)
    hf = wczytaj_hf()
    print(f"HuggingFace: {len(hf)} pozycji", flush=True)
    stara = wczytaj_stara_baze()
    print(f"stara baza: {len(stara)} pozycji", flush=True)

    dzis = time.strftime("%Y-%m-%d")
    zmienione_po_skanie = sprawdz_nienaruszalnosc()
    print(f"plików zmienionych po zaindeksowaniu: {len(zmienione_po_skanie)}", flush=True)

    licznik = collections.Counter()
    with open(PLIK_WYKAZU, "w", encoding="utf-8") as wyjscie:
        for korzen in sorted(lancuchy):
            pozycja = rejestr[korzen]
            czlonkowie = lancuchy[korzen]
            wszystkie = [korzen] + list(czlonkowie)

            def klucz_pozycji(eli):
                rekord = rejestr.get(eli) or {}
                return (rekord.get("year") or 0, rekord.get("pos") or 0)

            wszystkie.sort(key=klucz_pozycji)
            eli_najnowszy = wszystkie[-1]

            wady = []
            nowelizacje = data_ostatniej_nowelizacji(pozycja, dzis)
            data_zmiany = nowelizacje["ostatnia_obowiazujaca"]
            zmieniajacych = nowelizacje["zmieniajacych"]
            czy_nowelizowany = zmieniajacych > 0
            kolejnosc = {eli: numer for numer, eli in enumerate(wszystkie)}

            # Czy po najnowszej pozycji łańcucha weszła w życie nowelizacja.
            # Najpierw pytamy rejestr wprost, bo przy tekstach jednolitych sam
            # prowadzi taki wykaz; dopiero gdy go nie ma, porównujemy daty.
            rekord_najnowszy = rejestr.get(eli_najnowszy) or {}
            po_tj = (rekord_najnowszy.get("references") or {}).get(
                KLUCZ_NOWELIZACJE_PO_TJ
            )
            if po_tj:
                nowelizacja_po = True
            elif not czy_nowelizowany:
                nowelizacja_po = False
            elif nowelizacje["zmian_z_data"] == 0:
                nowelizacja_po = None
                wady.append("nowelizacje-bez-daty-wejscia-w-zycie")
            elif data_zmiany is None:
                # Wszystkie znane nowelizacje mają odroczony termin wejścia
                # w życie, więc dzisiejszy tekst jest jeszcze poprawny.
                nowelizacja_po = False
            else:
                data_pozycji = (
                    rekord_najnowszy.get("announcementDate")
                    or rekord_najnowszy.get("validFrom")
                )
                if not data_pozycji:
                    nowelizacja_po = None
                    wady.append("brak-daty-najnowszej-pozycji-lancucha")
                else:
                    nowelizacja_po = data_zmiany > data_pozycji

            kandydaci = []
            for eli in wszystkie:
                for wpis in pliki.get(eli, []):
                    kandydaci.append(
                        oceń_kandydata(
                            wpis,
                            eli,
                            eli_najnowszy,
                            data_zmiany,
                            nowelizacja_po,
                            kolejnosc.get(eli, 0),
                        )
                    )
            kandydaci.sort(
                key=lambda k: (
                    -k["_stopien"],
                    -k["_kolejnosc"],
                    k["_wadliwy"],
                    -k["_czytelnosc"],
                    -(k["znakow"] or 0),
                )
            )

            if kandydaci:
                najlepszy = kandydaci[0]
                if najlepszy["_stopien"] >= 2:
                    odpowiada, powod_stanu = True, najlepszy["_powod"]
                elif najlepszy["_stopien"] == 0 or nowelizacja_po is True:
                    odpowiada, powod_stanu = False, najlepszy["_powod"]
                else:
                    odpowiada, powod_stanu = "nieustalone", najlepszy["_powod"]
                if najlepszy["_wadliwy"]:
                    wady.append("najlepszy-tekst-wadliwy")
                    for kod in najlepszy["wady"]:
                        if kod in WADY_DYSKWALIFIKUJACE:
                            wady.append(f"najlepszy-tekst:{kod}")
                for kod in najlepszy["wady"]:
                    if kod == "zla-diakrytyka-univers-pl":
                        wady.append("najlepszy-tekst:zla-diakrytyka-univers-pl")
                if odpowiada is False:
                    wady.append("tekst-nieaktualny")
                opis_najlepszego = {
                    "postac": najlepszy["postac"],
                    "korpus": najlepszy["korpus"],
                    "eli_pozycji": najlepszy["eli_pozycji"],
                    "sciezka": najlepszy["sciezka"],
                    "znakow": najlepszy["znakow"],
                    "wady": najlepszy["wady"],
                }
            else:
                najlepszy = None
                opis_najlepszego = None
                odpowiada = "nieustalone"
                powod_stanu = "brak jakiegokolwiek pliku treści dla aktu i jego łańcucha"
                wady.append("brak-pliku-tresci")

            # Rejestr deklaruje postacie tekstu; sprawdzamy, czy każda ma
            # odpowiednik na dysku. Brak pobrania nie jest wadą materiału,
            # tylko luką pokrycia — trzymamy to w osobnym polu, bo inaczej
            # 140 tysięcy niepobranych skanów przykryłoby wady rzeczywiste.
            obecne_postacie = {k["postac"] for k in kandydaci}
            braki_pokrycia = []
            postacie_w_rejestrze = set()
            for eli in wszystkie:
                rekord = rejestr.get(eli) or {}
                for tekst in rekord.get("texts") or []:
                    typ = tekst.get("type")
                    # Typ I pomijamy: jest bajtowym duplikatem typu O we
                    # wszystkich 164 294 przypadkach, więc liczony osobno
                    # podwajałby zarówno pokrycie, jak i braki.
                    if typ in (None, "I"):
                        continue
                    postacie_w_rejestrze.add(typ)
                    if typ not in obecne_postacie:
                        braki_pokrycia.append(f"nie-pobrano-postaci-tekstu:{typ}")
            braki_pokrycia = sorted(set(braki_pokrycia))
            wady = sorted(set(wady))

            if korzen in cykle:
                wady.append("cykl-odsylaczy-tekstu-jednolitego")
            if korzen in wielu_rodzicow:
                wady.append("obwieszczenie-dla-wielu-aktow-macierzystych")
            for eli in wszystkie:
                if eli in wielu_rodzicow:
                    wady.append("lancuch-zawiera-obwieszczenie-wielu-aktow")
                    break
            if korzen in niezgodne_zwrotne:
                wady.append("niezgodny-odsylacz-zwrotny-tekstu-jednolitego")

            # Kontrola metryki.
            tytul = pozycja.get("title")
            data_aktu = pozycja.get("announcementDate")
            data_tyt = data_z_tytulu(tytul)
            if data_tyt and data_aktu and data_tyt != data_aktu:
                wady.append("data-aktu-niezgodna-z-tytulem")
            if not data_aktu:
                wady.append("brak-daty-aktu")
            typ_aktu = pozycja.get("type")
            w_mocy_txt = pozycja.get("inForce")
            w_mocy = (
                True if w_mocy_txt == "IN_FORCE"
                else False if w_mocy_txt == "NOT_IN_FORCE"
                else None
            )
            if typ_aktu in TYPY_NORMATYWNE and not pozycja.get("entryIntoForce"):
                wady.append("brak-daty-wejscia-w-zycie")

            metryka_hf = hf.get(korzen)
            if metryka_hf:
                status_hf = metryka_hf.get("law_status")
                if status_hf == "current" and w_mocy is False:
                    wady.append("status-niezgodny-z-korpusem-hf")
                if status_hf in ("repealed", "expired") and w_mocy is True:
                    wady.append("status-niezgodny-z-korpusem-hf")

            # Plik zmieniony po zaindeksowaniu. Katalog eli-T był zasilany
            # przez inny proces, więc sprawdzamy nie czas zapisu (cały korpus
            # pobrano tego samego dnia, więc czas nic nie rozstrzyga), tylko
            # czy rozmiar pliku zgadza się z zapisanym w indeksie.
            if najlepszy and najlepszy["sciezka"] in zmienione_po_skanie:
                wady.append("plik-zmieniony-po-zaindeksowaniu")

            zrodla = [
                {
                    "korpus": k["korpus"],
                    "postac": k["postac"],
                    "eli_pozycji": k["eli_pozycji"],
                    "sciezka": k["sciezka"],
                    "znakow": k["znakow"],
                    "wady": k["wady"],
                }
                for k in kandydaci
            ]
            if metryka_hf:
                zrodla.append(
                    {
                        "korpus": "hf-poland-laws",
                        "postac": "metryka",
                        "eli_pozycji": korzen,
                        "law_status": metryka_hf.get("law_status"),
                        "artykulow": metryka_hf.get("article_count"),
                    }
                )
            for rekord_starej in stara.get(korzen, []):
                zrodla.append(
                    {
                        "korpus": "stara-baza",
                        "postac": "metryka",
                        "eli_pozycji": korzen,
                        "skrot": rekord_starej["skrot"],
                        "rola_tj": rekord_starej["rola_tj"],
                        "dziedzina": rekord_starej["dziedzina"],
                    }
                )

            wiersz = {
                "eli": korzen,
                "publikator": pozycja.get("publisher"),
                "rok": pozycja.get("year"),
                "pozycja": pozycja.get("pos"),
                "adres_publikacyjny": pozycja.get("displayAddress"),
                "tytul": tytul,
                "typ": typ_aktu,
                "status": pozycja.get("status"),
                "w_mocy": w_mocy,
                "data_aktu": data_aktu,
                "data_aktu_z_tytulu": data_tyt,
                "wejscie_w_zycie": pozycja.get("entryIntoForce"),
                "wazny_od": pozycja.get("validFrom"),
                "data_uchylenia": pozycja.get("repealDate"),
                "czy_nowelizowany": czy_nowelizowany,
                "aktow_zmieniajacych": zmieniajacych,
                "data_ostatniej_nowelizacji": data_zmiany,
                "najblizsza_nowelizacja_przyszla": nowelizacje["najblizsza_przyszla"],
                "pozycje_lancucha": [
                    {
                        "eli": eli,
                        "rola": "akt macierzysty" if eli == korzen else "tekst jednolity",
                        "rok": (rejestr.get(eli) or {}).get("year"),
                        "pozycja": (rejestr.get(eli) or {}).get("pos"),
                        "data_ogloszenia": (rejestr.get(eli) or {}).get(
                            "announcementDate"
                        ),
                        "adres_publikacyjny": (rejestr.get(eli) or {}).get(
                            "displayAddress"
                        ),
                    }
                    for eli in wszystkie
                ],
                "najlepszy_tekst": opis_najlepszego,
                "tekst_odpowiada_stanowi_biezacemu": odpowiada,
                "powod_oceny_stanu": powod_stanu,
                "wady": sorted(set(wady)),
                "postacie_w_rejestrze": sorted(postacie_w_rejestrze),
                "braki_pokrycia": braki_pokrycia,
                "zrodla": zrodla,
            }
            wyjscie.write(json.dumps(wiersz, ensure_ascii=False) + "\n")
            licznik["aktow"] += 1
            if licznik["aktow"] % 20000 == 0:
                print(f"{licznik['aktow']} aktów ({time.time()-start:.0f} s)", flush=True)

    print(
        f"gotowe: {licznik['aktow']} aktów w {time.time()-start:.0f} s -> {PLIK_WYKAZU}",
        flush=True,
    )


if __name__ == "__main__":
    main()
