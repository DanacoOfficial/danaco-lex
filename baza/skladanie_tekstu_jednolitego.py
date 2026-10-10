"""Sklada tekst jednolity aktu z brzmien obowiazujacych na dzien biegu.

Zrodlo: akty.jednostka (poziom najwyzszy, nlevel(sciezka)=2) + akty.brzmienie.
Tekst jednostki najwyzszego poziomu zawiera juz tresc jednostek podrzednych,
wiec skladane sa wylacznie jednostki najwyzszego poziomu - inaczej powstalyby
powtorzenia.

NIE uzywac do budowy skladu zrodlowego: bieg 66 zostal wycofany, a stan aktualny aktu
bierzemy z ostatniego ogloszonego tekstu jednolitego. Narzedzie sluzy wylacznie do
doraznego wgladu w brzmienie na dany dzien i nie zapisuje niczego pod metryka wydania.
"""

import datetime
import json
import multiprocessing as mp
import os
import re
import sys
from pathlib import Path

import psycopg

PROJEKT = Path("/danaco-server/danaco-projects/danaco-lex")
SKLAD = PROJEKT / "zrodla_biblioteka/akty"
ZASTAPIONE = SKLAD / "_zastapione-ogloszony"
DSN = "dbname=lex user=lex_budowa host=127.0.0.1 port=5432"
DZIS = datetime.date.today()
PROCESOW = 8

WZOR_NUMERU = re.compile(r"^(\d+)([a-zA-Z]*)$")


def klucz_porzadku(numer_kanon: str):
    """Porzadek redakcyjny: 1, 1a, 2, 10 - nie leksykalny 1, 10, 1a, 2."""
    dopasowanie = WZOR_NUMERU.match(numer_kanon)
    if dopasowanie:
        return (0, int(dopasowanie.group(1)), dopasowanie.group(2))
    return (1, 0, numer_kanon)


def sciezka_pliku(publikator: str, rok: int, pozycja: int) -> Path:
    return SKLAD / publikator / str(rok) / f"{publikator}_{rok}_{pozycja}.txt"


def metryka(akt: dict, jednostek: int) -> str:
    wiersze = [
        "=" * 78,
        akt["tytul"].strip(),
        "=" * 78,
        "",
        f"Oznaczenie publikacyjne (ELI): {akt['eli']}",
    ]
    if akt.get("adres_publikacyjny"):
        wiersze.append(f"Adres publikacyjny:            {akt['adres_publikacyjny']}")
    wiersze += [
        f"Stan prawny na dzien:          {DZIS.isoformat()}",
        f"Jednostek redakcyjnych:        {jednostek}",
        "",
        "UWAGA. To nie jest urzedowy tekst jednolity.",
        "",
        "=" * 78,
        "",
    ]
    return "\n".join(wiersze)


def sprawdz(jednostki: list) -> list:
    """Zwraca liste usterek dyskwalifikujacych akt."""
    usterki = []
    if not jednostki:
        return ["brak-jednostek"]
    brak = [j["numer_kanon"] for j in jednostki if j["tekst"] is None]
    if brak:
        usterki.append(f"brak-brzmienia-na-dzis:{len(brak)}")
    numery = [j["numer_kanon"] for j in jednostki]
    if len(numery) != len(set(numery)):
        usterki.append("powtorzone-numery")
    calkowite = sorted({int(m.group(1)) for n in numery if (m := WZOR_NUMERU.match(n))})
    # Numery scalonych zakresow ("Art. 101-104" zapisany jako 101104) oraz
    # artykuly z utraconym indeksem gornym ("art. 305^1" zapisany jako 3051)
    # zawyzaja gorna granice o rzedy wielkosci. Odrzucane sa przed liczeniem dziur.
    if calkowite:
        p95 = calkowite[min(len(calkowite) - 1, int(0.95 * len(calkowite)))]
        prog = max(50, 2 * p95)
        calkowite = [n for n in calkowite if n <= prog]
    if calkowite:
        oczekiwane = set(range(calkowite[0], calkowite[-1] + 1))
        dziury = sorted(oczekiwane - set(calkowite))
        if dziury:
            usterki.append(f"dziury-w-numeracji:{len(dziury)}:{dziury[:10]}")
    return usterki


def zloz(akt: dict, jednostki: list) -> str:
    czesci = [metryka(akt, len(jednostki))]
    for j in jednostki:
        tekst = (j["tekst"] or "").strip()
        etykieta = (j["oznaczenie"] or "").split(" DU/")[0].split(" MP/")[0].strip()
        if etykieta and not tekst.lower().startswith(etykieta.lower()):
            # Brzmienie bywa zapisane bez wlasnego oznaczenia - bez niego czytelnik
            # nie wie, ktory to przepis.
            tekst = f"{etykieta[0].upper() + etykieta[1:]}\n{tekst}"
        if j["uchylony"] and "uchylon" not in tekst.lower():
            tekst = f"{tekst}\n[jednostka oznaczona w bazie jako uchylona]"
        czesci.append(tekst)
    return "\n\n".join(czesci).rstrip() + "\n"


def zapisz_plik(akt: dict, tresc: str) -> str:
    """Zapis addytywny: dotychczasowy plik trafia do _zastapione-ogloszony."""
    cel = sciezka_pliku(akt["publikator"], akt["rok"], akt["pozycja"])
    cel.parent.mkdir(parents=True, exist_ok=True)
    stan = "nowy"
    # Znacznik wlasnego pliku: zdanie zastrzezenia z metryki. Dziala takze na
    # plikach z poprzedniego brzmienia naglowka.
    if cel.exists() and "jest urzedowy tekst jednolity" in cel.read_text(
        encoding="utf-8", errors="replace"
    )[:2000]:
        stan = "nadpisany-wlasny"
    elif cel.exists():
        wzgledna = cel.relative_to(SKLAD)
        kopia = ZASTAPIONE / wzgledna
        kopia.parent.mkdir(parents=True, exist_ok=True)
        if kopia.exists():
            kopia = kopia.with_suffix(f".{os.getpid()}.txt")
        os.replace(cel, kopia)
        stan = "zastapiony"
    tymczasowy = cel.with_suffix(f".{os.getpid()}.tmp")
    tymczasowy.write_text(tresc, encoding="utf-8")
    os.replace(tymczasowy, cel)
    return stan


def partia(argumenty):
    numer_procesu, bieg_id, akt_idy = argumenty
    wynik = {"zlozone": 0, "zastapione": 0, "odrzucone": 0}
    do_przegladu = []
    manifest = []
    with psycopg.connect(DSN) as polaczenie:
        polaczenie.execute("SET synchronous_commit = off")
        for akt_id in akt_idy:
            akt = polaczenie.execute(
                "SELECT id, eli, tytul, adres_publikacyjny, publikator, rok, pozycja"
                " FROM akty.akt WHERE id = %s",
                (akt_id,),
            ).fetchone()
            akt = dict(
                zip(
                    ["id", "eli", "tytul", "adres_publikacyjny", "publikator", "rok", "pozycja"],
                    akt,
                )
            )
            wiersze = polaczenie.execute(
                "SELECT j.numer_kanon, j.uchylony, b.tekst, j.oznaczenie"
                " FROM akty.jednostka j"
                " LEFT JOIN akty.brzmienie b"
                "   ON b.jednostka_id = j.id AND b.obowiazuje @> %s"
                " WHERE j.akt_id = %s AND nlevel(j.sciezka) = 2",
                (DZIS, akt_id),
            ).fetchall()
            jednostki = [
                {"numer_kanon": w[0], "uchylony": w[1], "tekst": w[2], "oznaczenie": w[3]}
                for w in wiersze
            ]
            jednostki.sort(key=lambda j: klucz_porzadku(j["numer_kanon"]))
            usterki = sprawdz(jednostki)
            if usterki:
                wynik["odrzucone"] += 1
                do_przegladu.append((akt["eli"], ";".join(usterki)))
                continue
            tresc = zloz(akt, jednostki)
            stan = zapisz_plik(akt, tresc)
            sciezka = str(sciezka_pliku(akt["publikator"], akt["rok"], akt["pozycja"]))
            polaczenie.execute(
                "INSERT INTO akty.akt_tekst_zlozony"
                " (akt_id, postac, zlozyl, sposob_wydobycia, stan_na, tekst,"
                "  zrodlo_plik,"
                "  odpowiada_stanowi_biezacemu, powod_oceny, bieg_id)"
                " VALUES (%s,'tekst ujednolicony (sklad Danaco LEX)','Danaco LEX',"
                "         'zlozenie z brzmien w bazie',%s,%s,%s,true,%s,%s)"
                " ON CONFLICT (akt_id, postac) DO UPDATE SET"
                "  stan_na=EXCLUDED.stan_na, tekst=EXCLUDED.tekst,"
                "  zrodlo_plik=EXCLUDED.zrodlo_plik, powod_oceny=EXCLUDED.powod_oceny,"
                "  bieg_id=EXCLUDED.bieg_id",
                (
                    akt_id,
                    DZIS,
                    tresc,
                    sciezka,
                    f"zlozony z {len(jednostki)} brzmien obowiazujacych na {DZIS}",
                    bieg_id,
                ),
            )
            manifest.append((akt["eli"], sciezka, stan))
            wynik["zlozone"] += 1
            if stan == "zastapiony":
                wynik["zastapione"] += 1
            if wynik["zlozone"] % 200 == 0:
                polaczenie.commit()
        polaczenie.commit()
    katalog = Path(sys.argv[2])
    with (katalog / f"manifest-{numer_procesu}.tsv").open("w", encoding="utf-8") as f:
        for eli, sciezka, stan in manifest:
            f.write(f"{eli}\t{sciezka}\t{stan}\n")
    with (katalog / f"przeglad-{numer_procesu}.tsv").open("w", encoding="utf-8") as f:
        for eli, powod in do_przegladu:
            f.write(f"{eli}\t{powod}\n")
    return wynik


def main():
    bieg_id = int(sys.argv[1])
    with psycopg.connect(DSN) as polaczenie:
        akt_idy = [
            w[0]
            for w in polaczenie.execute(
                "SELECT DISTINCT akt_id FROM akty.jednostka ORDER BY akt_id"
            ).fetchall()
        ]
    if len(sys.argv) > 3:
        wybor = Path(sys.argv[3])
        if wybor.exists():
            elie = set(wybor.read_text(encoding="utf-8").split())
            with psycopg.connect(DSN) as polaczenie:
                dozwolone = {
                    w[0]
                    for w in polaczenie.execute(
                        "SELECT id FROM akty.akt WHERE eli = ANY(%s)", (list(elie),)
                    ).fetchall()
                }
            akt_idy = [a for a in akt_idy if a in dozwolone]
        else:
            akt_idy = akt_idy[: int(sys.argv[3])]
    porcje = [(i, bieg_id, akt_idy[i::PROCESOW]) for i in range(PROCESOW)]
    with mp.Pool(PROCESOW) as pula:
        wyniki = pula.map(partia, porcje)
    laczne = {k: sum(w[k] for w in wyniki) for k in wyniki[0]}
    print(json.dumps(laczne, ensure_ascii=False))


if __name__ == "__main__":
    main()
