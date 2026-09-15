"""Naprawa A — cofnięcie numerów DanacoLex 446 autotezom wstrzymanym decyzją 35.

Decyzja 35: autotezy z `do_ponownej_ekstrakcji = true` (błąd gałęzi k.k./k.c.)
zostają w komplecie, oznaczone, ale **poza publikacją i bez numeru DanacoLex**.
Budowa nadała numer wszystkim 46 967 — `wspolne.indeks` rodzaju `autoteza` miał
46 967 zamiast 46 521, a `pismiennictwo.autoteza.nr` był wypełniony u wszystkich.

Skrypt:
  1. czyta źródło prawdy `zrodla/04-tezy/autotezy-komplet-20260915.jsonl`
     i wyjmuje z niego pary `(danaco_id, pozycja)` pozycji wstrzymanych;
  2. sprawdza, że te pary wskazują dokładnie te wiersze, które ładowacz
     oznaczył `powod_wstrzymania = 'blad-galezi-bez-zakotwiczenia'` — przy
     jakiejkolwiek rozbieżności odmawia zmiany;
  3. zdejmuje `NOT NULL` z `pismiennictwo.autoteza.nr` (446 wierszy ma zostać
     puste), zeruje im `nr` i usuwa odpowiadające wpisy z `wspolne.indeks`.

Autotez NIE kasuje i pozostałych 46 521 NIE przenumerowuje — numery są trwałe.
Bieg jest powtarzalny: przy pustym `nr` u wszystkich 446 nie robi nic.

Żeby wycofanie przeżyło powtórzenie rozdz. 10, ten sam wyjątek decyzji 35
siedzi w `baza/indeksy/10-numer-nadanie.sql` (bloki `autoteza`
i `przejmij-autoteza`), `10-numer-domkniecie.sql` (bez `NOT NULL` na
`autoteza.nr`) i `10-sprawdzenie.sql` (446 pozycji nie liczy się jako sieroty
rejestru). Bez nich `danacolex_nr.py` nadałby numery z powrotem.

Równolegle powstał `06-autotezy-bez-numeru.sql` — ta sama naprawa wprost w SQL,
po `powod_wstrzymania`, bez sprawdzenia wobec źródła. Uruchomiony po tym biegu
zobaczył `UPDATE 0` / `DELETE 0`.

    python-lex baza/naprawy/naprawa_decyzja35_numery.py --tryb na-sucho
    python-lex baza/naprawy/naprawa_decyzja35_numery.py --tryb wstaw
"""

from __future__ import annotations

import sys
from pathlib import Path

KORZEN = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KORZEN / "baza" / "ladowanie"))

from orzeczenia_wspolne import (
    AUTOTEZY_KOMPLET,
    Metryka,
    dziennik_biegu,
    parser,
    polaczenie,
    wiersze_jsonl,
    wymagaj,
    zakoncz,
)

ETAP = "naprawa-decyzja-35"
POWOD = "blad-galezi-bez-zakotwiczenia"
OCZEKIWANE_WSTRZYMANYCH = 446
OCZEKIWANE_W_INDEKSIE = 46_521


def pary_wstrzymanych() -> list[tuple[int, int]]:
    """`(danaco_id, pozycja)` każdej autotezy z `do_ponownej_ekstrakcji = true`.
    Para jest jednoznaczna w całej tablicy — sprawdzone zapytaniem w kroku 2."""
    pary: list[tuple[int, int]] = []
    for rekord in wiersze_jsonl(AUTOTEZY_KOMPLET):
        if rekord.get("do_ponownej_ekstrakcji") is True:
            pary.append((rekord["danaco_id"], rekord["pozycja"]))
    return pary


class Odmowa(RuntimeError):
    """Stan bazy nie zgadza się ze źródłem — nie ruszamy danych."""


def zbadaj(kursor, pary) -> dict:
    """Wszystko, co trzeba wiedzieć przed zmianą. Rzuca `Odmowa`, gdy źródło
    i baza rozjeżdżają się choćby o jeden wiersz."""
    kursor.execute("CREATE TEMP TABLE wstrzymane_zrodlo "
                   "(danaco_id bigint, pozycja integer) ON COMMIT DROP")
    with kursor.copy("COPY wstrzymane_zrodlo (danaco_id, pozycja) FROM STDIN") as kopia:
        for danaco_id, pozycja in pary:
            kopia.write_row([danaco_id, pozycja])

    kursor.execute("""
        SELECT count(*) FROM (
          SELECT 1 FROM pismiennictwo.autoteza GROUP BY orzeczenie_nr, pozycja
           HAVING count(*) > 1) x""")
    niejednoznacznych = kursor.fetchone()[0]
    if niejednoznacznych:
        raise Odmowa(
            f"para (orzeczenie_nr, pozycja) nie jest jednoznaczna w "
            f"pismiennictwo.autoteza — {niejednoznacznych} powtórzeń; "
            f"dopasowanie po źródle byłoby zgadywaniem")

    kursor.execute("""
        SELECT count(*) FROM pismiennictwo.autoteza a
          JOIN wstrzymane_zrodlo z
            ON a.orzeczenie_nr = z.danaco_id AND a.pozycja = z.pozycja""")
    dopasowanych = kursor.fetchone()[0]
    if dopasowanych != len(pary):
        raise Odmowa(f"źródło zna {len(pary)} wstrzymanych autotez, a w bazie "
                     f"dopasowało się {dopasowanych}")

    kursor.execute("""
        SELECT count(*) FROM pismiennictwo.autoteza a
          JOIN wstrzymane_zrodlo z
            ON a.orzeczenie_nr = z.danaco_id AND a.pozycja = z.pozycja
         WHERE a.powod_wstrzymania = %s""", (POWOD,))
    oznaczonych = kursor.fetchone()[0]

    kursor.execute("""
        SELECT count(*) FROM pismiennictwo.autoteza a
         WHERE a.powod_wstrzymania = %s
           AND NOT EXISTS (SELECT 1 FROM wstrzymane_zrodlo z
                            WHERE a.orzeczenie_nr = z.danaco_id
                              AND a.pozycja = z.pozycja)""", (POWOD,))
    oznaczonych_spoza = kursor.fetchone()[0]
    if oznaczonych != len(pary) or oznaczonych_spoza:
        raise Odmowa(
            f"oznaczenie w bazie nie pokrywa się ze źródłem: "
            f"{oznaczonych}/{len(pary)} dopasowanych oznaczonych, "
            f"{oznaczonych_spoza} oznaczonych spoza źródła")

    kursor.execute("""
        SELECT count(*) FROM pismiennictwo.autoteza a
          JOIN wstrzymane_zrodlo z
            ON a.orzeczenie_nr = z.danaco_id AND a.pozycja = z.pozycja
         WHERE a.nr IS NOT NULL""")
    do_wyzerowania = kursor.fetchone()[0]

    # Bieg bywa powtarzany — do skreślenia jest tylko to, co w rejestrze
    # jeszcze stoi, nie z góry 446.
    kursor.execute("""
        SELECT count(*) FROM wspolne.indeks i
          JOIN pismiennictwo.autoteza a ON a.id = i.klucz
          JOIN wstrzymane_zrodlo z
            ON a.orzeczenie_nr = z.danaco_id AND a.pozycja = z.pozycja
         WHERE i.rodzaj = 'autoteza' AND i.schemat = 'pismiennictwo'
           AND i.tabela = 'autoteza'""")
    do_skreslenia = kursor.fetchone()[0]

    stan = policz(kursor)
    stan.update({"wstrzymanych": len(pary), "do_wyzerowania": do_wyzerowania,
                 "do_skreslenia": do_skreslenia})
    return stan


def policz(kursor) -> dict:
    kursor.execute("SELECT count(*) FROM pismiennictwo.autoteza")
    autotez = kursor.fetchone()[0]
    kursor.execute("SELECT count(*) FROM pismiennictwo.autoteza WHERE nr IS NULL")
    bez_numeru = kursor.fetchone()[0]
    kursor.execute("SELECT count(*) FROM wspolne.indeks WHERE rodzaj = 'autoteza'")
    w_indeksie = kursor.fetchone()[0]
    return {"autotez": autotez, "bez_numeru": bez_numeru,
            "indeks_autoteza": w_indeksie}


def wykonaj(kursor) -> dict:
    """Zeruje `nr` wstrzymanym i usuwa ich wpisy z rejestru. Kolejność jest
    wymuszona kluczem obcym `autoteza_nr_w_rejestrze`: najpierw pusty `nr`
    w tablicy bytu, dopiero potem skreślenie numeru z rejestru."""
    kursor.execute("ALTER TABLE pismiennictwo.autoteza ALTER COLUMN nr DROP NOT NULL")

    kursor.execute("""
        UPDATE pismiennictwo.autoteza a SET nr = NULL
          FROM wstrzymane_zrodlo z
         WHERE a.orzeczenie_nr = z.danaco_id AND a.pozycja = z.pozycja
           AND a.nr IS NOT NULL""")
    wyzerowanych = kursor.rowcount

    # Numery do skreślenia bierze rejestr po kluczu bytu (`indeks.klucz = a.id`),
    # nie po `a.nr` — ten jest już pusty.

    kursor.execute("""
        DELETE FROM wspolne.indeks i
         USING pismiennictwo.autoteza a, wstrzymane_zrodlo z
         WHERE i.rodzaj = 'autoteza' AND i.schemat = 'pismiennictwo'
           AND i.tabela = 'autoteza' AND i.klucz = a.id
           AND a.orzeczenie_nr = z.danaco_id AND a.pozycja = z.pozycja""")
    skreslonych = kursor.rowcount
    return {"nr_wyzerowanych": wyzerowanych, "wpisow_indeksu_usunietych": skreslonych}


def main() -> None:
    opcje = parser(__doc__.splitlines()[0]).parse_args()
    wymagaj(AUTOTEZY_KOMPLET)
    metryka = Metryka(ETAP, "naprawa_decyzja35_numery.py", opcje.tryb)

    pary = pary_wstrzymanych()
    print(f"źródło: {len(pary)} autotez z do_ponownej_ekstrakcji = true",
          file=sys.stderr, flush=True)

    polacz = polaczenie(opcje.dsn)
    try:
        with polacz.cursor() as kursor:
            przed = zbadaj(kursor, pary)
            print(f"przed: {przed}", file=sys.stderr, flush=True)

            if opcje.tryb != "wstaw":
                # Przewidywanie, nie pomiar: w trybie na-sucho zmiana ma być
                # policzona, a nie wykonana — inaczej sprawdzenia poniżej
                # świeciłyby na czerwono przy poprawnym stanie wyjściowym.
                zmiana = {"nr_wyzerowanych": przed["do_wyzerowania"],
                          "wpisow_indeksu_usunietych": przed["do_skreslenia"]}
                po = {"autotez": przed["autotez"],
                      "bez_numeru": przed["bez_numeru"] + przed["do_wyzerowania"],
                      "indeks_autoteza": (przed["indeks_autoteza"]
                                          - przed["do_skreslenia"])}
                print(f"po (przewidywane): {po} {zmiana}",
                      file=sys.stderr, flush=True)
                polacz.rollback()
            else:
                zmiana = wykonaj(kursor)
                po = policz(kursor)
                print(f"po: {po} {zmiana}", file=sys.stderr, flush=True)
                if (po["autotez"] != przed["autotez"]
                        or po["bez_numeru"] != OCZEKIWANE_WSTRZYMANYCH
                        or po["indeks_autoteza"] != OCZEKIWANE_W_INDEKSIE):
                    polacz.rollback()
                    raise Odmowa(f"liczby po zmianie się nie zgadzają: {po}")
                polacz.commit()
    finally:
        polacz.close()

    metryka.wejscie = przed["autotez"]
    metryka.wyjscie = po["autotez"]
    metryka.odrzucone = zmiana["nr_wyzerowanych"]
    metryka.dane = {"przed": przed, "po": po, "zmiana": zmiana}

    metryka.sprawdz(
        "autotez nie ubyło — wstrzymane zostają w bazie",
        po["autotez"] == przed["autotez"] == 46_967,
        f"{przed['autotez']} przed, {po['autotez']} po")
    metryka.sprawdz(
        "446 wstrzymanych bez numeru DanacoLex",
        po["bez_numeru"] == OCZEKIWANE_WSTRZYMANYCH,
        f"`autoteza.nr IS NULL` = {po['bez_numeru']}")
    metryka.sprawdz(
        "rejestr rodzaju `autoteza` = 46 521",
        po["indeks_autoteza"] == OCZEKIWANE_W_INDEKSIE,
        f"`wspolne.indeks` rodzaj `autoteza` = {po['indeks_autoteza']} "
        f"(było {przed['indeks_autoteza']})")
    metryka.sprawdz(
        "z rejestru ubyły tylko wstrzymane",
        przed["indeks_autoteza"] - po["indeks_autoteza"]
        == zmiana["wpisow_indeksu_usunietych"],
        f"skreślono {zmiana['wpisow_indeksu_usunietych']} wpisów rejestru "
        f"({przed['indeks_autoteza']} → {po['indeks_autoteza']})")

    if opcje.tryb == "wstaw":
        dziennik_biegu(
            opcje.dsn, ETAP, "naprawa_decyzja35_numery.py", metryka.start,
            "ok" if metryka.wszystko_ok else "blad",
            metryka.wejscie, metryka.wyjscie, metryka.odrzucone, metryka.dane)
    # Próba na sucho pisze do osobnego pliku — inaczej przy powtórzeniu
    # nadpisałaby metrykę biegu, który naprawdę coś zmienił.
    zakoncz(metryka, "naprawa-decyzja35-numery.json" if opcje.tryb == "wstaw"
            else "naprawa-decyzja35-numery-na-sucho.json")


if __name__ == "__main__":
    main()
