"""Naprawa n149: sygnatury, rodzaj i data orzeczeń ETPCz w bibliotece Danaco LEX (24.09.2026).

Zakres: wyłącznie gałąź zrodla_biblioteka/orzeczenia/europejski-trybunal-praw-czlowieka.

Sygnaturą orzeczenia ETPCz jest numer skargi. Część plików niesie w metryczce i nazwie numer
innej skargi — cytowanej w treści (np. 11945/86 = Ugurlukoc c. Allemagne w decyzji w sprawie
Rudzińska przeciwko Polsce) albo krajowej sygnatury (III SPP 113/04, K 24/98, IC 214/93).

Co robi skrypt:
1. Sygnatura z nagłówka treści. Nagłówek = treść do pierwszego wiersza „THE FACTS”, „EN FAIT”,
   „PROCEDURE”, „STATEMENT OF FACTS”, „SUBJECT MATTER OF THE CASE” (i odpowiedników),
   najwyżej 2500 znaków. Znaczniki numeru: „Application(s)
   no(s).”, „Requête(s) n o/no/n°”, „skarga nr/numer”, „Wniosek nr”, „жалоба №”, „Predstavka
   br”, „Başvuru no.”, „Ərizə №”, „գանգատ թիվ”, „Sentencia”, „X/POLONYA (…”, w biuletynach rosyjskich
   „[X v. Poland] (№ …)” w pierwszych sześciu wierszach oraz „… против Польши » - 12345/67”.
   Zbierane są WSZYSTKIE numery nagłówka. Sygnatura z metryczki jest wśród nich — plik zostaje.
   Nie ma jej — nowa sygnatura to pierwszy numer nagłówka, chyba że:
   * nagłówek mówi o skargach połączonych („and 4 other applications”, „see list appended”,
     „autres requêtes”) i numer z metryczki występuje w treści — plik zostaje (skarga
     połączona, powód „skarga-polaczona” w wykazie pominiętych);
   * numer z metryczki stoi w nagłówku poza znacznikiem i może być numerem skargi (rok 55–99
     albo 00–26) — plik zostaje (niejednoznaczne). „2014/50” (numer noty informacyjnej) nie
     może być numerem skargi i tej ostrożności nie podlega.
2. Brak numeru w nagłówku, biuletyn rosyjski z kilkoma sprawami („[Driza v. Albania] (№ 33771/02)”,
   „[Luczak v. Poland] (№ 77782/01)”, „Постановление от 27 ноября 2007 г.”): sygnatura z metryczki
   nie jest numerem żadnej sprawy polskiej biuletynu — nowa sygnatura to numer jedynej sprawy
   polskiej (przy kilku — tej, której data orzeczenia równa się „Data:”), powód
   „sygnatura-z-biuletynu”. Kilka kandydatów — plik zostaje.
   Brak numeru w nagłówku (wyciągi „[TRADUCTION] (...) EN FAIT”, przekłady) — dwa stopnie,
   każdy tylko dla pliku bez numeru DanacoLex (tor „etpcz-hudoc”, z którego pochodzą błędne
   sygnatury) i tylko gdy obecna sygnatura występuje w treści (tam ją błędnie wyczytano):
   * bliźniak: inny plik gałęzi o tej samej treści (litery 200–1400 po normalizacji), z numerem
     DanacoLex i inną sygnaturą — jego sygnatura (powód „sygnatura-z-blizniaka”); pusty
     „Rodzaj:” bierze wtedy z bliźniaka;
   * rodzeństwo: plik z tą samą datą, z numerem DanacoLex, w którego nagłówku stoi nazwisko
     skarżącego z tego wyciągu („Le requérant [M. X]”, „The applicant, Mr X”) — jedyny taki
     (powód „sygnatura-z-rodzenstwa”); pusty „Rodzaj:” bierze wtedy z tego pliku (ta sama
     skarga i ten sam dzień — ten sam rodzaj orzeczenia); nazwiskiem jest też nazwa sprawy
     z nagłówka przekładu („CASE OF KREUZ v. POLAND”);
   * nazwa sprawy: gdy rodzeństwa nie ma, a nagłówek niesie nazwę sprawy („CASE OF BRONIOWSKI
     v. POLAND”), która w plikach o sygnaturze zgodnej z nagłówkiem i we wpisach biuletynów
     („[Broniowski v. Poland] (№ 31443/96)”) odpowiada dokładnie jednemu numerowi skargi — ten numer (powód „sygnatura-z-nazwy-sprawy”).
   Nic z tego — plik zostaje.
3. Pusty „Rodzaj:” — z samodzielnego wiersza nagłówka: JUDGMENT/ARRÊT/WYROK/Sentencia/
   HOTĂRÂRE/PRESUDA/ПОСТАНОВЛЕНИЕ/„Постановление от …” (biuletyn) → wyrok; DECISION/DÉCISION/
   DECYZJA/DECIZIE/DECISIÓN/РЕШЕНИЕ/„Решение от …”/„AS TO THE ADMISSIBILITY OF”/„SUR LA RECEVABILITÉ” → decyzja. Oba rodzaje
   albo żaden — pole zostaje puste. Komunikacje skarg („Communicated on”, „Published on”,
   „STATEMENT OF FACTS”) nie są orzeczeniami — pole zostaje puste.
4. Pusta „Data:” — z formuły wydania: „Done in English/French … on <data>”, „Fait en
   français/anglais … le <data>”, „Strasbourg, (le) <data>”, „STRASBOURG” + data w nagłówku
   wyroku oraz te same formuły przekładów (rumuńska „Redactată în limba …”, hiszpańska „Hecho
   en …”, rosyjska „Совершено на … языке”, ukraińska „Вчинено/Учинено …”, polska „Sporządzono …”).
   Tylko gdy wszystkie trafienia dają jedną datę. Data komunikacji skargi i data publikacji
   nie są datą wydania — nie są wpisywane. Plik z katalogu „rok-nieustalony” z nową datą
   przechodzi do katalogu roku, a „bez-daty” w nazwie zastępuje data.
5. Nowa nazwa: <sygnatura z „_” zamiast „/”>_<data albo bez-daty>[_przyrostek bez zmian].
   Nazwa bez przyrostka zajęta (plik już jest albo dwa pliki dostają tę samą) — przyrostkiem
   zostaje odcisk treści (blake2b 4 bajty, „odc-” przed samymi cyframi, jak n148).
   Plik pod nową nazwą nadal jest — nic się nie dzieje (wykaz pominiętych). Plik o tej samej
   sygnaturze i dacie z innym przyrostkiem i tą samą treścią — wiersz w WERYFIKACJA-blizniaki.tsv
   (zdjęcie powtórzeń nie należy do tej naprawy).

Pliki „Treści nie ma u źródła” są pomijane. Plik zmieniony w ostatnich 10 minutach — pomijany.

Pliku nie nadpisuje się w miejscu. Zmiana w miejscu: kopia oryginału do katalogu zdjętych,
nowa postać do pliku tymczasowego na tym samym dysku (katalog zdjętych/.tmp), os.replace.
Zmiana nazwy: oryginał przeniesiony (os.rename) do katalogu zdjętych, nowa postać wchodzi pod
nową ścieżkę przez os.link (nie nadpisze pliku, który w międzyczasie powstał). Zmieniana jest
tylko metryczka (wiersze „Sygnatura:”, „Rodzaj:”, „Data:”); reszta pliku bajt w bajt ta sama.
Każdy ruch ma wiersz w MANIFEST.tsv (rodzaj, ścieżka, ścieżka_w_zdjętych, nowa_ścieżka,
powód); każda zmiana nazwy — wiersz w MAPOWANIE-NAZW.tsv (stara i nowa ścieżka względem
zrodla_biblioteka). Cofnięcie: przenieść plik z katalogu zdjętych z powrotem i zdjąć plik
spod nowej ścieżki.

Pętla poprawkowa 2 (--petla 2): dwa pliki pominięte w pętli 1 z nieprawdziwym uzasadnieniem.
2015/212_03_2015-07-07.txt to niemiecki przekład wyroku Rutkowski i inni przeciwko Polsce (pagina
„Rutkowski u.a. gg. Polen”); 212/03 to urywek cytatu „Charzyński/PL, 15.212/03”. Treść
2000/27915_94_2000-07-04.txt to same obrazy stron ukraińskiego przekładu wyroku Niedbała przeciwko
Polsce (pagina „Недбала проти Польщі”), 27915/94 to literówka roku. Heurystyki pętli 1 ich nie
uchwyciły (brak znacznika numeru, brak nazwiska skarżącego w rozpoznawanym kształcie, treść
w obrazach), więc sygnaturę i rodzaj ustalono ręcznie z treści i z rodzeństwa o tej samej dacie
z numerem DanacoLex — tablica POPRAWKI_PETLA_2. Skrypt sprawdza przed zmianą obecną sygnaturę,
znacznik dowodu w treści i metryczkę rodzeństwa. Nowa nazwa ma przyrostek z odcisku treści
(ta sama sygnatura i data ma już plik z numerem DanacoLex). Wiersze manifestu mają w powodzie
„petla-2”; zmiany nazw idą też do MAPOWANIE-NAZW.tsv.

Użycie: python-lex baza/naprawy/n149_etpcz_sygnatury.py [--petla 2] [--wykonaj]
(bez --wykonaj — na sucho)
"""
from __future__ import annotations

import argparse
import hashlib
import os
import re
import shutil
import sys
import time
import unicodedata
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
BIBL = KORZEN / "zrodla_biblioteka"
GALAZ = BIBL / "orzeczenia" / "europejski-trybunal-praw-czlowieka"
ZDJETE = Path("/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-etpcz-metryczki")
TMP = ZDJETE / ".tmp"
PROCESY = 10
SWIEZOSC_S = 600

NUM = r"\d{1,6}\s*/\s*\d{2}(?!\d)"
W_NUM = re.compile(r"(?<![\d/])" + NUM)
LACZNIK = r"(?:\s*(?:,|and|et|i|и|y|und)\s*" + NUM + r")*"
W_ZNACZNIK = re.compile(
    r"(?:\bAppl?ications?\s+nos?\.?|\bRequêtes?\s+n\s?(?:os?|°s?|º)\.?|\bskarg[ai]?\s+(?:nr|numer)\.?"
    r"|\bwniosek\s+nr\.?|\bжалоб[аы]\s+№|\bзаяв[аи]\s+№|\bPredstavk[aе]\s+br\.?|\bBaşvuru\s+no\.?"
    r"|\bƏrizə\s+(?:N[º°o]|JSro)|\bգանգատ\s+թիվ|^\s*Sentencia|\bBeschwerde\s+Nr\.?|/POLONYA\s*\()"
    r"\s*[:.]?\s*(" + NUM + LACZNIK + ")", re.I | re.M)
# Biuletyn rosyjski: „[Ferla v. Poland] (№ 55470/00)” — tylko w pierwszych wierszach.
W_BIULETYN = re.compile(r"\[[^\]\n]*\bv\.\s*Poland\]\s*\(№\s*(" + NUM + LACZNIK + r")\)")
# „Дело «Матыек (Matyjek) против Польши» - 38184/03”, „R.A. and Others v. Poland (…) - 42120/21”
# Wszystkie wpisy biuletynu: „[Luczak v. Poland] (№ 77782/01)” + „Постановление от 27 ноября 2007 г.”
W_BIUL_WPIS = re.compile(r"\[([^\]\n]*?)\bv\.\s*([A-Z][A-Za-z ]*?)\]\s*\(№\s*(" + NUM + r")\)"
                         r"(?:[\s\S]{0,160}?(?:Постановлени[ея]|Решени[ея]) от (\d{1,2}) (\w+) (\d{4}))?")
W_MYSLNIK = re.compile(r"(?:против Польши|v\. Poland|c\. Pologne)[^\n]{0,40}?\s[-–]\s*(" + NUM + r")\s*$",
                       re.M)
W_KONIEC = re.compile(
    r"^[ \t]*(?:THE FACTS|EN FAIT|PROCEDURE|PROCÉDURE|FACTS AND PROCEDURE|THE LAW|EN DROIT|FAKTY"
    r"|PROCEDURA|STAN FAKTYCZNY|FAITS|ФАКТЫ|ПРОЦЕДУРА|ФАКТИ|POSTĘPOWANIE|PROCEDIMIENTO|HECHOS"
    r"|PROCEDURĂ|ÎN FAPT|STATEMENT OF FACTS|EXPOSÉ DES FAITS|SUBJECT MATTER OF THE CASE|OBJET DE L’AFFAIRE"
    r"|OBJET DE L'AFFAIRE)[ \t]*$", re.M)
W_POLACZONE = re.compile(r"other applications|autres requêtes|see (?:the )?(?:list|table) appended"
                         r"|see appended (?:list|table)|voir (?:la )?liste|voir (?:le )?tableau"
                         r"|appended table|list appended|pozostałych skarg", re.I)
W_BRAK_TRESCI = "Treści nie ma u źródła"

W_WYROK = re.compile(r"^\s*(?:(?:GRAND CHAMBER )?JUDGMENT(?: \([^)]*\))?|ARR[ÊE]T|WYROK|SENTENCIA\b.*"
                     r"|HOT[ĂA]R[ÂA]REA?|PRESUDA|ПОСТАНОВЛЕНИЕ|Постановлени[ея] от \d.*)\s*$", re.M | re.I)
W_DECYZJA = re.compile(r"^\s*(?:(?:FINAL |PARTIAL )?DECISION(?: AS TO THE ADMISSIBILITY)?"
                       r"|D[ÉE]CISION(?: PARTIELLE| FINALE)?(?: SUR LA RECEVABILIT[ÉE])?|DECYZJA"
                       r"|DECIZI[EA]|DECISIÓN|РЕШЕНИЕ|Решени[ея] от \d.*|AS TO THE ADMISSIBILITY OF|SUR LA RECEVABILIT[ÉE])"
                       r"(?:\[Note\d+\])?\s*$", re.M | re.I)
W_KOMUNIKACJA = re.compile(r"^\s*(?:Communicated on|Communiquée le|Published on|Publié le|STATEMENT OF FACTS"
                           r"|EXPOSÉ DES FAITS|SUBJECT MATTER OF THE CASE|OBJET DE L’AFFAIRE)", re.M)

MIESIACE = {
    "en": "january february march april may june july august september october november december",
    "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
    "ro": "ianuarie februarie martie aprilie mai iunie iulie august septembrie octombrie noiembrie"
          " decembrie",
    "es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre",
    "ru": "января февраля марта апреля мая июня июля августа сентября октября ноября декабря",
    "uk": "січня лютого березня квітня травня червня липня серпня вересня жовтня листопада грудня",
    "pl": "stycznia lutego marca kwietnia maja czerwca lipca sierpnia września października"
          " listopada grudnia",
}
NR_MIES = {j: {m: i + 1 for i, m in enumerate(s.split())} for j, s in MIESIACE.items()}


def _mies(j: str) -> str:
    return "(" + "|".join(MIESIACE[j].split()) + ")"


# (język, wzorzec) — grupy: dzień, miesiąc, rok.
FORMULY_DATY = [
    ("en", re.compile(r"Done in (?:English|French)(?: and (?:English|French))?,?[\s\S]{0,200}?\bon\s+(\d{1,2})\s+"
                      + _mies("en") + r"\s+(\d{4})", re.I)),
    ("fr", re.compile(r"Fait en (?:français|anglais)(?: et en (?:français|anglais))?,?[\s\S]{0,200}?\ble\s+"
                      r"(\d{1,2}|1er)\s+" + _mies("fr") + r"\s+(\d{4})", re.I)),
    ("en", re.compile(r"^\s*Strasbourg,\s+(\d{1,2})\s+" + _mies("en") + r"\s+(\d{4})", re.I | re.M)),
    ("fr", re.compile(r"^\s*Strasbourg,\s+le\s+(\d{1,2}|1er)\s+" + _mies("fr") + r"\s+(\d{4})",
                      re.I | re.M)),
    ("ro", re.compile(r"Redactat[ăae] în limba (?:englez[ăa]|francez[ăa])[\s\S]{0,200}?\bla\s+(\d{1,2})\s+"
                      + _mies("ro") + r"\s+(\d{4})", re.I)),
    ("es", re.compile(r"Hecho en (?:inglés|francés)[\s\S]{0,200}?\bel\s+(\d{1,2})\s+de\s+" + _mies("es")
                      + r"\s+de\s+(\d{4})", re.I)),
    ("ru", re.compile(r"Совершено на (?:английском|французском)[\s\S]{0,200}?(\d{1,2})\s+" + _mies("ru")
                      + r"\s+(\d{4})", re.I)),
    ("uk", re.compile(r"[УВ]чинено (?:англійською|французькою)[\s\S]{0,200}?(\d{1,2})\s+" + _mies("uk")
                      + r"\s+(\d{4})", re.I)),
    ("pl", re.compile(r"Sporządzono w języku (?:angielskim|francuskim)[\s\S]{0,200}?(\d{1,2})\s+"
                      + _mies("pl") + r"\s+(\d{4})", re.I)),
]
# Nagłówek wyroku: „STRASBOURG” i w następnym wierszu data wydania.
W_STRASBOURG_NAGLOWEK = re.compile(r"^\s*STRASBOURG\s*\n\s*(\d{1,2})\s+" + _mies("en") + r"\s+(\d{4})\s*$",
                                   re.M)
W_STRASBOURG_NAGLOWEK_FR = re.compile(r"^\s*STRASBOURG\s*\n\s*(\d{1,2}|1er)\s+" + _mies("fr")
                                      + r"\s+(\d{4})\s*$", re.M)

W_NAZWA = re.compile(r"^(.*)_(\d{4}-\d{2}-\d{2}|bez-daty)((?:_.*)?)\.txt$")

# Nazwisko skarżącego w wyciągu.
W_SKARZACY = [
    re.compile(r"requérante?s?\s*\[\s*(?:M\.|M\s?me|M\s?lle|Mme)?\s*([^\]\n]+)\]"),
    re.compile(r"requérante?,\s*(?:M\.|M\s?me|M\s?lle|Mme)?\s*([A-ZĄĆĘŁŃÓŚŹŻ][^,\n]{2,60}),"),
    re.compile(r"The applicant,\s*(?:Mr|Mrs|Ms|Miss)\.?\s+([^,\n]{2,60}),"),
    re.compile(r"les requérants,\s*([A-Z]\.\s?[A-Z]\.)"),
]


W_NAZWA_SPRAWY = [
    re.compile(r"CASE OF ([^\n\[\]]+?) v\.\s?POLAND"),
    re.compile(r"AFFAIRE ([^\n\[\]]+?) c\.\s?POLOGNE"),
    re.compile(r"SPRAWA ([^\n\[\]]+?) (?:p-ko|przeciwko) POLSCE"),
]


def nazwa_sprawy(tresc: str) -> str:
    """Nazwa sprawy z nagłówka („CASE OF KREUZ v. POLAND” → „kreuz”)."""
    for w in W_NAZWA_SPRAWY:
        m = w.search(tresc[:1500])
        if m:
            return re.sub(r"\s+", " ", bez_znakow(m.group(1))).strip()
    return ""


def bez_znakow(s: str) -> str:
    s = unicodedata.normalize("NFKD", s.replace("ł", "l").replace("Ł", "L"))
    return "".join(c for c in s if not unicodedata.combining(c)).casefold()


def numer_skargi_mozliwy(syg: str) -> bool:
    """Numer skargi ETPCz: <liczba>/<rok dwucyfrowy>, rok od 55 (1955) do bieżącego (26)."""
    m = re.fullmatch(r"\d{1,6}/(\d{2})", norm_num(syg))
    return bool(m) and (int(m.group(1)) >= 55 or int(m.group(1)) <= 26)


def odcisk(tresc: str) -> str:
    """Odcisk treści do nazwy przy zbiegu nazw (jak n148: blake2b, 4 bajty, „odc-” przed samymi cyframi)."""
    h = hashlib.blake2b(tresc.encode("utf-8"), digest_size=4).hexdigest()
    return "odc-" + h if h.isdigit() else h


def norm_num(s: str) -> str:
    return re.sub(r"\s", "", s)


def rozbierz(tekst: str):
    """Zwraca (metryczka jako tekst, treść, słownik pól) albo None."""
    i = tekst.find("\nTreść:")
    if i < 0:
        return None
    glowa = tekst[:i]
    tresc = tekst[i + len("\nTreść:"):].lstrip("\n")
    pola = {}
    for w in glowa.split("\n"):
        if ":" in w:
            k, v = w.split(":", 1)
            pola.setdefault(k.strip(), v.strip())
    return glowa, tresc, pola


def naglowek(tresc: str) -> str:
    m = W_KONIEC.search(tresc)
    return tresc[:min(m.start() if m else 2500, 2500)]


def numery_naglowka(tresc: str, nagl: str) -> list[str]:
    """Numery skarg z nagłówka w kolejności wystąpienia (pierwszy = numer sprawy)."""
    trafienia = []
    for m in W_ZNACZNIK.finditer(nagl):
        trafienia.append((m.start(), [norm_num(x) for x in re.findall(NUM, m.group(1))]))
    pierwsze = "\n".join([w for w in tresc.split("\n") if w.strip()][:6])
    for m in W_BIULETYN.finditer(pierwsze):
        trafienia.append((-1 + m.start() / 1e6, [norm_num(x) for x in re.findall(NUM, m.group(1))]))
    for m in W_MYSLNIK.finditer(nagl):
        trafienia.append((m.start(), [norm_num(m.group(1))]))
    trafienia.sort(key=lambda t: t[0])
    wynik = []
    for _, nums in trafienia:
        for n in nums:
            if n not in wynik:
                wynik.append(n)
    return wynik


def rodzaj_z_naglowka(nagl: str) -> str:
    w = bool(W_WYROK.search(nagl))
    d = bool(W_DECYZJA.search(nagl))
    if W_KOMUNIKACJA.search(nagl):
        return ""
    if w and not d:
        return "wyrok"
    if d and not w:
        return "decyzja"
    return ""


def daty_z_formul(tresc: str, nagl: str) -> set[str]:
    daty = set()

    def dodaj(j, d, mies, r):
        d = 1 if d.lower() == "1er" else int(d)
        nr = NR_MIES[j].get(mies.lower())
        if nr and 1 <= d <= 31:
            daty.add(f"{int(r):04d}-{nr:02d}-{d:02d}")

    # Przekłady ukraińskie dzielą wyrazy znakiem „%” na końcu wiersza („трав%⏎ня”).
    scalona = re.sub(r"%[ \t]*\n[ \t]*", "", tresc)
    for j, w in FORMULY_DATY:
        for m in w.finditer(scalona if j == "uk" else tresc):
            dodaj(j, *m.groups())
    for j, w in (("en", W_STRASBOURG_NAGLOWEK), ("fr", W_STRASBOURG_NAGLOWEK_FR)):
        for m in w.finditer(nagl):
            dodaj(j, *m.groups())
    return daty


def klucz_tresci(tresc: str):
    z = re.sub(r"[\W\d_]", "", tresc.lower())
    return z[200:1400] if len(z) > 1500 else None


def skarzacy(tresc: str) -> list[str]:
    poczatek = tresc[:800]
    ns = nazwa_sprawy(tresc)
    if ns and " and " not in ns and " et " not in ns and " i " not in ns:
        return [ns.split()[-1]]
    for w in W_SKARZACY:
        m = w.search(poczatek)
        if m:
            nazwa = m.group(1).strip()
            if re.fullmatch(r"[A-Z]\.\s?[A-Z]\.", nazwa):
                return [nazwa.replace(" ", "")]
            slowa = [s for s in re.split(r"\s+", nazwa) if s]
            if slowa:
                return [slowa[-1]]
    return []


def zbadaj(sciezka: str) -> dict:
    p = Path(sciezka)
    t = p.read_text(encoding="utf-8")
    r = {"sciezka": sciezka, "mtime": p.stat().st_mtime}
    rb = rozbierz(t)
    if rb is None:
        r["wada"] = "brak-wiersza-tresc"
        return r
    glowa, tresc, pola = rb
    r["pola"] = pola
    if W_BRAK_TRESCI in tresc[:300]:
        r["brak_tresci"] = True
        return r
    nagl = naglowek(tresc)
    r["numery"] = numery_naglowka(tresc, nagl)
    r["polaczone"] = bool(W_POLACZONE.search(nagl))
    r["syg_w_tresci"] = norm_num(pola.get("Sygnatura", "")) in norm_num(tresc) if pola.get("Sygnatura") else False
    r["syg_w_naglowku"] = bool(pola.get("Sygnatura")) and norm_num(pola["Sygnatura"]) in norm_num(nagl)
    r["rodzaj_nagl"] = rodzaj_z_naglowka(nagl)
    r["komunikacja"] = bool(W_KOMUNIKACJA.search(nagl))
    r["daty"] = sorted(daty_z_formul(tresc, nagl))
    wpisy = []
    for m in W_BIUL_WPIS.finditer(tresc):
        data = ""
        if m.group(4):
            nr = NR_MIES["ru"].get(m.group(5).lower())
            if nr:
                data = f"{int(m.group(6)):04d}-{nr:02d}-{int(m.group(4)):02d}"
        wpisy.append((m.group(2).strip(), norm_num(m.group(3)), data,
                      re.sub(r"\s+", " ", bez_znakow(m.group(1))).strip()))
    r["biuletyn"] = wpisy
    r["klucz"] = klucz_tresci(tresc)
    r["skarzacy"] = skarzacy(tresc)
    r["nazwa_sprawy"] = nazwa_sprawy(tresc)
    r["nagl_norm"] = bez_znakow(tresc[:700])
    r["tresc_norm"] = re.sub(r"\s+", " ", tresc).strip()
    r["odcisk"] = odcisk(tresc)
    return r


def nowa_metryczka(tekst: str, zmiany: dict[str, str]) -> str:
    i = tekst.find("\nTreść:")
    glowa, reszta = tekst[:i], tekst[i:]
    for klucz, wartosc in zmiany.items():
        w = re.compile(r"^" + re.escape(klucz) + r":[^\n]*$", re.M)
        glowa, n = w.subn(f"{klucz}: {wartosc}", glowa, count=1)
        if n != 1:
            raise ValueError(f"brak pola {klucz}")
    return glowa + reszta


# Pętla 2: pliki, które przegląd pętli 1 pominął z błędnym uzasadnieniem. Sygnaturę ustalono
# ręcznie z treści i z rodzeństwa o tej samej dacie z numerem DanacoLex. Każdy wiersz: ścieżka
# względem gałęzi, oczekiwana obecna sygnatura, zmiany metryczki, rodzeństwo, znacznik w treści
# (dowód — musi w niej stać), opis powodu.
POPRAWKI_PETLA_2 = [
    ("2015/212_03_2015-07-07.txt", "212/03", {"Sygnatura": "72287/10", "Rodzaj": "wyrok"},
     "2015/72287_10_2015-07-07_170336583.txt", "Rutkowski u.a. gg. Polen",
     "sygnatura-z-rodzenstwa-reczna:212/03->72287/10(72287_10_2015-07-07_170336583.txt;"
     " pagina „Rutkowski u.a. gg. Polen” 6 razy, wyrok pilotażowy; 212/03 to urywek cytatu"
     " „Charzyński/PL, 15.212/03”); rodzaj-z-rodzenstwa:wyrok"),
    ("2000/27915_94_2000-07-04.txt", "27915/94", {"Sygnatura": "27915/95", "Rodzaj": "wyrok"},
     "2000/27915_95_2000-07-04_170327714.txt", "data:image/png;base64,",
     "sygnatura-z-rodzenstwa-reczna:27915/94->27915/95(27915_95_2000-07-04_170327714.txt;"
     " obraz strony 167 ukraińskiego przekładu z paginą „Недбала проти Польщі”, zatrzymanie"
     " 31.08.1994 w Rybniku; 27915/94 to literówka roku); rodzaj-z-rodzenstwa:wyrok"),
]


def petla_2(wykonaj: bool) -> int:
    """Pętla poprawkowa 2: ręczne poprawki z POPRAWKI_PETLA_2, wiersze manifestu z „petla-2”.

    Nowa nazwa zawsze z przyrostkiem z odcisku treści (ta sama sygnatura i data ma już plik
    z numerem DanacoLex). Warunki: plik stoi pod starą ścieżką, niesie oczekiwaną sygnaturę,
    znacznik dowodu stoi w treści, rodzeństwo istnieje i niesie nową sygnaturę, nowa nazwa wolna.
    """
    teraz = time.time()
    plan_ok, pominiete = [], []
    for rel, syg_stara, zmiany, rodz, znacznik, opis in POPRAWKI_PETLA_2:
        src = GALAZ / rel
        if not src.exists():
            pominiete.append((rel, "brak-pliku"))
            continue
        tekst = src.read_text(encoding="utf-8")
        r = rozbierz(tekst)
        if r is None or W_BRAK_TRESCI in tekst[:4000]:
            pominiete.append((rel, "brak-tresci"))
            continue
        _, tresc, pola = r
        if pola.get("Sygnatura") != syg_stara:
            pominiete.append((rel, f"sygnatura-juz-inna:{pola.get('Sygnatura')}"))
            continue
        if znacznik not in tresc:
            pominiete.append((rel, "brak-znacznika-dowodu"))
            continue
        rp = GALAZ / rodz
        r2 = rozbierz(rp.read_text(encoding="utf-8")) if rp.exists() else None
        if r2 is None or r2[2].get("Sygnatura") != zmiany["Sygnatura"] \
                or r2[2].get("Data") != pola.get("Data") or r2[2].get("Rodzaj") != zmiany["Rodzaj"]:
            pominiete.append((rel, "rodzenstwo-niezgodne"))
            continue
        zm = {k: v for k, v in zmiany.items() if pola.get(k) != v}
        if "Rodzaj" in zm and pola.get("Rodzaj"):
            pominiete.append((rel, f"rodzaj-juz-wpisany:{pola.get('Rodzaj')}"))
            continue
        m = W_NAZWA.match(src.name)
        nowa = src.parent / f"{zmiany['Sygnatura'].replace('/', '_')}_{m.group(2)}_{odcisk(tresc)}.txt"
        if nowa.exists():
            pominiete.append((rel, f"kolizja-nazwy:{nowa.name}"))
            continue
        plan_ok.append((str(src), str(nowa), zm, ["petla-2", opis, "zbieg-nazw:przyrostek-odcisk"]))

    ZDJETE.mkdir(parents=True, exist_ok=True)
    przyr = "" if wykonaj else ".na-sucho"
    with open(ZDJETE / f"PLAN.petla-2{przyr}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\tnowa_sciezka\tzmiany\tpowod\n")
        for s, n, z, pw in plan_ok:
            f.write(f"{os.path.relpath(s, BIBL)}\t{os.path.relpath(n, BIBL)}\t"
                    f"{';'.join(f'{k}={v}' for k, v in z.items())}\t{'; '.join(pw)}\n")
        for rel, pw in pominiete:
            f.write(f"{rel}\t\t\tpominiete:{pw}\n")
    for s, n, z, pw in plan_ok:
        print(f"PLAN  {os.path.relpath(s, BIBL)} -> {os.path.relpath(n, BIBL)}  {z}")
    for rel, pw in pominiete:
        print(f"POMINIETE  {rel}  {pw}")
    print(f"{len(plan_ok):6d}  plikow do zmiany (petla-2), pominietych: {len(pominiete)}")
    if not wykonaj:
        print("Próba na sucho — nic nie zmieniono. Plan:", ZDJETE / "PLAN.petla-2.na-sucho.tsv")
        return 0
    return wykonaj_plan(plan_ok, teraz)


def main() -> int:
    a = argparse.ArgumentParser()
    a.add_argument("--wykonaj", action="store_true")
    a.add_argument("--petla", type=int, default=1,
                   help="2 — poprawki pętli 2 z tablicy POPRAWKI_PETLA_2 (bez przeglądu całej gałęzi)")
    arg = a.parse_args()
    if arg.petla == 2:
        return petla_2(arg.wykonaj)
    if arg.petla != 1:
        a.error("znane pętle: 1 (przegląd gałęzi), 2 (poprawki z tablicy)")

    pliki = sorted(str(p) for p in GALAZ.rglob("*.txt"))
    with Pool(PROCESY) as pool:
        dane = pool.map(zbadaj, pliki, chunksize=50)
    po_sciezce = {d["sciezka"]: d for d in dane}
    teraz = time.time()

    po_kluczu = defaultdict(list)
    po_dacie = defaultdict(list)
    for d in dane:
        if d.get("klucz"):
            po_kluczu[d["klucz"]].append(d)
        if "pola" in d and not d.get("brak_tresci"):
            po_dacie[d["pola"].get("Data", "")].append(d)

    # Nazwa sprawy → numery skarg, tylko z plików, których sygnatura zgadza się z nagłówkiem.
    po_nazwie = defaultdict(set)
    for d in dane:
        if d.get("numery") and d.get("nazwa_sprawy") and norm_num(d["pola"].get("Sygnatura", "")) in d["numery"]:
            po_nazwie[d["nazwa_sprawy"]].add(d["pola"]["Sygnatura"])
        for kraj, n, _, nazwa in d.get("biuletyn", []):
            if kraj == "Poland" and nazwa:
                po_nazwie[nazwa].add(n)

    plan = []          # (sciezka, nowa_sciezka, zmiany_pol, powody)
    pominiete = []     # (sciezka, powod, szczegol)
    liczby = Counter()

    for d in dane:
        rel = os.path.relpath(d["sciezka"], BIBL)
        if d.get("wada"):
            pominiete.append((rel, d["wada"], ""))
            continue
        if d.get("brak_tresci"):
            liczby["pominiete: tresci nie ma u zrodla"] += 1
            continue
        pola = d["pola"]
        syg = pola.get("Sygnatura", "")
        dl = pola.get("DanacoLex", "")
        zmiany, powody = {}, []
        rodzaj_z_blizniaka = ""
        rodzaj_z_rodzenstwa = ""

        # 1. Sygnatura
        nums = d["numery"]
        nsyg = norm_num(syg)
        if nums:
            if nsyg in nums:
                liczby["sygnatura zgodna z naglowkiem"] += 1
            elif d["polaczone"] and d["syg_w_tresci"]:
                pominiete.append((rel, "skarga-polaczona", f"{syg} wsrod skarg polaczonych z {nums[0]}"))
            elif d["syg_w_naglowku"] and numer_skargi_mozliwy(syg):
                pominiete.append((rel, "niejednoznaczne-syg-w-naglowku", f"{syg} vs {','.join(nums)}"))
            else:
                zmiany["Sygnatura"] = nums[0]
                powody.append(f"sygnatura-z-naglowka:{syg}->{nums[0]}")
        else:
            nowa = None
            polskie = {(n, dt) for kraj, n, dt, _ in d["biuletyn"] if kraj == "Poland"}
            obce = {n for kraj, n, dt, _ in d["biuletyn"] if kraj != "Poland"}
            kandydaci = {n for n, dt in polskie if dt == pola.get("Data")} or {n for n, dt in polskie}
            if d["biuletyn"] and nsyg not in {n for n, _ in polskie}:
                if len(kandydaci) == 1:
                    nowa = kandydaci.pop()
                    powody.append(f"sygnatura-z-biuletynu:{syg}->{nowa}"
                                  f"({'cudza sprawa' if nsyg in obce else 'poza wpisami'})")
                else:
                    pominiete.append((rel, "biuletyn-niejednoznaczny", ",".join(sorted(kandydaci)) or "-"))
            elif not dl and d["syg_w_tresci"]:
                blizn = [x for x in po_kluczu.get(d["klucz"], []) if x is not d and x["pola"].get("DanacoLex")
                         and norm_num(x["pola"].get("Sygnatura", "")) != nsyg] if d["klucz"] else []
                sygi = {x["pola"]["Sygnatura"] for x in blizn}
                if len(sygi) == 1:
                    nowa = sygi.pop()
                    powody.append(f"sygnatura-z-blizniaka:{syg}->{nowa}"
                                  f"({os.path.basename(blizn[0]['sciezka'])})")
                    rodzaj_z_blizniaka = blizn[0]["pola"].get("Rodzaj", "")
                elif len(sygi) > 1:
                    pominiete.append((rel, "blizniaki-niejednoznaczne", ",".join(sorted(sygi))))
                elif d["skarzacy"]:
                    nazw = bez_znakow(d["skarzacy"][0])
                    w = re.compile(r"(?<![\w.])" + re.escape(nazw) + r"(?![\w])")
                    rodz = [x for x in po_dacie.get(pola.get("Data", ""), []) if x is not d
                            and x["pola"].get("DanacoLex") and pola.get("Data")
                            and w.search(x["nagl_norm"])]
                    sygi = {x["pola"]["Sygnatura"] for x in rodz}
                    sygi.discard(syg)
                    if len(sygi) == 1:
                        nowa = sygi.pop()
                        wybrany = [x for x in rodz if x["pola"]["Sygnatura"] == nowa][0]
                        powody.append(f"sygnatura-z-rodzenstwa:{syg}->{nowa}"
                                      f"(skarzacy {d['skarzacy'][0]}; {os.path.basename(wybrany['sciezka'])})")
                        rodzaj_z_rodzenstwa = wybrany["pola"].get("Rodzaj", "")
                    elif d["nazwa_sprawy"] and len(po_nazwie.get(d["nazwa_sprawy"], ())) == 1 \
                            and syg not in po_nazwie[d["nazwa_sprawy"]]:
                        nowa = next(iter(po_nazwie[d["nazwa_sprawy"]]))
                        powody.append(f"sygnatura-z-nazwy-sprawy:{syg}->{nowa}(sprawa {d['nazwa_sprawy']})")
                    else:
                        pominiete.append((rel, "brak-numeru-w-naglowku",
                                          f"skarzacy {d['skarzacy'][0]}; rodzenstwo: {','.join(sorted(sygi)) or '-'}"))
                else:
                    pominiete.append((rel, "brak-numeru-w-naglowku", "bez blizniaka i bez nazwiska skarzacego"))
            else:
                liczby["brak numeru w naglowku, sygnatura z bazy (DanacoLex) albo spoza tresci"] += 1
                if not dl:
                    pominiete.append((rel, "brak-numeru-w-naglowku", "sygnatury nie ma w tresci; bez DanacoLex"))
            if nowa:
                zmiany["Sygnatura"] = nowa

        # 2. Rodzaj
        if not pola.get("Rodzaj"):
            if d["rodzaj_nagl"]:
                zmiany["Rodzaj"] = d["rodzaj_nagl"]
                powody.append(f"rodzaj-z-naglowka:{d['rodzaj_nagl']}")
            elif rodzaj_z_blizniaka:
                zmiany["Rodzaj"] = rodzaj_z_blizniaka
                powody.append(f"rodzaj-z-blizniaka:{rodzaj_z_blizniaka}")
            elif rodzaj_z_rodzenstwa:
                zmiany["Rodzaj"] = rodzaj_z_rodzenstwa
                powody.append(f"rodzaj-z-rodzenstwa:{rodzaj_z_rodzenstwa}")
            else:
                pominiete.append((rel, "rodzaj-nieustalony",
                                  "komunikacja skargi" if d["komunikacja"] else "brak JUDGMENT/DECISION w naglowku"))

        # 3. Data
        if not pola.get("Data"):
            if len(d["daty"]) == 1:
                zmiany["Data"] = d["daty"][0]
                powody.append(f"data-z-formuly:{d['daty'][0]}")
            else:
                pominiete.append((rel, "data-nieustalona",
                                  ("wiele dat: " + ",".join(d["daty"])) if d["daty"]
                                  else ("komunikacja skargi" if d["komunikacja"] else "brak formuly wydania")))

        if not zmiany:
            continue
        if teraz - d["mtime"] < SWIEZOSC_S:
            pominiete.append((rel, "zmieniony-w-ostatnich-10-min", ""))
            continue

        p = Path(d["sciezka"])
        m = W_NAZWA.match(p.name)
        nowa_syg = zmiany.get("Sygnatura", syg)
        nowa_data = zmiany.get("Data", pola.get("Data", "")) or "bez-daty"
        nowa_nazwa = f"{nowa_syg.replace('/', '_')}_{nowa_data}{m.group(3)}.txt"
        katalog = p.parent
        if "Data" in zmiany and p.parent.name == "rok-nieustalony":
            katalog = GALAZ / nowa_data[:4]
        nowa_sciezka = katalog / nowa_nazwa
        plan.append((d["sciezka"], str(nowa_sciezka), zmiany, powody))

    # Liczby planu
    for s, n, z, pw in plan:
        for x in pw:
            liczby["zmiana: " + x.split(":")[0]] += 1
        if s != n:
            liczby["zmiana nazwy/katalogu"] += 1
    for _, powod, _ in pominiete:
        liczby["pominiete: " + powod] += 1

    # Zbieg nazw: nowa nazwa bez przyrostka zajęta (plik już jest albo dwa pliki dostają tę samą)
    # — przyrostkiem zostaje odcisk treści.
    docelowe = Counter(n for s, n, _, _ in plan if s != n)
    plan2 = []
    for s, n, z, pw in plan:
        m = W_NAZWA.match(Path(n).name)
        if s != n and not m.group(3) and (os.path.exists(n) or docelowe[n] > 1):
            n = str(Path(n).parent / f"{m.group(1)}_{m.group(2)}_{po_sciezce[s]['odcisk']}.txt")
            pw = pw + ["zbieg-nazw:przyrostek-odcisk"]
        plan2.append((s, n, z, pw))
    plan = plan2

    # Kolizje i bliźniaki pod nową nazwą
    kolizje, blizniaki = [], []
    docelowe = Counter(n for s, n, _, _ in plan if s != n)
    plan_ok = []
    for s, n, z, pw in plan:
        if s != n and (os.path.exists(n) or docelowe[n] > 1):
            kolizje.append((os.path.relpath(s, BIBL), os.path.relpath(n, BIBL)))
            continue
        plan_ok.append((s, n, z, pw))
        if "Sygnatura" in z or "Data" in z:
            m = W_NAZWA.match(Path(n).name)
            przedrostek = f"{m.group(1)}_{m.group(2)}"
            ta = po_sciezce[s]["tresc_norm"]
            for inny in Path(n).parent.glob(przedrostek + "*.txt"):
                if str(inny) == s or inny.name == Path(n).name:
                    continue
                d2 = po_sciezce.get(str(inny))
                if d2 and d2.get("tresc_norm") is not None:
                    blizniaki.append((os.path.relpath(n, BIBL), os.path.relpath(str(inny), BIBL),
                                      "ta-sama-tresc" if d2["tresc_norm"] == ta else "inna-tresc"))
    liczby["pominiete: kolizja-nazwy"] += len(kolizje)
    if not kolizje:
        del liczby["pominiete: kolizja-nazwy"]

    ZDJETE.mkdir(parents=True, exist_ok=True)
    przyr = "" if arg.wykonaj else ".na-sucho"
    with open(ZDJETE / f"PLAN{przyr}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\tnowa_sciezka\tzmiany\tpowod\n")
        for s, n, z, pw in plan_ok:
            f.write(f"{os.path.relpath(s, BIBL)}\t{os.path.relpath(n, BIBL)}\t"
                    f"{';'.join(f'{k}={v}' for k, v in z.items())}\t{'; '.join(pw)}\n")
    with open(ZDJETE / f"POMINIETE{przyr}.tsv", "w", encoding="utf-8") as f:
        f.write("sciezka\tpowod\tszczegol\n")
        for r in sorted(pominiete):
            f.write("\t".join(r) + "\n")
        for s, n in kolizje:
            f.write(f"{s}\tkolizja-nazwy\t{n}\n")
    with open(ZDJETE / f"WERYFIKACJA-blizniaki{przyr}.tsv", "w", encoding="utf-8") as f:
        f.write("nowa_sciezka\tplik_o_tej_samej_sygnaturze_i_dacie\tporownanie_tresci\n")
        for r in blizniaki:
            f.write("\t".join(r) + "\n")

    for k, v in sorted(liczby.items()):
        print(f"{v:6d}  {k}")
    print(f"{len(plan_ok):6d}  plikow do zmiany (plan), bliźniaki pod nową nazwą: {len(blizniaki)}")
    if not arg.wykonaj:
        print("Próba na sucho — nic nie zmieniono. Plan:", ZDJETE / "PLAN.na-sucho.tsv")
        return 0
    return wykonaj_plan(plan_ok, teraz)


def wykonaj_plan(plan_ok, teraz: float) -> int:
    """Wykonuje plan: kopia/przeniesienie oryginału do zdjętych, nowa postać, wiersze manifestu."""
    TMP.mkdir(parents=True, exist_ok=True)
    manifest = ZDJETE / "MANIFEST.tsv"
    mapowanie = ZDJETE / "MAPOWANIE-NAZW.tsv"
    nowy_m = not manifest.exists()
    nowe_map = not mapowanie.exists()
    wykonane = Counter()
    with open(manifest, "a", encoding="utf-8") as fm, open(mapowanie, "a", encoding="utf-8") as fp:
        if nowy_m:
            fm.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
        if nowe_map:
            fp.write("stara_sciezka\tnowa_sciezka\n")
        for s, n, z, pw in plan_ok:
            src = Path(s)
            if teraz - src.stat().st_mtime < SWIEZOSC_S or time.time() - src.stat().st_mtime < SWIEZOSC_S:
                wykonane["pominiete: swiezy przy wykonaniu"] += 1
                continue
            rel = os.path.relpath(s, BIBL)
            cel_zdj = ZDJETE / rel
            if cel_zdj.exists():
                wykonane["pominiete: juz w zdjetych"] += 1
                continue
            cel_zdj.parent.mkdir(parents=True, exist_ok=True)
            tekst = src.read_text(encoding="utf-8")
            nowy = nowa_metryczka(tekst, z)
            tmp = TMP / (src.name + f".{os.getpid()}.tmp")
            with open(tmp, "w", encoding="utf-8") as f:
                f.write(nowy)
            powod = "; ".join(pw)
            if s == n:
                shutil.copy2(src, cel_zdj)
                os.replace(tmp, src)
                fm.write(f"zmiana\t{rel}\t{cel_zdj}\t\t{powod}\n")
                wykonane["zmiana w miejscu"] += 1
            else:
                Path(n).parent.mkdir(parents=True, exist_ok=True)
                os.rename(src, cel_zdj)
                try:
                    os.link(tmp, n)
                except FileExistsError:
                    os.rename(cel_zdj, src)
                    os.unlink(tmp)
                    wykonane["pominiete: kolizja przy wykonaniu"] += 1
                    continue
                os.unlink(tmp)
                nrel = os.path.relpath(n, BIBL)
                fm.write(f"przemianowanie\t{rel}\t{cel_zdj}\t{nrel}\t{powod}\n")
                fp.write(f"{rel}\t{nrel}\n")
                wykonane["przemianowanie"] += 1
            fm.flush()
            fp.flush()
    for k, v in sorted(wykonane.items()):
        print(f"WYKONANO {v:6d}  {k}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
