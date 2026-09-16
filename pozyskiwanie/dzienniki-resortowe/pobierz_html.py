#!/usr/bin/env python3
"""Pobranie aktów z dzienników resortowych, które mają wyłącznie stronę HTML.

Te publikatory nie stoją ani na Legislatorze, ani na rejestrze gov.pl — wykaz
aktów jest zwykłą tabelą na stronie rocznika, a treść leży w załączniku PDF.
Obsługiwane są trzy kształty stron (kolumna `ksztalt` w rejestrze):

  wordpress — witryna WordPressa z wtyczką download-attachments; roczniki są
              osobnymi stronami, a wiersz tabeli niesie opis aktu i odsyłacz
              `download.php?id=`,
  media     — witryna na Umbraco (MFiPR, MIiR): rocznik pod `/<rok>/` albo
              `/rok-<rok>/`, tabela z odsyłaczem do pliku w `/media/`,
  mkidn     — moduł `dziennik_urzedowy` na BIP-ie MKiDN: tabela `du` z kolumną
              pozycji i odsyłaczem `dlc.php?file=`; roczniki sprzed 2012 mają
              starszy moduł `download_gallery`, gdzie akty stoją listą w obrębie
              zeszytu i wydawca nie podaje przy nich pozycji — numerujemy je
              wtedy kolejnością w roczniku, a zeszyt zapisujemy w wykazie,
  govpl     — strona portalu gov.pl bez rejestru: tabela aktów wpisana ręcznie
              w treść, załącznik pod `/attachment/<uuid>`.

Pozycję bierzemy z nagłówka PDF („Poz. N"), bo tylko ona jest adresem nadanym
przez wydawcę; numer wiersza tabeli służy wyłącznie jako zapas. PDF jest plikiem
roboczym — po wyciągnięciu tekstu znika.

Użycie:
    pobierz_html.py --rozpoznanie            # tylko wykaz roczników i liczby
    pobierz_html.py --publikatory mrit,ndap  # pobranie wybranych
"""

from __future__ import annotations

import argparse
import html
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from pobierz import GALEZIE, PROG_ZNAKOW, WYKAZY, pobierz, sciezka_aktu  # noqa: E402

REJESTR = Path(__file__).resolve().parent / "publikatory_html.tsv"
DZIENNIK = Path(__file__).resolve().parents[2] / "dzienniki" / "dzienniki-resortowe-html.log"
PORTAL = "https://www.gov.pl"
LIMIT_CZASU_PDF = 300
WATKI = 12
NAJSTARSZY_ROK = 1999


def czytaj_rejestr() -> list[dict]:
    publikatory = []
    for wiersz in REJESTR.read_text(encoding="utf-8").splitlines():
        if not wiersz.strip() or wiersz.startswith("#"):
            continue
        grupa, skrot, katalog, ksztalt, adres, nazwa = wiersz.split("\t")
        publikatory.append(
            {
                "grupa": grupa,
                "skrot": skrot,
                "katalog": katalog,
                "ksztalt": ksztalt,
                "adres": adres,
                "nazwa": nazwa,
            }
        )
    return publikatory


TUNEL = os.environ.get("DANACO_SOCKS", "")
PROBY_TUNELU = 3


def pobierz_zasob(adres: str) -> bytes:
    """Część witryn resortowych odcina nasz adres po kilkudziesięciu pobraniach.
    Ustawienie DANACO_SOCKS=127.0.0.1:18082 przepuszcza wtedy ruch tunelem na
    VPS-ie (ssh -i ~/.ssh/id_ed25519_vps -N -D 18082 danaco-data)."""
    if not TUNEL:
        return pobierz(adres)
    # -g wyłącza rozwijanie nawiasów w adresie; bez tego curl odrzuca adresy
    # archiwum z zapytaniem w rodzaju `?queries[search]=`.
    polecenie = ["curl", "-skg", "-m", "180", "-L", "--socks5-hostname", TUNEL, adres]
    for proba in range(PROBY_TUNELU):
        wynik = subprocess.run(polecenie, capture_output=True, check=False)
        if wynik.returncode == 0 and wynik.stdout:
            return wynik.stdout
        time.sleep(3 * (proba + 1))
    raise RuntimeError(f"nieudane pobranie tunelem {adres}")


def strona(adres: str) -> str:
    return pobierz_zasob(adres).decode("utf-8", errors="replace")


def bez_znacznikow(fragment: str) -> str:
    tekst = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", fragment)
    tekst = re.sub(r"(?i)<br\s*/?>", " ", tekst)
    tekst = re.sub(r"<[^>]*>", " ", tekst)
    return re.sub(r"\s+", " ", html.unescape(tekst)).strip()


def komorki(wiersz: str) -> list[str]:
    return re.findall(r"(?is)<t[dh][^>]*>(.*?)</t[dh]>", wiersz)


def wiersze_tabel(tresc: str) -> list[str]:
    return re.findall(r"(?is)<tr[^>]*>(.*?)</tr>", tresc)


# ---------------------------------------------------------------- roczniki


def roczniki_wordpress(adres: str) -> dict[int, str]:
    """Menu witryny wskazuje rocznik etykietą odsyłacza — najstarszy bywa
    stroną główną, więc rok czytamy z etykiety, nie ze ścieżki."""
    tresc = strona(adres)
    znalezione: dict[int, str] = {}
    for cel, etykieta in re.findall(r'(?is)<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', tresc):
        rok = re.fullmatch(r"\s*(\d{4})\s*", bez_znacznikow(etykieta))
        if rok and NAJSTARSZY_ROK <= int(rok.group(1)) <= 2030:
            znalezione.setdefault(int(rok.group(1)), cel)
    return znalezione


def roczniki_media(adres: str) -> dict[int, str]:
    """Rocznik jest osobną ścieżką: `/2024/` albo `/rok-2018/`."""
    tresc = strona(adres)
    podstawa = adres.rstrip("/")
    znalezione: dict[int, str] = {}
    for cel in re.findall(r'href="(/(?:rok-)?(?:19|20)\d{2}/)"', tresc):
        rok = int(re.search(r"(?:19|20)\d{2}", cel).group())
        znalezione[rok] = podstawa + cel
    return znalezione


def pozycje_media(adres: str) -> list[dict]:
    zebrane = []
    podstawa = re.match(r"https?://[^/]+", adres).group()
    for wiersz in wiersze_tabel(strona(adres)):
        odsylacz = re.search(r'href="(/media/[^"]+\.pdf)"', wiersz, re.IGNORECASE)
        if not odsylacz:
            continue
        pola = [bez_znacznikow(k) for k in komorki(wiersz)]
        numer = re.match(r"\s*(\d+)", pola[0]) if pola else None
        zebrane.append(
            {
                "plik": podstawa + html.unescape(odsylacz.group(1)),
                "poz_ze_strony": int(numer.group(1)) if numer else None,
                "tytul": max(pola[1:], key=len) if len(pola) > 1 else "",
                "ogloszenie": next((p for p in pola if re.fullmatch(r"\d{4}-\d\d-\d\d", p)), ""),
            }
        )
    return zebrane


def roczniki_mkidn(adres: str) -> dict[int, str]:
    tresc = strona(adres)
    seria = adres.rsplit(".php", 1)[0].rsplit("/", 1)[-1]
    znalezione: dict[int, str] = {}
    for cel in re.findall(r'href="(https://bip\.mkidn\.gov\.pl/pages/[^"]+?\.php)"', tresc):
        trafienie = re.search(rf"/{re.escape(seria)}/dziennik-urzedowy-(\d{{4}})\.php$", cel)
        if trafienie:
            znalezione[int(trafienie.group(1))] = cel
    return znalezione


def roczniki_govpl(adres: str) -> dict[int, str]:
    """Roczniki bywają podstronami działu, ale bywa też, że cały wykaz stoi na
    jednej stronie — wtedy zostaje ona sama i rok bierzemy z wiersza tabeli."""
    tresc = strona(adres)
    dzial = re.match(r"https://www\.gov\.pl(/web/[^/]+)/", adres)
    znalezione: dict[int, str] = {}
    if dzial:
        wzor = rf'href="({re.escape(dzial.group(1))}/[^"]*dziennik[^"]*?(\d{{4}})[^"/]*)"'
        for cel, rok in re.findall(wzor, tresc):
            if NAJSTARSZY_ROK <= int(rok) <= 2030:
                znalezione.setdefault(int(rok), PORTAL + cel)
    return znalezione or {0: adres}


# ---------------------------------------------------------------- pozycje


def pozycje_wordpress(adres: str) -> list[dict]:
    return pozycje_wordpress_z_tresci(strona(adres))


def pozycje_wordpress_z_tresci(tresc: str) -> list[dict]:
    zebrane = []
    for wiersz in wiersze_tabel(tresc):
        odsylacz = re.search(r'href="([^"]*download\.php\?id=\d+)"', wiersz)
        if not odsylacz:
            continue
        opis = re.search(r'(?is)<span class="attachment-description">(.*?)</span>', wiersz)
        data = re.search(r'(?is)<td class="attachment-date"[^>]*>(.*?)</td>', wiersz)
        zebrane.append(
            {
                "plik": html.unescape(odsylacz.group(1)),
                "tytul": bez_znacznikow(opis.group(1)) if opis else "",
                "ogloszenie": bez_znacznikow(data.group(1)) if data else "",
            }
        )
    return zebrane


def pozycje_mkidn(adres: str) -> list[dict]:
    tresc = strona(adres)
    # Rocznik 2012 jest przejściowy: tabela z pozycjami już jest, ale pliki wiszą
    # jeszcze pod starszym modułem. Rozstrzyga tabela, nie nazwa modułu.
    if 'class="du"' not in tresc:
        return pozycje_mkidn_zeszyty(tresc)
    zebrane = []
    for wiersz in wiersze_tabel(tresc):
        odsylacz = re.search(r'href="([^"]*dlc\.php\?(?:file|id)=[^"]+)"', wiersz)
        if not odsylacz:
            continue
        pola = [bez_znacznikow(k) for k in komorki(wiersz)]
        numer = re.match(r"\d+", pola[0]) if pola else None
        tytul = pola[1] if len(pola) > 1 else ""
        zebrane.append(
            {
                "plik": html.unescape(odsylacz.group(1)),
                "poz_ze_strony": int(numer.group()) if numer else None,
                "tytul": re.sub(r"\s*Data aktualizacji:.*$", "", tytul).strip(),
                "ogloszenie": pola[2] if len(pola) > 2 else "",
            }
        )
    return zebrane


def pozycje_mkidn_zeszyty(tresc: str) -> list[dict]:
    """Starszy moduł BIP-u: akty stoją listą pod nagłówkiem zeszytu."""
    zebrane: list[dict] = []
    zeszyt = ""
    wzor = r'(?is)<h2[^>]*>(.*?)</h2>|<li class="list-group-item">(.*?)</li>'
    for naglowek, element in re.findall(wzor, tresc):
        if naglowek:
            zeszyt = bez_znacznikow(naglowek)
            continue
        odsylacz = re.search(r'href="([^"]*dlc\.php\?id=[^"]+)"', element)
        if not odsylacz:
            continue
        opis = re.search(r"(?is)<p>(.*?)</p>", element)
        data = re.search(r"Data dodania\s*([\d.]+)", bez_znacznikow(element))
        zebrane.append(
            {
                "plik": html.unescape(odsylacz.group(1)),
                "poz_ze_strony": None,
                "bez_pozycji_wydawcy": True,
                "tytul": f"{zeszyt}: {bez_znacznikow(opis.group(1))}" if opis else zeszyt,
                "ogloszenie": data.group(1) if data else "",
            }
        )
    return zebrane


def pozycje_govpl(adres: str) -> list[dict]:
    """Wiersz tabeli aktu ma odsyłacz do załącznika; pierwsza komórka niesie
    numer pozycji (albo liczbę porządkową), reszta tytuł i datę ogłoszenia.
    Część działów nie ma tabeli — akty wiszą wtedy listą załączników."""
    tresc = strona(adres)
    zebrane = []
    for wiersz in wiersze_tabel(tresc):
        odsylacz = re.search(r'href="(?:https://www\.gov\.pl)?(/attachment/[0-9a-f-]+)"', wiersz)
        if not odsylacz:
            continue
        # Komórka z odsyłaczem niesie samą etykietę („PDF", „Tekst zarządzenia") —
        # tytułu w niej nie ma, więc do opisu nie wchodzi.
        pola = [bez_znacznikow(k) for k in komorki(wiersz) if "/attachment/" not in k]
        numer = re.match(r"\s*(\d+)", pola[0]) if pola else None
        opis = " ".join(p for p in pola[1:] if p and not re.fullmatch(r"[\d.\-/ r]*", p))
        data = next((p for p in pola if re.search(r"\d{4}", p) and len(p) < 40), "")
        zebrane.append(
            {
                "plik": PORTAL + odsylacz.group(1),
                "poz_ze_strony": int(numer.group(1)) if numer else None,
                "tytul": opis,
                "ogloszenie": data,
            }
        )
    return zebrane or pozycje_govpl_zalaczniki(tresc)


def pozycje_govpl_zalaczniki(tresc: str) -> list[dict]:
    """Lista „Materiały": każdy akt to osobny odsyłacz do pliku, bez tabeli."""
    wzor = r'(?is)<a class="file-download"[^>]+href="(/attachment/[0-9a-f-]+)"[^>]*>(.*?)</a>'
    zebrane = []
    for cel, opis in re.findall(wzor, tresc):
        tytul = bez_znacznikow(
            re.sub(r"(?is)<span class=\"(?:extension|details)\">.*?</span>", " ", opis)
        )
        zebrane.append(
            {
                "plik": PORTAL + cel,
                "poz_ze_strony": None,
                "tytul": tytul,
                "ogloszenie": "",
            }
        )
    return zebrane


KSZTALTY = {
    "wordpress": (roczniki_wordpress, pozycje_wordpress),
    "media": (roczniki_media, pozycje_media),
    "mkidn": (roczniki_mkidn, pozycje_mkidn),
    "govpl": (roczniki_govpl, pozycje_govpl),
}


# ---------------------------------------------------------------- treść


def tekst_z_pdf(surowy: bytes) -> str:
    with tempfile.TemporaryDirectory() as katalog:
        plik = Path(katalog) / "akt.pdf"
        plik.write_bytes(surowy)
        wynik = subprocess.run(
            ["pdftotext", "-layout", str(plik), "-"],
            capture_output=True,
            check=False,
            timeout=LIMIT_CZASU_PDF,
        )
    return wynik.stdout.decode("utf-8", errors="replace").strip()


def adres_z_tekstu(tekst: str) -> tuple[int | None, int | None]:
    """Rok i pozycja z nagłówka ogłoszenia — adres publikacyjny wydawcy."""
    naglowek = tekst[:3000]
    poz = re.search(r"(?im)^\s*Poz\.\s*(\d{1,4})\b", naglowek) or re.search(
        r"Poz\.\s*(\d{1,4})\b", naglowek
    )
    rok = re.search(r"Warszawa,\s*dnia\s+\d{1,2}\s+\S+\s+(\d{4})\s*r", naglowek)
    return (int(rok.group(1)) if rok else None, int(poz.group(1)) if poz else None)


def jeden_akt(
    galaz: str, katalog: str, skrot: str, rok_strony: int, kolejny: int, wpis: dict
) -> tuple[str, dict]:
    tekst = tekst_z_pdf(pobierz_zasob(wpis["plik"]))
    if len(tekst) < PROG_ZNAKOW:
        return "pusty", {}
    rok_pdf, poz_pdf = adres_z_tekstu(tekst)
    rok = rok_strony or rok_pdf or rok_z_wpisu(wpis)
    if not rok:
        return "bez_roku", {}
    # Na stronie rocznika pozycję podaje sam wydawca; tam, gdzie rocznika nie ma
    # (jedna strona na wszystkie lata), zostaje nagłówek PDF-u.
    if wpis.get("bez_pozycji_wydawcy"):
        # Zeszyty sprzed 2012 r. nie mają pozycji, a „Poz." w treści bywa
        # odwołaniem do innego dziennika — numerujemy kolejnością w roczniku.
        poz = kolejny
    else:
        poz = (wpis.get("poz_ze_strony") if rok_strony else None) or poz_pdf
        poz = poz or wpis.get("poz_ze_strony") or kolejny
    cel = sciezka_aktu(galaz, katalog, skrot, rok, str(poz))
    metryka = {**wpis, "rok": rok, "poz": poz}
    if cel.exists() and cel.stat().st_size > PROG_ZNAKOW:
        return "byl", metryka
    cel.parent.mkdir(parents=True, exist_ok=True)
    cel.write_text(tekst + "\n", encoding="utf-8")
    return "nowy", metryka


def bez_powtorzen(pozycje: list[dict]) -> list[dict]:
    """Ta sama pozycja bywa w tabeli kilka razy — raz tekst aktu, raz załącznik.
    Zostaje pierwszy odsyłacz, bo pod nim wydawca kładzie ogłoszony tekst."""
    widziane: set[int] = set()
    zebrane = []
    for wpis in pozycje:
        numer = wpis.get("poz_ze_strony")
        if numer is not None and numer in widziane:
            continue
        if numer is not None:
            widziane.add(numer)
        zebrane.append(wpis)
    return zebrane


def rok_z_wpisu(wpis: dict) -> int | None:
    trafienie = re.search(r"(19|20)\d{2}", f"{wpis.get('ogloszenie', '')} {wpis.get('tytul', '')}")
    return int(trafienie.group()) if trafienie else None


def zapisz_wykaz(katalog: str, rok: int, metryki: list[dict]) -> None:
    cel = WYKAZY / katalog / f"{rok}.tsv"
    cel.parent.mkdir(parents=True, exist_ok=True)
    wiersze = ["eli\trok\tpoz\ttyp\tstatus\tadres_publikacyjny\togloszenie\ttytul"]
    for metryka in sorted(metryki, key=lambda m: m["poz"]):
        pola = (
            "",
            str(rok),
            str(metryka["poz"]),
            typ_aktu(metryka.get("tytul", "")),
            "",
            f"Dz. Urz. z {rok} r. poz. {metryka['poz']}",
            metryka.get("ogloszenie", ""),
            metryka.get("tytul", ""),
        )
        wiersze.append("\t".join(p.replace("\t", " ").replace("\n", " ") for p in pola))
    cel.write_text("\n".join(wiersze) + "\n", encoding="utf-8")


def typ_aktu(tytul: str) -> str:
    for nazwa in (
        "Zarządzenie",
        "Obwieszczenie",
        "Komunikat",
        "Decyzja",
        "Porozumienie",
        "Umowa",
    ):
        if tytul.lower().startswith(nazwa.lower()):
            return nazwa
    return ""


# ---------------------------------------------------------------- bieg


def bieg(
    wybrane: set[str] | None,
    tylko_rozpoznanie: bool,
    watki: int = WATKI,
    lata: tuple[int, int] = (0, 9999),
) -> None:
    DZIENNIK.parent.mkdir(parents=True, exist_ok=True)
    dziennik = DZIENNIK.open("a", encoding="utf-8")

    def zapisz(tekst: str) -> None:
        stempel = time.strftime("%Y-%m-%dT%H:%M:%S")
        print(f"{stempel} {tekst}", flush=True)
        dziennik.write(f"{stempel} {tekst}\n")
        dziennik.flush()

    for publikator in czytaj_rejestr():
        skrot = publikator["skrot"]
        if wybrane and skrot not in wybrane:
            continue
        galaz, katalog = GALEZIE[publikator["grupa"]], publikator["katalog"]
        czytaj_roczniki, czytaj_pozycje = KSZTALTY[publikator["ksztalt"]]
        try:
            roczniki = czytaj_roczniki(publikator["adres"])
        except Exception as blad:
            zapisz(f"{skrot} BLAD wykazu roczników: {blad}")
            continue
        zapisz(f"{skrot} roczniki: {sorted(r for r in roczniki if r)}")

        for rok in sorted(roczniki):
            if rok and not lata[0] <= rok <= lata[1]:
                continue
            try:
                pozycje = czytaj_pozycje(roczniki[rok])
            except Exception as blad:
                zapisz(f"{skrot} {rok} BLAD strony rocznika: {blad}")
                continue
            pozycje = bez_powtorzen(pozycje)
            zapisz(f"{skrot} {rok or 'wszystkie lata'} deklarowane={len(pozycje)}")
            if tylko_rozpoznanie:
                continue
            licznik = {"nowy": 0, "byl": 0, "pusty": 0, "bez_roku": 0, "blad": 0}
            metryki: list[dict] = []
            with ThreadPoolExecutor(max_workers=watki) as pula:
                zlecenia = [
                    pula.submit(jeden_akt, galaz, katalog, skrot, rok, numer, wpis)
                    for numer, wpis in enumerate(pozycje, start=1)
                ]
                for zlecenie in as_completed(zlecenia):
                    try:
                        stan, metryka = zlecenie.result()
                    except Exception:
                        licznik["blad"] += 1
                        continue
                    licznik[stan] += 1
                    if metryka:
                        metryki.append(metryka)
            for rocznik in sorted({m["rok"] for m in metryki}):
                zapisz_wykaz(katalog, rocznik, [m for m in metryki if m["rok"] == rocznik])
            zapisz(
                f"{skrot} {rok or 'wszystkie lata'} nowe={licznik['nowy']} byly={licznik['byl']} "
                f"puste={licznik['pusty']} bez_roku={licznik['bez_roku']} bledy={licznik['blad']}"
            )
    dziennik.close()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publikatory", help="skróty po przecinku, np. mrit,ndap")
    parser.add_argument("--rozpoznanie", action="store_true", help="tylko policz pozycje")
    parser.add_argument(
        "--watki", type=int, default=WATKI, help="jednoczesne pobrania; część serwisów dławi ruch"
    )
    parser.add_argument("--od-roku", type=int, default=0)
    parser.add_argument("--do-roku", type=int, default=9999)
    args = parser.parse_args()
    wybrane = {s.strip().lower() for s in args.publikatory.split(",")} if args.publikatory else None
    bieg(wybrane, args.rozpoznanie, args.watki, (args.od_roku, args.do_roku))
    return 0


if __name__ == "__main__":
    sys.exit(main())
