"""Naprawa n142: trzy wady mechaniczne w gałęzi akty biblioteki Danaco LEX (24.09.2026).

Co i dlaczego:
1. Metryczka powielona w treści (dzienniki urzędowe ministrów i urzędów centralnych): pod
   pierwszym wierszem „Treść:” stał drugi komplet metryczki i drugi „Treść:”, a zewnętrzna
   metryczka nie miała „Oznaczenie:”. Zostaje jedna metryczka (pola wewnętrznej kopii, której
   zewnętrzna nie miała — „Stan prawny”), „Oznaczenie:” wedle wzoru tego publikatora z roku
   i pozycji z nazwy pliku, śmieci stron BIP („Opublikowano: … Załączniki: … mapa strony …”)
   zdjęte z pola Tytuł, jeden „Treść:”, treść aktu bez zmian.
2. „$” zamiast „§” w plikach bez ani jednego „§”: „$” stojący przed numerem jednostki
   zamieniony na „§” („$ 1.” → „§ 1.”, „$1” → „§ 1”, „$$ 2-4” → „§§ 2-4”). Kwot i innych
   „$” nie rusza.
3. Zepsute polskie litery w metryczce (tekst 1250 odczytany jako Latin-1: „uchwa³y”):
   najpierw odwrócenie pomyłki kodowania; gdy po nim brakuje liter (wyrazów nie ma w treści),
   Przedmiot brany z nagłówka treści („w sprawie …”) tej samej pozycji. Czego nie da się
   rozstrzygnąć — zostaje bez zmian i trafia do wykazu pominiętych.

Pliku nie nadpisuje się w miejscu: oryginał idzie kopią do katalogu zdjętych, nowa postać
powstaje w pliku tymczasowym na tym samym dysku i wchodzi przez os.replace. Każdy ruch ma
wiersz w MANIFEST.tsv; cofnięcie = skopiowanie pliku z katalogu zdjętych z powrotem.

Pętla poprawkowa 2 (flaga --petla-2) — wyłącznie pozycje wskazane przez weryfikatora:
a. Zepsute litery nadal w metryczce (wykaz WER-zle-znaki-metryczki.tsv): mapowanie znaków
   1250→Latin-1/1252 znak po znaku (także \x9c, \x8c, Œ); Przedmiot z nagłówka treści, gdy
   nagłówek należy do tej pozycji (numer pozycji na początku treści albo „Poz. N”) i metryczka
   opisuje inny akt albo po mapowaniu brakuje liter — brany PIERWSZY „w sprawie” przed
   „Na podstawie”/„§”. Organ: samo mapowanie liter (błędna treść pola to inna wada).
b. Zamiana „$”→„§” z pętli 1 dopisywała spację („$1” → „§ 1”): treść liczona od nowa z oryginału
   w katalogu zdjętych, zamieniany jest wyłącznie znak „$”; „$” poprzedzony czymś innym niż
   odstęp, „(”, „„”, „"” zostaje (np. „EUO|$24” w śmieciu OCR).
c. Pliki bez „§” z pozostałymi „$” przed liczbą (WER-dolar-pozostaly.tsv): zamiana tylko
   „$” w roli paragrafu (wiersz „$ 1.”, „art. 105 $ 2”, klasyfikacja budżetowa „$ 4270 —”);
   pomijane: Dz. Urz. UE (identyfikatory „$05”), pliki ze znakami sterującymi (śmieć OCR),
   kwoty („$ 1,460.”), pliki, w których mniej niż połowa „$” wygląda na paragraf.
d. „Oznaczenie:” w postaci „Nr X, poz. Y” bez roku: MRiRW wedle wzoru „DZ. URZ. MiNROL R.X.Y”,
   KGP wedle wzoru „DZ. URZ. R.Y” (numer dziennika zapisany w manifeście).
e. Dwie nienaprawione powielone metryczki (bez DanacoLex w kopii wewnętrznej): scalenie jak
   w punkcie 1. Pliki uprp z drugim „Treść:” zostają — to nagłówek spisu treści dziennika.
Bieżąca postać pliku zmienianego w pętli 2 idzie do <zdjęte>/petla-2-poprzednia/<ścieżka>;
wiersz manifestu dopisywany (tryb „a”) z powodem „petla-2:…”.

Pętla poprawkowa 3 (flaga --petla-3): opis w docstringu n142_petla3.py.

Użycie: python-lex n142_wady_aktow.py [--wykonaj] [--petla-2 | --petla-3]   (bez --wykonaj: na sucho)
"""
import collections
import json
import os
import re
import shutil
import sys
from multiprocessing import Pool

BIB = "/danaco/projekty/danaco-lex/zrodla_biblioteka"
AKTY = os.path.join(BIB, "akty")
ZDJETE = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/zdjete/20260924-wady-aktow"
TMP = "/danaco/uzytkownik/admin/tmp/danaco-lex-biegi/tmp-n142"
WADY = ("/danaco/uzytkownik/admin/tmp/claude-1001/-danaco-projekty-danaco-lex/"
        "f8192cfa-4e1a-4313-af1e-ade477e36023/scratchpad/kontrole/robocze/"
        "danaco-lex-biegi/tozsamosc/WADY.tsv")
ZN = "\n\nTreść:\n"

# Wzór „Oznaczenie:” wedle plików tego samego publikatora, które je mają; publikator bez
# żadnego wzoru dostaje postać najczęstszą w dziennikach ministrów.
WZOR_DOMYSLNY = "Dz. Urz. z {R} r. poz. {P}"
WZORY = {
    "generalnej-dyrekcji-drog-krajowych-i-autostrad": "DZ. URZ. GDDKIA {R}.{P}",
    "urzedu-transportu-kolejowego": "Dz. Urz. UTK z {R} r. poz. {P}",
}

ZEPSUTE = set("³¹¿œæñêŸ¥Œ£")
MAPA = str.maketrans({"¹": "ą", "³": "ł", "¿": "ż", "œ": "ś", "Ÿ": "ź", "ê": "ę", "æ": "ć",
                      "ñ": "ń", "¥": "Ą", "£": "Ł", "¯": "Ż", "Œ": "Ś", "Ê": "Ę", "Æ": "Ć",
                      "Ñ": "Ń", "\x8f": "Ź", "\x9c": "ś", "\x9f": "ź"})
W_WYRAZ = re.compile(r"[^\W\d_]{4,}")
W_BIP = re.compile(r"\s*-?\s*(?:</font>?\s*)?-?\s*Opublikowano:\s*\d{4}-\d{2}-\d{2}.*$", re.S)
W_DOLAR = re.compile(r"\$(\$?)[ \t]?(?=\d{1,3}[a-z]?(?!\d|[,.]\d))")
W_KWOTA_PO = re.compile(r"\d{1,3}[a-z]?\s*(?:USD|dolar|mln|tys|000)", re.I)
W_NAZWA = re.compile(r".+_(\d{4})_(?:\d+-)?(\d+)\.txt$")


def wyrazy(t):
    return {w.lower() for w in W_WYRAZ.findall(t)}


def napraw_dolary(t):
    if "§" in t or "$" not in t:
        return t, 0
    n = 0
    wynik = []
    ost = 0
    for m in W_DOLAR.finditer(t):
        przed = t[max(0, m.start() - 2):m.start()]
        if re.search(r"[\w$]$|\d\s$", przed) or W_KWOTA_PO.match(t, m.end()):
            continue
        wynik.append(t[ost:m.start()])
        wynik.append("§§ " if m.group(1) else "§ ")
        ost = m.end()
        n += 1
    wynik.append(t[ost:])
    return "".join(wynik), n


def naglowki(tresc):
    """Kandydaci na przedmiot z nagłówka: tekst po „w sprawie” w pierwszych 1500 znakach,
    z uwzględnieniem łamania w szpalty (dalsze wiersze w tej samej kolumnie)."""
    wiersze = tresc[:1500].split("\n")
    wyn = []
    for i, w in enumerate(wiersze):
        for m in re.finditer(r"\bw sprawie\b", w):
            kol = m.start()
            kolumnowy = kol > 10 and (not w[:kol].strip() or re.search(r"\s{4,}$", w[:kol]))
            seg = re.split(r"\s{4,}", w[kol:])[0]
            czesci = [seg]
            for nast in wiersze[i + 1:i + 7]:
                if not nast.strip():
                    if len(czesci) > 1 or czesci[-1].rstrip().endswith("."):
                        break
                    continue
                if kolumnowy:
                    kaw = nast[max(0, kol - 8):]
                    kaw = re.split(r"\s{4,}", kaw.strip())[0] if kaw.strip() else ""
                else:
                    kaw = re.split(r"\s{4,}", nast.strip())[0]
                if not kaw or re.match(r"(Na podstawie|§|\d+\s*$|Art\.)", kaw):
                    break
                czesci.append(kaw)
                if kaw.rstrip().endswith("."):
                    break
            txt = " ".join(c.strip() for c in czesci)
            txt = re.sub(r"(\w)- (\w)", lambda x: x.group(1) + x.group(2)
                         if x.group(2).islower() else x.group(0), txt)
            txt = re.sub(r"\s+", " ", txt).strip()
            txt = re.sub(r"^w sprawie\s*:?\s*", "", txt).rstrip(" .")
            if (len(txt) >= 15 and not (set(txt) & ZEPSUTE) and not txt.endswith("-")
                    and txt.count("(") == txt.count(")") and not re.search(r"\w- \w", txt)):
                wyn.append(txt)
    return wyn


def napraw_metryczke(glowa, tresc, pozycja):
    """Zwraca (nowa_glowa, liczba_poprawionych_pól, lista_nierozstrzygniętych)."""
    slownik_tresci = wyrazy(tresc)
    linie = glowa.split("\n")
    pop = 0
    nier = []
    for i, l in enumerate(linie):
        if ": " not in l:
            continue
        k, v = l.split(": ", 1)
        if not (set(v) & ZEPSUTE):
            continue
        nowa = None
        try:
            d = v.encode("latin-1").decode("cp1250")
            if not (set(d) & ZEPSUTE):
                nowa = d
        except UnicodeError:
            pass
        if nowa is None:
            nowa = v.translate(MAPA)
        ww = wyrazy(nowa)
        brak = [w for w in ww if w not in slownik_tresci]
        if ww and len(brak) / len(ww) <= 0.1 and not (set(nowa) & ZEPSUTE):
            linie[i] = f"{k}: {nowa}"
            pop += 1
            continue
        if k == "Przedmiot":
            kand = naglowki(tresc)
            best, ocena = None, 0.0
            for c in kand:
                cw = wyrazy(c)
                if not cw:
                    continue
                o = len(cw & ww) / len(cw)
                if o > ocena:
                    best, ocena = c, o
            if best and ocena > 0.5:
                linie[i] = f"{k}: {best}"
                pop += 1
                continue
            poz_w_nagl = pozycja and re.search(r"(?m)^\s*" + re.escape(pozycja) + r"\s*$",
                                               tresc[:400])
            if len(kand) == 1 and poz_w_nagl and ocena < 0.2:
                linie[i] = f"{k}: {kand[0]}"
                pop += 1
                continue
        nier.append(k)
    return "\n".join(linie), pop, nier


def przetworz(zad):
    wzgl, wykonaj = zad
    sc = os.path.join(BIB, wzgl)
    wynik = {"wzgl": wzgl, "zmiany": [], "pominiete": [], "manifest": None}
    try:
        with open(sc, encoding="utf-8") as h:
            t = h.read()
    except (OSError, UnicodeError) as e:
        wynik["pominiete"].append(("blad-odczytu", str(e)))
        return wynik
    nowy = t
    galaz = wzgl.split("/")[1]
    m = W_NAZWA.match(os.path.basename(wzgl))
    # 1. metryczka powielona
    if galaz in ("dzienniki-urzedowe-ministrow", "dzienniki-urzedowe-urzedow-centralnych"):
        cz = nowy.split(ZN, 2)
        if len(cz) == 3 and cz[1].startswith(("ELI:", "Oznaczenie:")) and "DanacoLex:" in cz[1]:
            a = dict(l.split(": ", 1) for l in cz[0].split("\n") if ": " in l)
            b_linie = [l for l in cz[1].split("\n") if l]
            b = dict(l.split(": ", 1) for l in b_linie if ": " in l)
            sprzeczne = [k for k in a if k in b and a[k] != b[k]]
            if sprzeczne or not all(": " in l for l in b_linie) or set(a) - set(b) - {"Oznaczenie"}:
                wynik["pominiete"].append(("metryczka-powielona-sprzeczna", ",".join(sprzeczne)))
            elif "Oznaczenie" not in a and not m:
                wynik["pominiete"].append(("metryczka-powielona-bez-pozycji", ""))
            else:
                meta = dict(b)
                meta.update(a)
                if "Tytuł" in meta:
                    meta["Tytuł"] = W_BIP.sub("", meta["Tytuł"]).strip()
                kol = [k for k in (l.split(": ", 1)[0] for l in b_linie)]
                if "Oznaczenie" not in meta:
                    pub = wzgl.split("/")[2]
                    meta["Oznaczenie"] = WZORY.get(pub, WZOR_DOMYSLNY).format(R=m.group(1), P=m.group(2))
                kol = ["Oznaczenie"] + [k for k in kol if k != "Oznaczenie"]
                nowy = "\n".join(f"{k}: {meta[k]}" for k in kol) + ZN + cz[2]
                wynik["zmiany"].append("metryczka-powielona")
    # 2. dolar zamiast paragrafu
    p = nowy.find(ZN)
    if p >= 0:
        tr, n = napraw_dolary(nowy[p + len(ZN):])
        if n:
            nowy = nowy[:p + len(ZN)] + tr
            wynik["zmiany"].append(f"dolar-zamiast-paragrafu:{n}")
    # 3. zepsute polskie litery w metryczce
    p = nowy.find(ZN)
    if p >= 0 and set(nowy[:p]) & ZEPSUTE:
        if galaz == "dziennik-urzedowy-unii-europejskiej":
            wynik["pominiete"].append(("zepsute-litery-ue-znaki-obce-prawowite", ""))
        else:
            gl, pop, nier = napraw_metryczke(nowy[:p], nowy[p + len(ZN):], m.group(2) if m else "")
            if pop:
                nowy = gl + nowy[p:]
                wynik["zmiany"].append(f"metryczka-zepsute-polskie-litery:{pop}")
            for k in nier:
                wynik["pominiete"].append(("zepsute-litery-nierozstrzygniete", k))
    if nowy == t or not wykonaj:
        return wynik
    cel = os.path.join(ZDJETE, wzgl)
    if os.path.exists(cel):
        wynik["pominiete"].append(("juz-w-zdjetych", ""))
        wynik["zmiany"] = []
        return wynik
    os.makedirs(os.path.dirname(cel), exist_ok=True)
    shutil.copy2(sc, cel)
    tmp = os.path.join(TMP, wzgl.replace("/", "__"))
    with open(tmp, "w", encoding="utf-8") as h:
        h.write(nowy)
    os.replace(tmp, sc)
    wynik["manifest"] = "\t".join(["zmiana", wzgl, cel, sc, "+".join(wynik["zmiany"])])
    return wynik


def kandydaci():
    zb = set()
    with open(WADY, encoding="utf-8") as h:
        for l in h:
            c = l.rstrip("\n").split("\t")
            if len(c) >= 2 and c[0].startswith("akty/") and c[1] in (
                    "dolar-zamiast-paragrafu", "metryczka-zepsute-polskie-litery"):
                zb.add(c[0])
    for g in ("dzienniki-urzedowe-ministrow", "dzienniki-urzedowe-urzedow-centralnych"):
        for dp, _, fn in os.walk(os.path.join(AKTY, g)):
            for f in fn:
                if f.endswith(".txt"):
                    zb.add(os.path.relpath(os.path.join(dp, f), BIB))
    return sorted(z for z in zb if os.path.isfile(os.path.join(BIB, z)))


def main():
    wykonaj = "--wykonaj" in sys.argv
    os.makedirs(TMP, exist_ok=True)
    os.makedirs(ZDJETE, exist_ok=True)
    lista = kandydaci()
    liczby, pomin = collections.Counter(), collections.Counter()
    przyklady = collections.defaultdict(list)
    manifest = []
    with Pool(12) as pool:
        for w in pool.imap_unordered(przetworz, [(z, wykonaj) for z in lista], chunksize=64):
            for z in w["zmiany"]:
                liczby[z.split(":")[0]] += 1
            if w["zmiany"]:
                liczby["pliki-zmienione"] += 1
            for k, o in w["pominiete"]:
                pomin[k] += 1
                if len(przyklady[k]) < 5:
                    przyklady[k].append(w["wzgl"] + (" " + o if o else ""))
            if w["manifest"]:
                manifest.append(w["manifest"])
    if wykonaj:
        with open(os.path.join(ZDJETE, "MANIFEST.tsv"), "w", encoding="utf-8") as h:
            h.write("rodzaj_ruchu\tsciezka_wzgledna\tsciezka_w_zdjetych\tplik_docelowy_albo_zachowany\tpowod\n")
            h.write("\n".join(sorted(manifest)) + ("\n" if manifest else ""))
    print(json.dumps({"tryb": "wykonanie" if wykonaj else "na-sucho", "kandydaci": len(lista),
                      "liczby": liczby, "pominiete": pomin, "przyklady": przyklady,
                      "manifest": len(manifest)}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    if "--petla-3" in sys.argv:
        from n142_petla3 import main3
        main3()
    elif "--petla-2" in sys.argv:
        from n142_petla2 import dokoncz, dolary_przywroc, main2
        if "--dolary-przywroc" in sys.argv:
            dolary_przywroc()
        elif "--dokoncz" in sys.argv:
            dokoncz()
        else:
            main2()
    else:
        main()
