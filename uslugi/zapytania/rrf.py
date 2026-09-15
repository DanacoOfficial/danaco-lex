#!/usr/bin/env python3
"""Złączenie list wyników wzajemnymi rangami (RRF) — rozdz. 13.1, budżet 2,2 ms.

Miary torów są nieporównywalne: dosłowny daje 1,0, pełnotekstowy BM25 w rzędzie
kilkunastu, wektorowy cosinus w przedziale 0–1. Dodawanie ich nie ma sensu.
RRF składa listy po **pozycjach**, nie po miarach:

    wynik(byt) = Σ  waga(tor) / (k + ranga(byt, tor))

Plan ustala wagę 1,0 dla toru pełnotekstowego i wektorowego. Stała `k` tłumi
przewagę pierwszych pozycji; wartość 60 jest wartością zwyczajową dla RRF
i pozostaje parametrem — do zmiany bez ruszania reszty potoku.

Trafienie adresowane nie wchodzi do złączenia: wg rozdz. 13.1 idzie na pozycję 1
i zwiera obwód, a wektor nie jest liczony. Robi to `zloz` przez `na_czolo`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from uslugi.zapytania.tory import Trafienie

K = 60
WAGI = {"pełnotekstowy": 1.0, "wektorowy": 1.0, "dosłowny": 1.0}


@dataclass
class Zlozone:
    """Byt po złączeniu: jedna tożsamość, wynik RRF i ślad, skąd przyszedł."""

    trafienie: Trafienie
    wynik: float
    rangi: dict[str, int] = field(default_factory=dict)
    tory: list[str] = field(default_factory=list)

    def jako_json(self) -> dict:
        # Trafienie adresowane niesie wewnątrz nieskończoność, żeby sortowanie
        # postawiło je na pozycji 1. Na zewnątrz nie może tak wyjść: `Infinity`
        # nie jest wartością JSON-a (RFC 8259) i wywraca ścisłe parsery, więc
        # w odpowiedzi zostaje pole logiczne zamiast liczby.
        adresowane = self.wynik == float("inf")
        return {
            **self.trafienie.jako_json(),
            "wynik_rrf": None if adresowane else round(self.wynik, 6),
            "adresowane": adresowane,
            "tory": self.tory,
            "rangi": self.rangi,
        }


def zloz(
    listy: dict[str, list[Trafienie]],
    na_czolo: list[Trafienie] | None = None,
    limit: int = 10,
    k: int = K,
    wagi: dict[str, float] | None = None,
) -> list[Zlozone]:
    """Składa listy torów w jedną. `na_czolo` to trafienia adresowane.

    Trafienia adresowane zajmują pozycje od 1 w kolejności podania i nie biorą
    udziału w liczeniu RRF — plan wymaga, żeby przepis wskazany wprost stał na
    pozycji 1 niezależnie od tego, co powiedział wektor.
    """
    wagi = wagi or WAGI
    wyniki: dict[str, Zlozone] = {}

    czolo: list[Zlozone] = []
    zajete: set[str] = set()
    for trafienie in na_czolo or []:
        if trafienie.klucz in zajete:
            continue
        zajete.add(trafienie.klucz)
        czolo.append(
            Zlozone(trafienie, wynik=float("inf"), rangi={"dosłowny": 1},
                    tory=["dosłowny"])
        )

    for tor, lista in listy.items():
        waga = wagi.get(tor, 1.0)
        for ranga, trafienie in enumerate(lista, start=1):
            if trafienie.klucz in zajete:
                continue
            wpis = wyniki.get(trafienie.klucz)
            if wpis is None:
                wpis = Zlozone(trafienie, 0.0)
                wyniki[trafienie.klucz] = wpis
            else:
                # Ten sam byt z drugiego toru. Numer DanacoLex bierzemy z toru,
                # który go zna; etykietę — z wektorowego, bo tylko ona niesie
                # nazwę aktu i tytuł jednostki („Art. 117 · Kodeks cywilny ·
                # Przedawnienie roszczeń majątkowych" zamiast „117 · KC · ").
                if wpis.trafienie.nr is None and trafienie.nr is not None:
                    wpis.trafienie.nr = trafienie.nr
                    wpis.trafienie.id = trafienie.id
                if tor == "wektorowy" and trafienie.etykieta:
                    wpis.trafienie.etykieta = trafienie.etykieta
            if tor in wpis.rangi:
                # Ten sam byt drugi raz w tym samym torze — w bazie bywają dwie
                # jednostki tego samego artykułu („424^4" i spłaszczone „4244").
                # Liczy się tylko lepsza ranga, inaczej byt dostaje premię za dubel.
                continue
            wpis.wynik += waga / (k + ranga)
            wpis.rangi[tor] = ranga
            if tor not in wpis.tory:
                wpis.tory.append(tor)

    # Byt obecny w kilku torach wygrywa z bytem obecnym w jednym — to jest cała
    # wartość RRF i dlatego kolejność liczy się wyłącznie po sumie, bez progów.
    # Remis (ta sama ranga w dwóch torach) rozstrzyga tor wektorowy: pyta po
    # tytułach zagadnień, a tak prawnik formułuje zapytanie — Operator zmierzył
    # na starej bazie ponad 90 % trafień. Wcześniej remis rozstrzygała kolejność
    # alfabetyczna klucza i „swobodna ocena dowodów przez sąd" dawała art. 424⁴
    # zamiast art. 233 k.p.c. Waga zamiast rozstrzygnięcia remisu nie działa:
    # przy k = 60 już 0,9 dla toru pełnotekstowego spychała jego rangę 1 pod
    # rangę 4 wektorowego i „kara umowna" traciła art. 484 k.c.
    reszta = sorted(wyniki.values(),
                    key=lambda z: (-z.wynik, "wektorowy" not in z.tory, z.trafienie.klucz))
    return (czolo + reszta)[:limit]


if __name__ == "__main__":
    a = Trafienie(1, "Art. 117 · KC · Przedawnienie", "pełnotekstowy", 19.5)
    b = Trafienie(2, "Art. 118 · KC · Terminy", "pełnotekstowy", 14.1)
    c = Trafienie(2, "Art. 118 · KC · Terminy", "wektorowy", 0.81)
    d = Trafienie(3, "Art. 123 · KC · Przerwanie", "wektorowy", 0.78)
    for z in zloz({"pełnotekstowy": [a, b], "wektorowy": [c, d]}, limit=5):
        print(f"{z.wynik:.6f}  {z.tory}  {z.trafienie.etykieta}")
