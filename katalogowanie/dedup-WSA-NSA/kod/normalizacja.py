"""Normalizacja treści orzeczenia do porównania i odciski treści.

Zrzuty tej samej sprawy z dwóch kanałów różnią się trzema rzeczami, z których żadna
nie jest treścią orzeczenia:
- nagłówkiem zrzutu (archiwum-danaco: tytuł strony, „Stan prawny aktualny na",
  wykaz artykułów, skład sądu; format portalu: tabela „Data orzeczenia", „Sąd",
  „Sędziowie"...; standardyprawa: samo słowo „Sentencja" i ewentualnie „Tezy"),
- łamaniem wierszy i odstępami (standardyprawa skleja akapity, czasem bez spacji:
  „sądowegood zażalenia" zamiast „sądowego\\n\\nod zażalenia"),
- przenoszeniem wyrazów, typografią cudzysłowów i myślników.

Dlatego porównujemy „korpus właściwy": treść od znacznika Sentencji, sprowadzoną
do samych liter i cyfr w małych literach (NFKC). Usunięcie wszystkich znaków
niealfanumerycznych jednocześnie znosi różnice odstępów, sklejeń, przeniesień
i typografii — a nie zmienia ani jednego słowa ani liczby treści.
Tezy redakcyjne („Tezy ... Sentencja") nie są treścią orzeczenia, tylko opracowaniem;
wyłączamy je z porównania, ale zwracamy osobno, żeby przy scaleniu nie przepadły.
"""

import hashlib
import re
import unicodedata

import numpy as np

# Znacznik początku sentencji. Wielkość liter ścisła: „Sentencja" albo „SENTENCJA"
# jako osobne słowo. Małe „sentencja" w zdaniu („sentencja wyroku") to cytat.
RE_SENTENCJA = re.compile(r"(?:^|(?<=[\s|]))(Sentencja|SENTENCJA|S E N T E N C J A)(?=[\s:|.]|$)")

# Nagłówek zrzutu archiwum-danaco: pierwszy wiersz „Rodzaj Sąd RRRR-MM-DD sygnatura".
RE_TYTUL_ARCHIWUM = re.compile(
    r"^(Wyrok|Postanowienie|Zarządzenie|Zarzadzenie|Uchwała|Uchwala|Orzeczenie|Nakaz|Decyzja)\b.*"
    r"(?:19|20)\d{2}-\d{2}-\d{2}\s+\S.*$")
# Nagłówek formatu portalu: „II SA/Gd 675/23 - Wyrok WSA w Gdańsku" i tabela metryki.
RE_TYTUL_PORTALU = re.compile(r"^\s*[IVXLC]{0,5}\s*[A-ZŁŚŻŹĆŃÓĘĄ][A-Za-zŁłŚśŻżŹźĆćŃńÓóĘęĄą./\-]{0,18}\s*\d{1,6}\s*/\s*\d{2,4}\s*-\s*\S")

# Wiersze metryki zrzutu, które mogą stać przed treścią, gdy znacznika Sentencji brak.
WIERSZE_METRYKI = (
    "Stan prawny aktualny na", "Nietezowane", "Tezowane", "Artykuły przypisane do orzeczenia",
    "Skład sądu",
)

RE_DATA_ORZECZENIA_PORTAL = re.compile(r"Data orzeczenia\s+((?:19|20)\d{2})-(\d{2})-(\d{2})")
RE_NIEALFANUM = re.compile(r"[\W_]+")
RE_CYFRY = re.compile(r"\d+")

PROG_KADLUBKA = 500  # znaków korpusu — ten sam próg co w całym projekcie (wspolne.PROG_KADLUBKA)
DLUGOSC_SZYNGLA = 9  # znaków po normalizacji; 9 liter to zwykle fragment 2–3 słów
LICZBA_KOSZY = 128   # MinHash jednej permutacji (OPH) ze 128 koszami

_POTEGI = None


def wydziel_korpus(tekst):
    """Zwraca (korpus, tezy, format). Korpus to treść orzeczenia bez nagłówka zrzutu
    i bez tez redakcyjnych, jeszcze nieznormalizowana."""
    if not tekst:
        return "", "", "pusty"
    tezy = ""
    format_ = "bez-znacznika"
    m = RE_SENTENCJA.search(tekst, 0, 40000)
    if m:
        przed = tekst[:m.start()]
        korpus = tekst[m.end():]
        if przed.startswith("Tezy"):
            tezy = przed[4:].strip()
            format_ = "tezy+sentencja"
        elif not przed.strip():
            format_ = "sentencja-od-poczatku"
        elif RE_TYTUL_ARCHIWUM.match(przed.split("\n", 1)[0]):
            format_ = "naglowek-archiwum"
        elif RE_TYTUL_PORTALU.match(przed.split("\n", 1)[0]):
            format_ = "naglowek-portalu"
        else:
            format_ = "inny-przed-sentencja"
        # Tekst przed znacznikiem, który nie jest ani tezami, ani rozpoznanym
        # nagłówkiem, zostawiamy w korpusie: nie wiemy, czy nie jest treścią.
        if format_ == "inny-przed-sentencja":
            korpus = tekst
        return korpus, tezy, format_
    # Brak znacznika Sentencji. Tekst zaczynający się od „Tezy" bez sentencji to same
    # tezy — innego korpusu rekord nie ma, więc tezy są jego korpusem.
    if tekst.startswith("Tezy"):
        return tekst[4:], "", "same-tezy"
    wiersze = tekst.split("\n")
    if wiersze and (RE_TYTUL_ARCHIWUM.match(wiersze[0]) or RE_TYTUL_PORTALU.match(wiersze[0])):
        # Zdejmujemy wyłącznie tytuł i wiersze metryki rozpoznane po początku; każdy
        # inny wiersz uznajemy za treść. Lepiej porównać odrobinę metryki za dużo
        # (obniża podobieństwo, czyli działa na korzyść zachowania rekordu), niż
        # wyciąć zdanie orzeczenia.
        i = 1
        blok_metryki = False
        while i < len(wiersze) and i < 300:
            w = wiersze[i].strip()
            if any(w.startswith(p) for p in WIERSZE_METRYKI):
                blok_metryki = True
                i += 1
                continue
            if not w:
                blok_metryki = False
                i += 1
                continue
            # W bloku metryki stoją krótkie wiersze bez kropki na końcu: artykuły
            # („Ustawa ...: Art. 7") i nazwiska składu („Jan Kowalski /przewodniczący/").
            if blok_metryki and len(w) < 160 and not w.endswith("."):
                i += 1
                continue
            break
        return "\n".join(wiersze[i:]), "", "naglowek-bez-sentencji"
    return tekst, "", format_


# ---- sąd odczytany z własnej treści ----
# Warunek „ten sam organ i ten sam sąd" oceniamy po nazwie sądu z treści, nie po
# katalogu ani polu `organ`: część orzeczeń NSA sprzed 2004 r. leży w katalogu WSA,
# a część rekordów ma w metryce sąd rodzajowy. Nazwa sądu stoi w dwóch miejscach:
# w nagłówku zrzutu (tytuł strony archiwum, tabela portalu) i na początku sentencji
# („Naczelny Sąd Administracyjny w składzie…"). Czytamy tylko formę w mianowniku —
# dopełniacz („od wyroku Wojewódzkiego Sądu Administracyjnego") to cytat innego sądu.

_MIASTA_WSA = ("bial", "bydg", "gdan", "gliw", "gorz", "kato", "kiel", "krak", "lodz",
               "lubl", "olsz", "opol", "pozn", "rzes", "szcz", "wars", "wroc", "toru", "kosz")


def _ascii(s):
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c)).replace("ł", "l").replace("Ł", "L")
    return " ".join("".join(c if c.isalnum() else " " for c in s.lower()).split())


def sad_kanoniczny(nazwa):
    """Nazwa sądu → „NSA", „WSA:<rdzeń miasta>", „WSA:?" (rodzajowa), „SN" albo None."""
    if not nazwa:
        return None
    s = _ascii(nazwa)
    if s.startswith("naczelny sad administracyjny") or s == "nsa" or s.startswith("nsa "):
        return "NSA"
    m = re.match(r"^(?:wojewodzki sad administracyjny|wsa)(?:\s+(?:w|we)\s+([a-z]+))?", s)
    if m:
        if m.group(1):
            rdzen = m.group(1)[:4]
            return f"WSA:{rdzen}" if rdzen in _MIASTA_WSA else "WSA:?"
        return "WSA:?"
    if s.startswith("sad najwyzszy"):
        return "SN"
    return None


RE_SAD_MIANOWNIK = re.compile(
    r"(Naczelny\s+Sąd\s+Administracyjny|NACZELNY\s+SĄD\s+ADMINISTRACYJNY|"
    r"Wojewódzki\s+Sąd\s+Administracyjny(?:\s+we?\s+[A-ZŁŚŻŹĆŃÓĘĄ][a-ząćęłńóśźż]+)?|"
    r"WOJEWÓDZKI\s+SĄD\s+ADMINISTRACYJNY(?:\s+WE?\s+[A-ZŁŚŻŹĆŃÓĘĄ]+)?|Sąd\s+Najwyższy)"
    r"(?!\w)")
RE_SAD_TYTUL_ARCHIWUM = re.compile(
    r"^(?:Wyrok|Postanowienie|Zarządzenie|Zarzadzenie|Uchwała|Uchwala|Orzeczenie|Nakaz|Decyzja)\s+"
    r"(.*?)\s+(?:19|20)\d{2}-\d{2}-\d{2}\s")
RE_SAD_TYTUL_PORTALU = re.compile(r"-\s*(?:Wyrok|Postanowienie|Zarządzenie|Uchwała|Nakaz)\s+(NSA|WSA(?:\s+we?\s+\S+)?)")
RE_SAD_TABELA_PORTALU = re.compile(r"\nSąd\s*\n\s*(?:\n\s*)*([^\n]+)")


def sad_z_naglowka(tekst):
    """Sąd z nagłówka zrzutu (tytuł strony archiwum albo nagłówek portalu)."""
    if not tekst:
        return None
    pierwszy = tekst.split("\n", 1)[0]
    m = RE_SAD_TYTUL_ARCHIWUM.match(pierwszy)
    if m and m.group(1).strip():
        return sad_kanoniczny(m.group(1))
    m = RE_SAD_TYTUL_PORTALU.search(pierwszy)
    if m:
        return sad_kanoniczny(m.group(1))
    m = RE_SAD_TABELA_PORTALU.search(tekst[:3000])
    if m and RE_TYTUL_PORTALU.match(pierwszy):
        return sad_kanoniczny(m.group(1))
    return None


def sad_z_sentencji(korpus):
    """Pierwsza nazwa sądu w mianowniku na początku korpusu (500 znaków)."""
    if not korpus:
        return None
    m = RE_SAD_MIANOWNIK.search(korpus[:500])
    return sad_kanoniczny(m.group(1)) if m else None


def klucz_tresci(korpus):
    """Korpus sprowadzony do liter i cyfr, małe litery, NFKC."""
    if not korpus:
        return ""
    return RE_NIEALFANUM.sub("", unicodedata.normalize("NFKC", korpus).lower())


def skrot(klucz):
    return hashlib.blake2b(klucz.encode("utf-8"), digest_size=16).hexdigest()


def _mieszaj64(x):
    """Finalizator splitmix64 — rozprowadza bity, żeby podział na kosze był równy."""
    x = x ^ (x >> np.uint64(30))
    x = x * np.uint64(0xBF58476D1CE4E5B9)
    x = x ^ (x >> np.uint64(27))
    x = x * np.uint64(0x94D049BB133111EB)
    x = x ^ (x >> np.uint64(31))
    return x


def szyngle(klucz):
    """Tablica 64-bitowych skrótów wszystkich szyngli znakowych długości 9."""
    if not klucz:
        return np.zeros(0, dtype=np.uint64)
    kody = np.frombuffer(klucz.encode("utf-32-le"), dtype=np.uint32).astype(np.uint64)
    n = len(kody)
    k = DLUGOSC_SZYNGLA
    if n <= k:
        h = np.uint64(0)
        with np.errstate(over="ignore"):
            for c in kody:
                h = h * np.uint64(1000003) + c
        return _mieszaj64(np.array([h], dtype=np.uint64))
    with np.errstate(over="ignore"):
        h = np.zeros(n - k + 1, dtype=np.uint64)
        for j in range(k):
            h = h * np.uint64(1000003) + kody[j:n - k + 1 + j]
        return _mieszaj64(h)


def minhash(sz):
    """MinHash jednej permutacji: kosz = 7 najwyższych bitów, wartość = reszta.
    Puste kosze (krótkie teksty) wypełniamy wartością z najbliższego niepustego kosza
    w prawo (densyfikacja rotacyjna), przesuniętą o odległość — dzięki temu dwa
    identyczne zbiory mają identyczną sygnaturę, a podobne zgadzają się w koszach
    z prawdopodobieństwem bliskim podobieństwu Jaccarda."""
    maks = np.uint64(0xFFFFFFFFFFFFFFFF)
    sig = np.full(LICZBA_KOSZY, maks, dtype=np.uint64)
    if len(sz) == 0:
        return sig
    kosze = (sz >> np.uint64(57)).astype(np.int64)
    wartosci = sz & np.uint64((1 << 57) - 1)
    np.minimum.at(sig, kosze, wartosci)
    puste = sig == maks
    if puste.any() and not puste.all():
        idx = np.nonzero(~puste)[0]
        for b in np.nonzero(puste)[0]:
            pos = np.searchsorted(idx, b) % len(idx)
            d = (int(idx[pos]) - int(b)) % LICZBA_KOSZY
            sig[b] = sig[idx[pos]] + np.uint64(d << 57)
    return sig


def cyfry(klucz):
    """Ciągi cyfr korpusu (daty, numery, sygnatury, kwoty) — posortowane."""
    return sorted(RE_CYFRY.findall(klucz))


def jaccard_dokladny(a, b):
    """Dokładne podobieństwo Jaccarda zbiorów szyngli dwóch kluczy oraz zawieranie
    mniejszego w większym."""
    sa = np.unique(szyngle(a))
    sb = np.unique(szyngle(b))
    if len(sa) == 0 and len(sb) == 0:
        return 1.0, 1.0
    wsp = len(np.intersect1d(sa, sb, assume_unique=True))
    suma = len(sa) + len(sb) - wsp
    mniejszy = min(len(sa), len(sb)) or 1
    return wsp / suma, wsp / mniejszy
