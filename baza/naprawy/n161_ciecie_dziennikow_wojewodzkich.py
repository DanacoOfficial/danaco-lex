"""Naprawa 161: cięcie dzienników urzędowych województw (roczniki 1999–2011) do własnej pozycji.

Stare dzienniki wojewódzkie pocięto po stronach, nie po aktach: pod każdą pozycją zapisano tekst
stron, na których ona stoi. Plik niesie więc nagłówki stron („Dziennik Urzędowy / Województwa
Opolskiego Nr 2   - 145 -   Poz.30-31”), skład w dwóch szpaltach (lewa i prawa szpalta obok siebie
w jednym wierszu albo w wierszach naprzemiennych) oraz koniec poprzedniej i początek następnej
pozycji. Skrypt zostawia w treści wyłącznie własną pozycję, w porządku czytania i bez nagłówków
stron. Metryczki nie zmienia.

Metoda (na pliku):
1. Podział treści na strony po nagłówku strony (dwuwierszowym „Dziennik Urzędowy” + „Województwa …
   Nr … strona … Poz. …”, jednowierszowym małopolskim z 1999–2000 r. i odmianach z zepsutym
   kodowaniem). Nagłówki idą precz; winieta numeru (DZIENNIK URZĘDOWY / WOJEWÓDZTWA …) zaczyna
   stronę, ale jej tekst zostaje jak zwykły tekst.
2. Na stronie granica szpalt: kolumna znaków, w której większość niepustych wierszy ma przerwę
   co najmniej 3 spacji (albo kończy się przed nią, albo zaczyna za nią), przy tekście po obu
   stronach i prozie w obu szpaltach. Strona bez takiej kolumny zostaje wierszami jak była.
3. Porządek czytania: strona to ciąg bloków; wiersz przecinający granicę szpalt (tytuł na całą
   szerokość, wiersz tabeli) zamyka blok. W bloku najpierw lewa szpalta, potem prawa. Wiersz
   z samym numerem idzie do tej szpalty (albo na całą szerokość) co tytuł aktu pod nim.
4. Początek pozycji: wiersz z samym numerem (także „Poz. N”), pod nim — także po pustych wierszach —
   tytuł aktu (uchwała, zarządzenie, porozumienie, obwieszczenie …).
5. Wynik: od własnego początku do początku następnej pozycji (numer w oknie do +10).

Straże (plik zostaje bez zmian i idzie do POMINIETE.tsv z powodem):
- własny początek nieobecny albo niejednoznaczny,
- w wyniku nadal początek innej pozycji (±10),
- w wyniku brak wyrazów z pól „Organ:” i „Przedmiot:” metryczki,
- własny początek albo koniec wypada na stronie bez rozpoznawalnych szpalt, na której granica nie
  jest jednoznaczna (strona mieszana: tabele, szpalty nierówne),
- wycinany tekst nie występuje w plikach sąsiednich pozycji (±10) rocznika: pokrycie odcinków
  prefiksu albo sufiksu na dysku < 0,8, a w planie całego rocznika (do punktu stałego, jak pętla 4
  naprawy 145) każdy wycięty odcinek musi zostać w ZACHOWANEJ treści któregoś pliku ±10. Tekst bez
  miejsca (winieta, spis treści numeru) zostaje w pliku o najniższym numerze, który ma go przed
  własnym początkiem — bez cudzego początku i bez ogona wcześniejszej pozycji; gdy takiego pliku nie
  ma, plik zostaje bez zmian,
- bilans znaków: znaki niebiałe wyniku, tekstu wyciętego i nagłówków muszą dać oryginał,
- plik zmieniony w ostatnich 10 minutach (przy planie) albo zmieniony między planem a zapisem.

Przy okazji: podwojony wiersz znacznika „Treść:” (dwa wiersze „Treść:” pod rząd) redukowany do jednego.

Zmiana: kopia oryginału do katalogu zdjętych (ścieżka względna od biblioteki), nowa postać przez
plik tymczasowy w katalogu zdjętych (ten sam dysk) i os.replace; uprawnienia i grupa jak u oryginału.
Każdy ruch — wiersz w MANIFEST.tsv (rodzaj, ścieżka, ścieżka_w_zdjętych, nowa_ścieżka, powód).

Użycie: python-lex n161_ciecie_dziennikow_wojewodzkich.py [--wykonaj] [--proba N] [--katalog woj/rok]
(bez --wykonaj: próba na sucho — liczby, POMINIETE-na-sucho.tsv, PROBA-30.txt)
"""
import collections
import hashlib
import json
import os
import random
import re
import shutil
import sys
import time
from concurrent.futures import ProcessPoolExecutor

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from n145_ciecie_dzu_mp import Tekst, bez_ogonkow, norm, obecny, slowa  # noqa: E402

BIB = "/danaco/projekty/danaco-lex/zrodla_biblioteka"
GALAZ = BIB + "/akty/dzienniki-urzedowe-wojewodztw"
ZDJ = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete"
KAT = ZDJ + "/20260924-ciecie-dziennikow-wojewodzkich"
SCR = "/danaco/uzytkownik/admin/tmp/claude-1001/-danaco-projekty-danaco-lex/f8192cfa-4e1a-4313-af1e-ade477e36023/scratchpad/n161"
ROKI = range(1999, 2012)
OKNO = 10
PROG_POKRYCIA = 0.8
PROG_OBCEJ = 0.5
SWIEZE_S = 600
PROCESY = 8

FN = re.compile(r"^DzUrzWoj-([a-z-]+)_(\d{4})_(?:(\d+)-)?(\d+)\.txt$")
NUMSEG = re.compile(r"^(?:Poz\.\s*)?(\d{1,5}|\d(?: {1,4}\d){1,4})\s*\.?$")


def numer(t):
    """Numer pozycji, gdy wiersz niesie sam numer (także „Poz. N” i cyfry rozstrzelone „1   4   7   2”)."""
    m = NUMSEG.match(t.strip())
    return int(m.group(1).replace(" ", "")) if m else None
_TW = (r"U\s?C\s?H\s?W\s?A\s?[ŁL]\s?[AY]|ZARZ[AĄ]DZENI[EA]|POROZUMIENI[EA]|ANEKS|OBWIESZCZENI[EA]|INFORMACJ[AE]|"
       r"ROZPORZ[AĄ]DZENI[EA]|OG[ŁL]OSZENI[EA]|SPRAWOZDANI[EA]|ROZSTRZYGNI[ĘE]CI[EA]|WYROK|POSTANOWIENI[EA]|DECYZJ[AE]|"
       r"KOMUNIKAT|UMOWA|STATUT|REGULAMIN|SPROSTOWANI[EA]|ZAWIADOMIENI[EA]|WYKAZ|LISTA|PROTOK[OÓ][ŁL]|UGODA|STANOWISKO|"
       r"APEL|ORZECZENI[EA]|OPINIA|TEKST JEDNOLITY|ZESTAWIENI[EA]|KOREKTA|ERRATA|WOJEWODA|PREZYDENT|BURMISTRZ|W[OÓ]JT|"
       r"STAROSTA|MARSZA[ŁL]EK|PREZES|DYREKTOR|KOMENDANT|REGIONALNA|PA[ŃN]STWOWY|OKR[ĘE]GOWY|KOLEGIUM|RADA|SEJMIK|ZARZ[AĄ]D")
_TZ = (r"Uchwa[łl][ayąe]|Zarz[aą]dzeni[ea]|Porozumieni[ea]|Aneks|Obwieszczeni[ea]|Informacj[ae]|Rozporz[aą]dzeni[ea]|"
       r"Og[łl]oszeni[ea]|Sprawozdani[ea]|Rozstrzygni[ęe]ci[ea]|Wyrok|Postanowieni[ea]|Decyzj[ae]|Komunikat|Umowa|Statut|"
       r"Regulamin|Sprostowani[ea]|Zawiadomieni[ea]|Wykaz|Lista|Protok[oó][łl]|Ugoda|Stanowisko|Orzeczeni[ea]|"
       r"Tekst jednolity|Zestawieni[ea]")
# tytuł aktu pod numerem pozycji: rodzaj wersalikami albo rodzaj zwykłym pismem, po którym stoi oznaczenie
# (Nr, organ, „z dnia”, „zawarte”) albo nic — nie „Uchwała wchodzi w życie”, nie „Uchwala się”
TYTUL = re.compile(rf"^(?:(?:{_TW})(?![a-ząćęłńóśźż])|(?:{_TZ})(?:\s*[:.,]?\s*$|\s+(?:N[rR]\.?|nr\.?|No\.?|z dnia|Rady|"
                   r"RADY|Zarz[aą]du|Sejmiku|Wojewody|Prezydenta|Burmistrza|W[óo]jta|Starosty|Marsza[łl]ka|Komisarza|"
                   r"Kolegium|Dyrektora|Komendanta|Prezesa|Regionalnej|Pa[ńn]stwowego|Okr[ęe]gowego|Rektora|Kierownika|"
                   r"G[łl]ównego|Ministra|Powiatowego|Gminnej|Miejskiej|zawart[ey]|w sprawie|\d)))")
NAGL_D = re.compile(r"^\s*(?:Dziennik|DZIENNIK)\s+(?:Urz|URZ)\S{0,8}\s*$")
NAGL_W = re.compile(r"^\s*(?:Województwa|WOJEWÓDZTWA|Wojew[oó]dztwa)\s+\S+")
NAGL_POZ = re.compile(r"^\s*(?:Poz\.|poz\.|[-–—⎯]\s*\d+\s*[-–—⎯]|\d{1,5}\s*$)")
STRONA = re.compile(r"(?:[-–—⎯]\s*\d+\s*[-–—⎯]?|\s{3,}\d{1,5}(?:\s{3,}|\s*$)|Poz\.|poz\.|Nr\s*\d)")
NAGL_1 = re.compile(
    r"^\s*(?:Nr\s*\d+\s*/\s*Poz\..{0,40}\s{2,}Dziennik Urz\S*\s+Wojew\S+\s+\S+\s{2,}\d{1,5}"
    r"|\d{1,5}\s{2,}Dziennik Urz\S*\s+Wojew\S+\s+\S+\s{2,}Nr\s*\d+\s*/\s*Poz\..{0,40}"
    r"|Dziennik Urz\S*\s+Wojew\S+\s+\S+(?:\s+Nr\s*\d+)?\s{2,}[-–—⎯]?\s*\d{1,5}\s*[-–—⎯]?(?:\s{2,}[Pp]oz\..{0,40})?"
    r"|Dziennik Urz\S*\s+Wojew\S+\s+\S+\s+Nr\s*\d+\s*/\s*Poz\..{0,40})\s*$")
WINIETA = re.compile(r"^\s*DZIENNIK\s+URZ\S{0,8}\s*$")
ROZSTRZELONE = re.compile(r"^(\w(?: \w){3,})(?= {2,}|\s*$| \S{2,})")
# luźny wzorzec początku (tylko do straży): rdzeń rodzaju aktu albo organu na początku wiersza pod numerem
LUZNY = re.compile(r"^(?:uchwa|zarz[aą]dz|poroz|decyz|obwiesz|anek|inform|og[łl]osz|sprawozd|rozporz|postanow|"
                   r"rozstrzyg|wyrok|statut|regulam|komunik|umow|sprostow|zawiadom|wykaz|list|protok|ugod|"
                   r"stanowis|apel|orzecz|opini|zestawien|korekt|errat|wojewod|prezyd|burmistrz|w[óo]jt|staros|"
                   r"marsza|prezes|dyrektor|komendant|regionaln|pa[ńn]stw|okr[ęe]g|kolegium|rada|sejmik|tekst jedn)",
                   re.IGNORECASE)


def zwin_rozstrzelone(t):
    """Wiersz z rozstrzelonym początkiem („U c h w a ³ a Nr …”) zwinięty („Uchwała Nr …”); ³ z zepsutego
    kodowania czytane jako ł."""
    t = t.strip().replace("³", "ł")
    m = ROZSTRZELONE.match(t)
    return m.group(1).replace(" ", "") + t[m.end():] if m else t


NAGL_TYTUL = re.compile(r"^\s*Dziennik Urz\S{0,8}\s+Wojew\S+\s+\S+\s*$")
NR_STRONY = re.compile(r"^\s*[-–—⎯]\s*\d{1,5}\s*[-–—⎯]\s*$")

# ─────────────────────────── strony i szpalty ───────────────────────────


def naglowki(w):
    """Indeksy wierszy nagłówków stron i indeksy wierszy, od których zaczyna się nowa strona."""
    hdr, poczatki_stron = set(), [0]
    i = 0
    while i < len(w):
        l = w[i]
        if NAGL_D.match(l):
            j = i + 1
            while j < len(w) and j <= i + 2 and not w[j].strip():
                j += 1
            if j < len(w) and j <= i + 2:
                nx = w[j]
                if NAGL_W.match(nx) and STRONA.search(nx) and not WINIETA.match(l):
                    # numer strony bywa w osobnym, trzecim wierszu nagłówka („- 599 -”)
                    k = j + 1
                    while k < len(w) and k <= j + 2 and not w[k].strip():
                        k += 1
                    if k < len(w) and k <= j + 2 and NR_STRONY.match(w[k]):
                        j = k
                    hdr.update(range(i, j + 1))
                    poczatki_stron.append(i)
                    i = j + 1
                    continue
                if NAGL_POZ.match(nx) and len(nx.strip()) < 160:
                    hdr.update(range(i, j + 1))
                    poczatki_stron.append(i)
                    i = j + 1
                    continue
                if WINIETA.match(l) and NAGL_W.match(nx):
                    poczatki_stron.append(i)  # winieta numeru: nowa strona, tekst zostaje
                    i = j + 1
                    continue
        elif NAGL_1.match(l):
            hdr.add(i)
            poczatki_stron.append(i)
        elif NR_STRONY.match(l):
            # sam numer strony („— 3326 —”) w osobnym wierszu: nagłówek strony bez tytułu dziennika
            hdr.add(i)
            poczatki_stron.append(i)
        elif NAGL_TYTUL.match(l):
            # skany 1999–2000: numer strony w wierszu nad tytułem dziennika („2134” / „Dziennik Urzędowy
            # Województwa Małopolskiego”)
            j = i - 1
            while j >= 0 and j >= i - 2 and not w[j].strip():
                j -= 1
            if j >= 0 and j >= i - 2 and re.match(r"^\s*\d{1,5}\s*$", w[j]) and j not in hdr:
                hdr.update(range(j, i + 1))
                poczatki_stron.append(j)
        i += 1
    return hdr, sorted(set(poczatki_stron))


def przebiegi_spacji(l, W):
    """Maksymalne przebiegi spacji w wierszu dopełnionym do W: [(a, b, rodzaj)] rodzaj: 'lead', 'in', 'trail'."""
    out = []
    n = len(l)
    s = n - len(l.lstrip(" "))
    e = len(l.rstrip(" "))
    if s > 0:
        out.append((0, s, "lead"))
    for m in re.finditer(r" {3,}", l[s:e]):
        out.append((s + m.start(), s + m.end(), "in"))
    if e < W:
        out.append((e, W, "trail"))
    return out


def granica_szpalt(lin, W=None, minimum=6):
    """Kolumna granicy szpalt strony albo None. lin: wiersze strony (bez nagłówków, tabulatory rozwinięte)."""
    nie = [l for l in lin if l.strip()]
    if len(nie) < minimum:
        return None
    W = W or max(len(l.rstrip()) for l in nie)
    if W < 50:
        return None
    rz = [0] * (W + 2)   # wiersze z przerwą w kolumnie x
    wew = [0] * (W + 2)  # z przerwą wewnątrz tekstu (tekst po obu stronach)
    lew = [0] * (W + 2)  # kończą się przed x (tekst tylko z lewej)
    pra = [0] * (W + 2)  # zaczynają się za x
    for l in nie:
        for a, b, r in przebiegi_spacji(l.rstrip(), W):
            x0, x1 = (a + 1 if r != "lead" else 0), (b - 1 if r != "trail" else W + 1)
            if x1 <= x0:
                continue
            for arr in (rz, {"in": wew, "lead": pra, "trail": lew}[r]):
                arr[x0] += 1
                arr[min(x1, W + 1)] -= 1
    for arr in (rz, wew, lew, pra):
        for x in range(1, W + 2):
            arr[x] += arr[x - 1]
    lo, hi = int(W * 0.3), int(W * 0.7)
    najl = None
    for x in range(lo, hi + 1):
        if lew[x] + wew[x] < 3 or pra[x] + wew[x] < 3:
            continue
        k = (rz[x], wew[x])
        if najl is None or k > najl[0]:
            najl = (k, x)
    if not najl:
        return None
    (ile, ile_wew), x = najl
    # strefa szpalt: od pierwszego do ostatniego wiersza z tekstem po obu stronach x (tytuł nad nią
    # i podpis pod nią mogą iść na całą szerokość)
    obie = [k for k, l in enumerate(nie) if len(l) > x + 1 and l[x - 1:x + 2].strip() == "" and l[:x].strip() and l[x:].strip()]
    if not obie:
        return None
    strefa = nie[obie[0]:obie[-1] + 1]
    w_strefie = sum(1 for l in strefa if not (len(l) > x - 1 and l[max(0, x - 1):x + 2].strip()))
    if (w_strefie < 0.8 * len(strefa) or len(strefa) < 0.5 * len(nie)
            or ile_wew + min(lew[x], pra[x]) < 0.25 * len(nie)):
        return None
    # środek doliny: najszersza równa wartość wokół x
    a = x
    while a - 1 >= lo and rz[a - 1] == ile:
        a -= 1
    b = x
    while b + 1 <= hi and rz[b + 1] == ile:
        b += 1
    x = (a + b) // 2
    # proza w obu szpaltach: kawałki z co najmniej 3 wyrazami
    lp, rp = [], []
    for l in nie:
        if len(l) > x and l[x - 1:x + 2].strip() == "":
            L, R = l[:x].strip(), l[x:].strip()
            if L:
                lp.append(L)
            if R:
                rp.append(R)
    if len(lp) < 3 or len(rp) < 3:
        return None

    def proza(ps):
        return sum(len(re.findall(r"[^\W\d_]{2,}", p)) >= 3 for p in ps) / len(ps)
    if proza(lp) < 0.5 or proza(rp) < 0.5:
        return None
    return x


def jednoszpaltowa(lin):
    """Strona bez śladu szpalt: mało wierszy z przerwą ≥3 spacji w środkowej części szerokości."""
    nie = [l for l in lin if l.strip()]
    if not nie:
        return True
    W = max(len(l.rstrip()) for l in nie)
    lo, hi = W * 0.25, W * 0.75
    z = 0
    for l in nie:
        s = len(l) - len(l.lstrip())
        e = len(l.rstrip())
        if any(lo <= s + m.start() <= hi or lo <= s + m.end() <= hi for m in re.finditer(r" {3,}", l[s:e])):
            z += 1
    return z <= max(1, 0.15 * len(nie))


def klasa(l, x):
    """'L', 'R', 'S' (obie szpalty), 'F' (przecina granicę) dla wiersza na stronie z granicą x."""
    if len(l) > x - 1 and l[max(0, x - 1):x + 2].strip():
        return "F"
    L, R = l[:x].strip(), l[x:].strip()
    if L and R:
        return "S"
    return "L" if L else "R"


def uklad_szpalt(lin, x):
    """Wiersze obszaru z granicą szpalt x w porządku czytania (bloki: lewa szpalta, potem prawa)."""
    wyj = []
    kl = [klasa(l, x) if l.strip() else "_" for l in lin]
    W = max(len(l.rstrip()) for l in lin if l.strip())
    mL = min((len(l) - len(l.lstrip()) for l, c in zip(lin, kl) if c in ("L", "S")), default=0)
    mR = min((len(l) - len(l[x:].lstrip()) for l, c in zip(lin, kl) if c in ("R", "S")), default=x)
    for k, l in enumerate(lin):
        # wiersz wyśrodkowany na stronie (tytuł, numer), nie przy marginesie szpalty: na całą szerokość
        if kl[k] not in ("L", "R") or len(re.split(r"\s{3,}", l.strip())) != 1:
            continue
        a, b = len(l) - len(l.lstrip()), len(l.rstrip())
        if mL - 1 <= a <= mL + 8 or mR - 1 <= a <= mR + 8:
            continue
        c = (a + b) / 2
        srodek_szp = (mL + x) / 2 if kl[k] == "L" else (x + W) / 2
        if abs(c - W / 2) < abs(c - srodek_szp):
            kl[k] = "F"
    txt = {}
    # numer pozycji zostaje w swojej szpalcie; gdy pierwszy tekst pod nim w tej szpalcie to wiersz na całą
    # szerokość (tytuł), numer też idzie na całą szerokość
    for k, l in enumerate(lin):
        if kl[k] not in ("L", "R") or numer(l) is None:
            continue
        strona = kl[k]
        for j in range(k + 1, min(k + 8, len(lin))):
            if kl[j] == "_":
                continue
            if kl[j] == "F":
                kl[k] = "F"
                break
            if kl[j] == "S" or kl[j] == strona:
                break
        if kl[k] != "F":
            txt[k] = l.strip()
    # wcięcie prawej szpalty: najmniejszy początek kawałka prawego
    starty_r = [len(l) - len(l[x:].lstrip()) for k, (l, c) in enumerate(zip(lin, kl)) if c in ("R", "S") and k not in txt]
    mr = min(starty_r) if starty_r else x
    Lb, Rb = [], []

    def oproznij():
        wyj.extend(Lb)
        wyj.extend(Rb)
        Lb.clear()
        Rb.clear()
    for k, (l, c) in enumerate(zip(lin, kl)):
        if c == "_":
            if Lb or Rb:
                Lb.append("")
                Rb.append("")
            else:
                wyj.append("")
        elif c == "F":
            oproznij()
            wyj.append(l.rstrip())
        elif k in txt:
            (Lb if c == "L" else Rb).append(txt[k])
        else:
            if c in ("L", "S"):
                Lb.append(l[:x].rstrip())
            if c in ("R", "S"):
                Rb.append(l[mr:].rstrip())
    oproznij()
    return wyj


def pasma(lin):
    """Podział obszaru na pasma rozdzielone co najmniej dwoma pustymi wierszami: [(od, do)]."""
    out, a, puste = [], 0, 0
    for i, l in enumerate(lin):
        if l.strip():
            if puste >= 2 and i - puste > a:
                out.append((a, i - puste))
                a = i - puste
            puste = 0
        else:
            puste += 1
    out.append((a, len(lin)))
    return out


def czytaj(tresc):
    """Treść w porządku czytania: lista (tekst, strona, rodzaj, typ obszaru) — rodzaj 'n' nagłówek strony,
    't' tekst; typ obszaru: 'szpalty', 'jedna' (bez śladu szpalt), 'mieszana' (tabele, szpalty nierozpoznane).
    Strona bez granicy szpalt na całej wysokości: próba po pasmach (np. spis treści nad składem w szpaltach)."""
    surowe = tresc.split("\n")
    w = [l.expandtabs(8) for l in surowe]
    hdr, ps = naglowki(w)
    ps = ps + [len(w)]
    wyj = []
    for si in range(len(ps) - 1):
        idx = list(range(ps[si], ps[si + 1]))
        for i in idx:
            if i in hdr:
                wyj.append((surowe[i], si, "n", ""))
        tresc_i = [i for i in idx if i not in hdr]
        lin = [w[i] for i in tresc_i]
        if not any(l.strip() for l in lin):
            wyj.extend((surowe[i], si, "t", "jedna") for i in tresc_i)
            continue
        x = granica_szpalt(lin)
        if x is not None:
            wyj.extend((t, si, "t", "szpalty") for t in uklad_szpalt(lin, x))
            continue
        W = max(len(l.rstrip()) for l in lin if l.strip())
        obsz = []  # [(od, do, x)] — sąsiednie pasma z tą samą granicą scalone
        for a, b in pasma(lin):
            xb = granica_szpalt(lin[a:b], W, 5)
            if obsz and xb is not None and obsz[-1][2] is not None and abs(obsz[-1][2] - xb) <= 4:
                obsz[-1] = (obsz[-1][0], b, obsz[-1][2])
            elif obsz and xb is None and obsz[-1][2] is None:
                obsz[-1] = (obsz[-1][0], b, None)
            else:
                obsz.append((a, b, xb))
        for a, b, xb in obsz:
            if xb is not None:
                x2 = granica_szpalt(lin[a:b], W, 5) or xb
                wyj.extend((t, si, "t", "szpalty") for t in uklad_szpalt(lin[a:b], x2))
            else:
                typ = "jedna" if jednoszpaltowa(lin[a:b]) else "mieszana"
                wyj.extend((surowe[tresc_i[k]], si, "t", typ) for k in range(a, b))
    return wyj


def zwin(linie):
    """Zwija ciągi pustych wierszy do jednego, bez pustych na początku i końcu."""
    out = []
    for t in linie:
        if not t.strip():
            if out and out[-1] == "":
                continue
            out.append("")
        else:
            out.append(t)
    while out and out[0] == "":
        out.pop(0)
    while out and out[-1] == "":
        out.pop()
    return out


def poczatki_pozycji(ro):
    """[(indeks w ro, numer)] — wiersz z samym numerem, pod nim (po pustych) tytuł aktu."""
    out = []
    for i, (t, s, r, _) in enumerate(ro):
        if r != "t":
            continue
        n = numer(t)
        if n is None:
            continue
        for j in range(i + 1, min(i + 8, len(ro))):
            tj, sj, rj, _ = ro[j]
            if rj == "n" or not tj.strip():
                continue
            if TYTUL.match(zwin_rozstrzelone(tj)):
                out.append((i, n))
            break
    return out


def mozliwe_poczatki(ro):
    """[(indeks w ro, numer)] — luźniej niż poczatki_pozycji(): sam numer, pod nim (po pustych, do 3 wierszy
    niepustych) wiersz zaczynający się rdzeniem rodzaju aktu albo organu. Tylko do straży."""
    out = []
    for i, (t, s, r, _) in enumerate(ro):
        if r != "t":
            continue
        n = numer(t)
        if n is None:
            continue
        k = 0
        for j in range(i + 1, min(i + 10, len(ro))):
            tj, sj, rj, _ = ro[j]
            if rj == "n" or not tj.strip():
                continue
            k += 1
            if LUZNY.match(zwin_rozstrzelone(tj)):
                out.append((i, n))
                break
            if k >= 3:
                break
    return out


# ─────────────────────────── plik ───────────────────────────

POZ_NAGL = re.compile(r"[Pp]oz\.?\s*:?\s*([\d\s,i\-–—]+)")
OGOLNE = set("""rady rada miejskiej miejska gminy gmina miasta miasto powiatu powiat zarzadu zarzad wojta burmistrza
prezydenta starosty wojewody sejmiku wojewodztwa sprawie zmiany zmian zmieniajaca zmieniajacej uchwaly uchwale uchwala
budzecie budzetu budzet roku rok nr dnia oraz ktorych ktore niektorych okreslenia ustalenia zasad sposobu trybu
""".split())


def pozycje_naglowka(t):
    """Numery pozycji z pola „Poz.” nagłówka strony (zakresy rozwinięte); pusty zbiór, gdy brak."""
    m = POZ_NAGL.search(t)
    if not m:
        return set()
    out = set()
    for a, b in re.findall(r"(\d+)\s*(?:[-–—]\s*(\d+))?", m.group(1)):
        a = int(a)
        if b and 0 <= int(b) - a <= 30:
            out.update(range(a, int(b) + 1))
        else:
            out.add(a)
    return out


def podziel(txt):
    i = txt.find("\nTreść:")
    if i < 0:
        return None
    j = txt.find("\n", i + 1)
    if j < 0:
        return txt + "\n", ""
    return txt[: j + 1], txt[j + 1:]


def odc(t):
    """Odcinki wiersza: kawałki rozdzielone ≥3 spacjami, białe znaki znormalizowane."""
    return [norm(x) for x in re.split(r"\s{3,}", t.strip()) if norm(x)]


def rdzen(x):
    x = bez_ogonkow(x.lower()).replace("ł", "l")
    return x[:max(4, min(5, len(x) - 1))]


def rdzenie(t):
    """Rdzenie wyrazów (4 i 5 pierwszych liter) tekstu z sklejonymi przeniesieniami."""
    t = re.sub(r"(\w)-[ \t]*\n[ \t]*(\w)", r"\1\2", t)
    out = set()
    for x in re.findall(r"[^\W\d_]{4,}", t.lower()):
        x = bez_ogonkow(x).replace("ł", "l")
        out.add(x[:4])
        out.add(x[:5])
    return out


def zgodnosc_metryczki(metr, tekst):
    """None, gdy wynik niesie wyrazy z pól Organ i Przedmiot; inaczej opis braku."""
    r = rdzenie(tekst)
    braki = []
    for pole, prog in (("Organ", 1), ("Przedmiot", 0.5)):
        m = re.search(rf"(?m)^{pole}: (.*)$", metr)
        if not m:
            continue
        k = {rdzen(x) for x in re.findall(r"[^\W\d_]{4,}", m.group(1))
             if bez_ogonkow(x.lower()).replace("ł", "l") not in OGOLNE}
        k = {x for x in k if not any(x == o[:len(x)] for o in OGOLNE)}
        if not k:
            continue
        ile = len(k & r)
        if (prog == 1 and ile == 0) or (prog < 1 and ile < max(1, prog * len(k))):
            braki.append(f"{pole.lower()}:{ile}/{len(k)}")
    return ";".join(braki) or None


def bilans(tresc, ro):
    """Porządek czytania niczego nie gubi ani nie dodaje: te same znaki niebiałe co w treści."""
    a = collections.Counter(c for c in tresc if not c.isspace())
    b = collections.Counter(c for t, s, r, _ in ro for c in t if not c.isspace())
    return a == b


def tekst(ro, i0, i1):
    return any(r == "t" and t.strip() for t, _, r, _ in ro[i0:i1])


def analiza_pliku(path):
    """Rozbiór pliku: metryczka, porządek czytania, początki, własny odcinek. Słownik z polem 'powod' przy straży."""
    nazwa = os.path.basename(path)
    m = FN.match(nazwa)
    d = {"p": path, "poz": int(m.group(4)), "nr": m.group(3)}
    txt = open(path, encoding="utf-8").read()
    d["txt"] = txt
    d["mtime"] = os.stat(path).st_mtime
    pd = podziel(txt)
    if not pd:
        d["powod"] = "brak-znacznika-tresci"
        return d
    metr, tresc = pd
    d["metr"] = metr
    # podwojony znacznik „Treść:” (dwa wiersze pod rząd)
    d["podwojona"] = bool(re.match(r"Treść:[ \t]*\n", tresc))
    if d["podwojona"]:
        tresc = tresc[tresc.find("\n") + 1:]
    d["tresc"] = tresc
    ro = czytaj(tresc)
    d["ro"] = ro
    if not bilans(tresc, ro):
        d["powod"] = "bilans-znakow-porzadku-czytania"
        return d
    d["odc"] = [odc(t) if r == "t" else [] for t, s, r, _ in ro]
    st = poczatki_pozycji(ro)
    d["starty"] = st
    d["mozliwe"] = [(i, n) for i, n in mozliwe_poczatki(ro) if n != d["poz"] and 0 < abs(n - d["poz"]) <= OKNO]
    poz = d["poz"]
    wl = [i for i, n in st if n == poz]
    d["obce_starty"] = [i for i, n in st if n != poz and 0 < abs(n - poz) <= OKNO]
    if not tekst(ro, 0, len(ro)):
        d["powod"] = "pusta-tresc"
        return d
    if len(wl) != 1:
        if wl:
            d["powod"] = "wiele-wlasnych-poczatkow"
        else:
            d["powod"] = "brak-wlasnego-poczatku" + (": sa obce poczatki" if d["obce_starty"] else ": bez obcych poczatkow")
        return d
    s = wl[0]
    e = min([i for i in d["obce_starty"] if i > s], default=len(ro))
    d["s"], d["e"] = s, e
    d["cudzy"] = tekst(ro, 0, s) or tekst(ro, e, len(ro))
    if not d["cudzy"]:
        d["powod"] = "bez-cudzego-tekstu"
        return d
    # nagłówki stron w obszarze własnym muszą wymieniać własną pozycję (poza stroną początku i końca)
    nagl = collections.defaultdict(str)
    pierwszy = {}
    for i, (t, sj, r, _) in enumerate(ro):
        pierwszy.setdefault(sj, i)
        if r == "n":
            nagl[sj] += " " + t
    strony_wl = {ro[i][1] for i in range(s, e) if ro[i][2] == "t" and ro[i][0].strip()}
    for sj in sorted(strony_wl):
        pz = pozycje_naglowka(nagl.get(sj, ""))
        if pz and poz not in pz and sj != ro[s][1] and (e >= len(ro) or sj != ro[e][1]):
            d["powod"] = f"w-wyniku-strona-cudzej-pozycji: strona {sj} Poz. {sorted(pz)[:4]}"
            return d
    zm = zgodnosc_metryczki(d["metr"], "\n".join(t for t, _, r, _ in ro[s:e] if r == "t"))
    if zm:
        d["powod"] = f"wynik-bez-wyrazow-metryczki: {zm}"
        return d
    # granice w obszarze bez rozpoznanych szpalt: tylko gdy jednoznaczne
    for gr, nazwa_gr in ((s, "poczatek"), (e, "koniec")):
        if gr < len(ro) and ro[gr][3] == "mieszana" and not granica_jednoznaczna(ro, gr):
            d["powod"] = f"strona-bez-szpalt: {nazwa_gr} na stronie {ro[gr][1]}"
            return d
    return d


def granica_jednoznaczna(ro, i):
    """W obszarze mieszanym: numer jest pierwszym tekstem obszaru na stronie albo tytuł pod numerem stoi sam
    w wierszu i przecina środek szerokości strony (tytuł na całą szerokość, nie w szpalcie)."""
    sj = ro[i][1]
    przed = [t for t, s, r, typ in ro[:i] if s == sj and r == "t" and typ != "szpalty" and t.strip()]
    if not przed:
        return True
    strona = [t.expandtabs(8) for t, s, r, _ in ro if s == sj and r == "t" and t.strip()]
    W = max(len(t.rstrip()) for t in strona)
    for t, s, r, _ in ro[i + 1:i + 8]:
        if r != "t" or not t.strip():
            continue
        t = t.expandtabs(8)
        a, b = len(t) - len(t.lstrip()), len(t.rstrip())
        return a < W / 2 < b and len(re.split(r"\s{3,}", t.strip())) == 1
    return False


# ─────────────────────────── plan rocznika ───────────────────────────


class Rocznik:
    """Pliki jednego rocznika: odcinki treści (skróty), sąsiedzi ±OKNO po pozycji, plan cięcia.
    Pełny rozbiór (porządek czytania, odcinki) trzymany tylko dla kandydatów do cięcia; reszta — zbiór
    skrótów odcinków (wspólny dla plików o identycznej treści), tekst czytany z dysku, gdy potrzebny."""

    def __init__(self, katalog):
        self.katalog = katalog
        self.pliki = {}
        teraz = time.time()
        zbiory = {}
        for e in sorted(os.scandir(os.path.join(GALAZ, katalog)), key=lambda e: e.name):
            if not FN.match(e.name):
                continue
            d = analiza_pliku(e.path)
            if "powod" not in d and teraz - d["mtime"] < SWIEZE_S:
                d["powod"] = "zmieniony-w-ostatnich-10-minutach"
            if "odc" not in d:
                d["odc"] = [odc(x) for x in (d.get("tresc") or "").split("\n")]
            klucz = hash(d.get("tresc") or "")
            if klucz not in zbiory:
                zbiory[klucz] = frozenset(hash(o) for w in d["odc"] for o in w)
            d["zb"] = zbiory[klucz]
            d["cudzy_"] = bool(d.get("cudzy")) or bool(d.get("obce_starty"))
            d["dl"] = len(d.get("txt", ""))
            d["skrot"] = hashlib.sha1(d.get("txt", "").encode()).hexdigest()
            pd_ = podziel(d.get("txt", ""))
            d["tresc_h"] = hashlib.sha1((pd_[1] if pd_ else "").encode()).hexdigest()
            if "powod" in d:
                for k in ("ro", "odc", "tresc", "txt", "metr", "starty"):
                    d.pop(k, None)
            else:
                d["odc_h"] = [[hash(o) for o in w] for w in d["odc"]]
                d.pop("txt", None)
            self.pliki[e.path] = d
        self.po_poz = collections.defaultdict(list)
        self.po_nr = collections.defaultdict(list)
        for p, d in self.pliki.items():
            self.po_poz[d["poz"]].append(p)
            if d["nr"]:
                self.po_nr[d["nr"]].append(p)
        self._okno, self._bliskie = {}, {}
        self.plan = {}
        self.zach = {}
        self.tekst_cache = collections.OrderedDict()

    def bliskie(self, p):
        """Pliki pozycji ±OKNO w roczniku (bez p)."""
        if p not in self._bliskie:
            q = self.pliki[p]["poz"]
            self._bliskie[p] = [x for n in range(q - OKNO, q + OKNO + 1) for x in self.po_poz.get(n, ()) if x != p]
        return self._bliskie[p]

    def okno(self, p):
        """Sąsiedzi p: pozycje ±OKNO w roczniku i pozycje tego samego numeru dziennika (bez p)."""
        if p not in self._okno:
            b = self.bliskie(p)
            nr = [x for x in self.po_nr.get(self.pliki[p]["nr"], ()) if x != p and x not in set(b)]
            self._okno[p] = b + nr
        return self._okno[p]

    def ustaw(self, p, ab):
        if ab is None:
            self.plan.pop(p, None)
            self.zach.pop(p, None)
        else:
            self.plan[p] = ab
            oh = self.pliki[p]["odc_h"]
            self.zach[p] = {h for i in range(*ab) for h in oh[i]}

    def ma(self, x, h):
        """Czy plik x zachowuje odcinek o skrócie h (w planie albo w całości)."""
        return h in self.zach[x] if x in self.plan else h in self.pliki[x]["zb"]

    def _tekst(self, k, linie):
        if k in self.tekst_cache:
            self.tekst_cache.move_to_end(k)
            return self.tekst_cache[k]
        t = Tekst(linie())
        self.tekst_cache[k] = t
        if len(self.tekst_cache) > 200:
            self.tekst_cache.popitem(last=False)
        return t

    def tresc_z_dysku(self, x):
        d = self.pliki[x]
        if "tresc" in d:
            return d["tresc"]
        pd = podziel(open(x, encoding="utf-8").read())
        return pd[1] if pd else ""

    def tekst_zachowany(self, x):
        if x in self.plan:
            a, b = self.plan[x]
            ro = self.pliki[x]["ro"]
            return self._tekst((x, a, b), lambda: [t for t, _, r, _ in ro[a:b] if r == "t"])
        return self.tekst_pelny(x)

    def tekst_pelny(self, x):
        return self._tekst((x, "pelny"), lambda: self.tresc_z_dysku(x).split("\n"))

    def obecny_na_dysku(self, p, o, h):
        if any(h in self.pliki[x]["zb"] for x in self.okno(p)):
            return True
        return obecny(o, [self.tekst_pelny(x) for x in self.bliskie(p)])

    def obecny_w_planie(self, p, o, h):
        if any(self.ma(x, h) for x in [p] + self.okno(p)):
            return True
        return obecny(o, [self.tekst_zachowany(x) for x in [p] + self.bliskie(p)])

    def cudzy_obszar(self, g, i0, i1, wczesniejsze):
        """Czy wiersze [i0, i1) pliku g to ogon wcześniejszej (albo głowa późniejszej) pozycji: ponad PROG_OBCEJ
        dłuższych odcinków jest w zachowanej treści sąsiadów o niższym (wyższym) numerze."""
        dg = self.pliki[g]
        inne = [self.tekst_zachowany(x) for x in self.bliskie(g)
                if (self.pliki[x]["poz"] < dg["poz"]) == wczesniejsze and self.pliki[x]["poz"] != dg["poz"]]
        dl = [o for k in range(i0, i1) for o in dg["odc"][k] if len(slowa(o)) >= 4]
        return bool(dl and inne and sum(obecny(o, inne) for o in dl) / len(dl) > PROG_OBCEJ)

    def pokrycie(self, p, i0, i1):
        d = self.pliki[p]
        od = [(o, h) for i in range(i0, i1) for o, h in zip(d["odc"][i], d["odc_h"][i])]
        return 1.0 if not od else sum(self.obecny_na_dysku(p, o, h) for o, h in od) / len(od)

    def zaplanuj(self):
        """Plan rocznika do punktu stałego. Zwraca {ścieżka: (decyzja, nowy_tekst|None, opis)}."""
        wynik = {}
        for p, d in self.pliki.items():
            if "powod" in d:
                wynik[p] = (d["powod"], None, "")
                continue
            s, e = d["s"], d["e"]
            kp, ks = self.pokrycie(p, 0, s), self.pokrycie(p, e, len(d["ro"]))
            d["kp"], d["ks"] = kp, ks
            if ks < PROG_POKRYCIA:
                wynik[p] = ("tekst-sasiada-tylko-tutaj", None, f"pokrycie_prefiksu={kp:.2f} sufiksu={ks:.2f}")
                continue
            # prefiks, którego nie ma u sąsiadów (spis treści, winieta numeru), zostaje w pliku
            self.ustaw(p, (s if kp >= PROG_POKRYCIA else 0, e))
        odrzucone = {}
        runda = 0
        while True:
            runda += 1
            rozszerz, porzuc = self.runda()
            zmiana = False
            for (g, strona), k in rozszerz.items():
                if g not in self.plan:
                    continue
                a, b = self.plan[g]
                if strona == "a" and k < a:
                    self.ustaw(g, (k, b))
                    zmiana = True
                elif strona == "b" and k > b:
                    self.ustaw(g, (a, k))
                    zmiana = True
            if zmiana:  # zachowana treść urosła — najpierw sprawdzić od nowa, potem porzucać
                continue
            for p, w in porzuc.items():
                if p in self.plan:
                    self.ustaw(p, None)
                    odrzucone[p] = w
                    zmiana = True
            if not zmiana:
                break
            if runda > 60:
                for p in list(self.plan):
                    odrzucone[p] = "brak-punktu-stalego"
                    self.ustaw(p, None)
                break
        for p, w in odrzucone.items():
            wynik[p] = (w.split(":")[0], None, w)
        for p, (a, b) in self.plan.items():
            d = self.pliki[p]
            ro = d["ro"]
            obce = [i for i, n in d["starty"] if a <= i < b and n != d["poz"]]
            if obce:
                wynik[p] = ("po-cieciu-nadal-sasiad", None, f"wiersze {obce[:3]}")
                continue
            luzne = [(i, n) for i, n in d["mozliwe"] if a <= i < b]
            if luzne:
                wynik[p] = ("po-cieciu-mozliwy-poczatek-sasiada", None,
                            f"numer bez rozpoznanego tytulu w wyniku: {luzne[:3]}")
                continue
            if a < d["s"] and self.cudzy_obszar(p, a, d["s"], True):
                # zachowany prefiks nie może być ogonem wcześniejszej pozycji
                wynik[p] = ("prefiks-bez-miejsca-z-ogonem-poprzedniej", None, f"pokrycie_prefiksu={d['kp']:.2f}")
                continue
            if b > d["e"] and self.cudzy_obszar(p, d["e"], b, False):
                wynik[p] = ("sufiks-bez-miejsca-z-glowa-nastepnej", None, f"pokrycie_sufiksu={d['ks']:.2f}")
                continue
            linie = zwin([t for t, _, r, _ in ro[a:b] if r == "t"])
            if not linie:
                wynik[p] = ("pusty-wynik", None, "")
                continue
            nowa = d["metr"] + "\n".join(linie) + "\n"
            opis = (f"ciecie do wlasnej pozycji; porzadek czytania {a}-{b} z {len(ro)} (wlasny poczatek {d['s']}, "
                    f"nastepna pozycja {d['e']}); "
                    f"usunieto_znakow={d['dl'] - len(nowa)} pokrycie_na_dysku={d['kp']:.2f}/{d['ks']:.2f}"
                    + ("; zostaje tekst wspolny numeru przed pozycja (winieta/spis tresci)" if a < d["s"] else "")
                    + ("; zostaje tekst wspolny numeru po pozycji (stopka numeru)" if b > d["e"] else "")
                    + ("; podwojony znacznik Tresc zredukowany" if d.get("podwojona") else ""))
            wynik[p] = ("tnij", nowa, opis)
        return wynik

    def runda(self):
        """Jedno przejście: rozszerzenia (tekst bez miejsca zostaje u gospodarza) i porzucenia planu."""
        rozszerz, porzuc = {}, {}
        for p in sorted(self.plan, key=lambda x: self.pliki[x]["poz"]):
            d = self.pliki[p]
            a, b = self.plan[p]
            for i in list(range(0, a)) + list(range(b, len(d["ro"]))):
                if d["ro"][i][2] != "t":
                    continue
                for o, h in zip(d["odc"][i], d["odc_h"][i]):
                    if self.obecny_w_planie(p, o, h):
                        continue
                    strona = "a" if i < a else "b"
                    dom = self.dom(p, h, strona)
                    if dom:
                        g, k = dom
                        klucz = (g, strona)
                        rozszerz[klucz] = (min if strona == "a" else max)(rozszerz.get(klucz, k), k)
                    else:
                        porzuc[p] = (f"wyciety-tekst-bez-miejsca: {'prefiks' if strona == 'a' else 'sufiks'} "
                                     f"wiersz {i}: {o[:70]!r}")
                        break
                if p in porzuc:
                    break
        return rozszerz, porzuc

    def dom(self, p, h, strona):
        """Tekst bez miejsca (winieta, spis treści, stopka numeru) zostaje w jednym pliku: przed pozycją — w pliku
        o najniższym numerze, który ma go przed własnym początkiem; po pozycji — w pliku o najwyższym numerze,
        który ma go po własnym końcu; bez cudzego początku między nim a własną pozycją i bez ogona (głowy)
        sąsiedniej pozycji. Zwraca (plik, nowa granica) albo None."""
        kand = [p] + [x for x in self.okno(p) if x in self.plan]
        for g in sorted(kand, key=lambda x: self.pliki[x]["poz"], reverse=(strona == "b")):
            dg = self.pliki[g]
            a, b = self.plan[g]
            if strona == "a":
                ks = [k for k in range(a) if h in dg["odc_h"][k]]
                if not ks:
                    continue
                i0, i1 = max(ks), a
            else:
                ks = [k for k in range(b, len(dg["ro"])) if h in dg["odc_h"][k]]
                if not ks:
                    continue
                i0, i1 = b, min(ks) + 1
            if any(i0 <= j < i1 for j, n in dg["starty"] if n != dg["poz"]):
                continue
            if self.cudzy_obszar(g, i0, i1, strona == "a"):
                continue
            return g, (i0 if strona == "a" else i1)
        return None


def plan_katalogu(katalog):
    """Plan jednego rocznika: (katalog, [(ścieżka, decyzja, nowy_tekst|None, opis, cudzy)], czas)."""
    t0 = time.time()
    r = Rocznik(katalog)
    wyn = r.zaplanuj()
    out = []
    for p, (dec, nowa, opis) in sorted(wyn.items()):
        out.append((p, dec, nowa, opis, r.pliki[p]["cudzy_"], r.pliki[p]["skrot"], r.pliki[p]["tresc_h"]))
    return katalog, out, time.time() - t0


# ─────────────────────────── bieg ───────────────────────────


def katalogi_zakresu():
    out = []
    for woj in sorted(os.listdir(GALAZ)):
        for rok in ROKI:
            k = f"{woj}/{rok}"
            if os.path.isdir(os.path.join(GALAZ, k)):
                out.append(k)
    return out


def wzgl(p):
    return os.path.relpath(p, BIB)


def zapisz(p, nowa, skrot, opis, mf):
    """Kopia oryginału do zdjętych, nowa postać przez plik tymczasowy (ten sam dysk) i os.replace."""
    try:
        teraz = open(p, encoding="utf-8").read()
        st = os.stat(p)
    except FileNotFoundError:
        return "znikl"
    if hashlib.sha1(teraz.encode()).hexdigest() != skrot:
        return "zmieniony-miedzy-planem-a-zapisem"
    if time.time() - st.st_mtime < SWIEZE_S:
        return "zmieniony-w-ostatnich-10-minutach"
    cel = os.path.join(KAT, wzgl(p))
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    shutil.copy2(p, cel)
    tmp = cel + ".nowy.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(nowa)
    os.chmod(tmp, st.st_mode & 0o7777)
    os.chown(tmp, -1, st.st_gid)
    os.replace(tmp, p)
    mf.write(f"zmiana\t{wzgl(p)}\t{cel}\t-\t{opis}\n")
    mf.flush()
    return None


def main():
    wykonaj = "--wykonaj" in sys.argv
    kat = [a.split("=", 1)[1] for a in sys.argv if a.startswith("--katalog=")] or katalogi_zakresu()
    rozmiar = {k: sum(e.stat().st_size for e in os.scandir(os.path.join(GALAZ, k))) for k in kat}
    kat.sort(key=lambda k: -rozmiar[k])
    decyzje = []
    t0 = time.time()
    with ProcessPoolExecutor(PROCESY) as ex:
        for k, out, dt in ex.map(plan_katalogu, kat):
            decyzje += out
            print(f"{k}: {len(out)} plikow, {sum(x[1] == 'tnij' for x in out)} do ciecia, {dt:.0f} s",
                  file=sys.stderr, flush=True)
    os.makedirs(KAT, exist_ok=True)
    powod = lambda x: x[1].split(":")[0]  # noqa: E731
    z_cudzym = [x for x in decyzje if x[4]]
    liczby = {
        "tryb": "wykonanie" if wykonaj else "na-sucho",
        "plikow_w_zakresie": len(decyzje),
        "rocznikow": len(kat),
        "plikow_z_cudzym_tekstem": len(z_cudzym),
        "do_ciecia": sum(x[1] == "tnij" for x in decyzje),
        "z_cudzym_tekstem_zostaje": dict(collections.Counter(powod(x) for x in z_cudzym if x[1] != "tnij").most_common()),
        "bez_cudzego_tekstu": dict(collections.Counter(powod(x) for x in decyzje if not x[4]).most_common()),
        "podwojony_znacznik_tresci": sum("podwojony znacznik" in x[3] for x in decyzje if x[1] == "tnij"),
        "czas_planu_s": round(time.time() - t0),
    }
    # grupy plików o identycznej treści (ta sama strona zapisana pod każdą pozycją, która na niej stoi)
    grupy = collections.defaultdict(list)
    for x in decyzje:
        grupy[(os.path.dirname(x[0]), x[6])].append(x)
    grupy = [g for g in grupy.values() if len(g) > 1]
    liczby["grup_identycznej_tresci"] = len(grupy)
    liczby["plikow_w_grupach"] = sum(len(g) for g in grupy)
    liczby["z_nich_do_ciecia"] = sum(x[1] == "tnij" for g in grupy for x in g)
    liczby["z_nich_zostaje"] = dict(collections.Counter(powod(x) for g in grupy for x in g if x[1] != "tnij").most_common())
    wykaz = os.path.join(KAT, "POMINIETE.tsv" if wykonaj else "POMINIETE-na-sucho.tsv")
    with open(wykaz, "w", encoding="utf-8") as f:
        f.write("powod\tsciezka\topis\n")
        for x in sorted(z_cudzym, key=lambda x: (powod(x), x[0])):
            if x[1] != "tnij":
                f.write(f"{powod(x)}\t{wzgl(x[0])}\t{x[3] or x[1]}\n")
    # próba: 30 losowych wyników obok oryginału
    tn = [x for x in decyzje if x[1] == "tnij"]
    random.seed(161)
    os.makedirs(SCR, exist_ok=True)
    with open(os.path.join(SCR, "PROBA-30.txt" if not wykonaj else "PROBA-30-wykonanie.txt"), "w", encoding="utf-8") as f:
        for x in random.sample(tn, min(30, len(tn))):
            f.write(f"{'#' * 100}\n# {wzgl(x[0])}\n# {x[3]}\n{'=' * 40} ORYGINAL {'=' * 40}\n")
            f.write(open(x[0], encoding="utf-8").read())
            f.write(f"\n{'=' * 40} WYNIK {'=' * 40}\n{x[2]}\n")
    if wykonaj:
        pom = collections.Counter()
        zrobione = 0
        with open(os.path.join(KAT, "MANIFEST.tsv"), "a", encoding="utf-8") as mf:
            if mf.tell() == 0:
                mf.write("rodzaj\tsciezka\tsciezka_w_zdjetych\tnowa_sciezka\tpowod\n")
            with open(wykaz, "a", encoding="utf-8") as fp:
                for p, dec, nowa, opis, cudzy, skrot, _ in tn:
                    blad = zapisz(p, nowa, skrot, opis, mf)
                    if blad:
                        pom[blad] += 1
                        fp.write(f"{blad}\t{wzgl(p)}\tplik bez zmian (przy zapisie)\n")
                    else:
                        zrobione += 1
        liczby["zmienionych"] = zrobione
        liczby["pominiete_przy_zapisie"] = dict(pom)
    with open(os.path.join(KAT, "LICZBY.json" if wykonaj else "LICZBY-na-sucho.json"), "w", encoding="utf-8") as f:
        json.dump(liczby, f, ensure_ascii=False, indent=1)
    print(json.dumps(liczby, ensure_ascii=False, indent=1))
    print("wykaz pominietych:", wykaz)


if __name__ == "__main__":
    main()
