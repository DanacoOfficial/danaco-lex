#!/usr/bin/env python3
"""Rozjazd między tabelą aktów a rejestrem `wspolne.indeks`.

Wpis do `wspolne.indeks` robi się z `ON CONFLICT DO NOTHING` — to chroni przy wznowieniu
biegu, ale przy dwóch biegach naraz milczy także wtedy, gdy adres trwały zajął inny bieg.
Akt ląduje wtedy w tabeli bez numeru DanacoLex i bez wpisu w rejestrze, a bieg melduje
sukces. Zdarzyło się to 16.09.2026 przy samorządach zawodowych: 7 690 aktów siedziało
w bazie bez indeksu. Klauzula zostaje — ma tylko przestać być niewidzialna.

Wydzielone z `baza/ladowanie/wspolne.py`, zdjętego 21.09.2026 razem z warstwą ładowania,
która czytała nieistniejący już materiał pośredni. Te dwie funkcje pracują na bazie,
więc zostają — korzystają z nich przebiegi numerujące gałęzie.
"""
from __future__ import annotations


class RozjazdIndeksu(RuntimeError):
    """Wstawiono akt, ale nie przybyło wpisu w ``wspolne.indeks``."""


def stan_indeksu(kursor, schemat: str) -> int:
    """Liczba wpisów w indeksie dla schematu — punkt odniesienia przed partią."""
    kursor.execute("SELECT count(*) FROM wspolne.indeks WHERE schemat = %s", (schemat,))
    return kursor.fetchone()[0]


def sprawdz_indeks(kursor, schemat: str, wstawione: int, przed: int,
                   adres_ostatni: str | None = None) -> int:
    """Przerywa bieg, gdy liczba nowych wpisów nie zgadza się z liczbą wstawionych aktów.

    Zwraca bieżącą liczbę wpisów, żeby wywołujący mógł jej użyć jako ``przed``
    dla następnej partii.
    """
    po = stan_indeksu(kursor, schemat)
    przybylo = po - przed
    if przybylo != wstawione:
        gdzie = f", ostatni adres trwały: {adres_ostatni}" if adres_ostatni else ""
        raise RozjazdIndeksu(
            f"{schemat}: wstawiono {wstawione} aktów, a w wspolne.indeks przybyło "
            f"{przybylo} wpisów (różnica {wstawione - przybylo}). Adres trwały zajął "
            f"inny bieg albo numer jest już w rejestrze{gdzie}. Bieg przerwany — akt bez "
            f"wpisu w indeksie nie ma numeru DanacoLex i nie da się go odszukać. "
            f"Sprawdź, czy tego samego materiału nie ładuje drugi bieg.")
    return po
def rozjazd_numerowania(kursor, schemat: str, tabela: str, rodzaj: str,
                        kolumna_nr: str = "nr", przykladow: int = 5) -> dict:
    """Rozróżnia dwa stany, które wyglądają tak samo w prostym zliczeniu.

    ``kolejka``  — akt wczytany, ale jeszcze nienumerowany (``nr IS NULL``). Stan
                   normalny, gdy ładowacz dopiero pracuje: przebieg numerujący go
                   domknie. To NIE jest ubytek.
    ``ubytek``   — akt ma numer DanacoLex, a mimo to nie ma wiersza w rejestrze.
                   To jedyny prawdziwy sygnał: ``ON CONFLICT DO NOTHING`` przemilczał
                   zajęty adres trwały i akt przepadł dla wyszukiwania.

    Pomylenie tych dwóch stanów kosztowało już dwie pomyłki w jednym dniu — raz
    wzięto kolejkę za ubytek, raz ubytek za sukces. Stąd osobne liczby i przykłady
    adresów, a nie jedna suma.
    """
    kursor.execute(
        f"SELECT count(*) FROM {schemat}.{tabela} WHERE {kolumna_nr} IS NULL")
    kolejka = kursor.fetchone()[0]
    kursor.execute(
        f"""SELECT count(*) FROM {schemat}.{tabela} t
             LEFT JOIN wspolne.indeks i
               ON i.schemat = %s AND i.tabela = %s AND i.klucz = t.id
            WHERE t.{kolumna_nr} IS NOT NULL AND i.nr IS NULL""",
        (schemat, tabela))
    ubytek = kursor.fetchone()[0]
    przyklady: list = []
    if ubytek:
        kursor.execute(
            f"""SELECT t.id, t.{kolumna_nr} FROM {schemat}.{tabela} t
                 LEFT JOIN wspolne.indeks i
                   ON i.schemat = %s AND i.tabela = %s AND i.klucz = t.id
                WHERE t.{kolumna_nr} IS NOT NULL AND i.nr IS NULL
                ORDER BY t.id LIMIT %s""",
            (schemat, tabela, przykladow))
        przyklady = kursor.fetchall()
    return {"kolejka": kolejka, "ubytek": ubytek, "przyklady": przyklady,
            "rodzaj": rodzaj}


def opisz_rozjazd(w: dict, schemat: str) -> str:
    """Komunikat, który sam mówi, który ze stanów zaszedł i co z nim zrobić."""
    czesci = []
    if w["kolejka"]:
        czesci.append(
            f"KOLEJKA: {w['kolejka']} aktów czeka na numer DanacoLex "
            f"(kolumna nr pusta). To stan normalny, gdy ładowacz jeszcze pracuje — "
            f"uruchom ten przebieg ponownie, gdy skończy. To NIE jest ubytek.")
    if w["ubytek"]:
        czesci.append(
            f"UBYTEK: {w['ubytek']} aktów ma numer DanacoLex, ale nie ma wiersza "
            f"w wspolne.indeks — adres trwały zajął inny wiersz i ON CONFLICT DO "
            f"NOTHING to przemilczał. Te akty są niewyszukiwalne. "
            f"Przykłady (id, nr): {w['przyklady']}. "
            f"Sprawdź powtórzone adresy trwałe w {schemat}.")
    if not czesci:
        czesci.append("Rozjazd zerowy — każdy akt ma numer i wiersz w rejestrze.")
    return " | ".join(czesci)
