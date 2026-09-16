"""Ponowny rozbiór nagłówka aktu z kotwicą sprawdzoną numerem pozycji.

`lokalne_naglowek.rozbierz` szuka kotwicy bloku tytułowego wyrażeniem
`\\bPoz\\.\\s*(\\d+)` bez rozróżnienia wielkości liter i bierze trafienie pierwsze.
W akcie, którego tekst nie niesie żywej paginy dziennika — a tak jest wszędzie
tam, gdzie plik zaczyna się wprost od `UCHWAŁA Nr …` — pierwsze trafienie wypada
w cytacie podstawy prawnej: `Dz. U. z 2001 r. Nr 142, poz. 1591`, czyli w ustawie
o samorządzie gminnym powoływanej w co drugiej uchwale rady gminy. Blok tytułowy
zostaje wtedy PRZED kotwicą, a rozbiór czyta środek akapitu z podstawami prawnymi.
Wypada z tego nie tylko organ, ale i typ aktu, data podjęcia i województwo.

Pomiar na próbce losowej 600 pozycji grupy „brak nazwy organu w nagłówku":
kotwica trafiała w cytat Dz.U. w **62,8 %** pozycji, z czego w 136 wypadkach
dokładnie w `poz. 1591`. W grupie „nagłówek nie jest nazwą organu" — 39,8 %.

Numer pozycji publikacyjnej znany jest z adresu aktu, nie z treści, więc kotwicę
da się sprawdzić zamiast zgadywać: kotwicą jest wyłącznie wiersz niosący TEN numer
— `Poz. N` wielką literą albo samotny `N` nad blokiem tytułowym. Gdy takiego
wiersza nie ma, blok tytułowy zaczyna się od pierwszego wiersza pliku.

Sprawdzian wsteczny na 1 500 aktach JUŻ przypiętych do jednostki: 619 razy ta sama
jednostka, 2 razy inna (0,13 %), reszta bez rozstrzygnięcia z tej drogi.
"""
from __future__ import annotations

import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "segmentacja"))
import lokalne_naglowek as ln

GORNE_WIERSZE = 80


def _kotwica(wiersze: list[str], pozycja: int | None) -> int | None:
    """Wiersz żywej paginy z numerem pozycji aktu; None, gdy paginy nie ma."""
    if pozycja is None:
        return None
    wzorzec = re.compile(rf"\bPoz\.\s*(?:\d+\s*,\s*)*{pozycja}\b")
    samotny = str(pozycja)
    ostatnia = None
    for i, w in enumerate(wiersze[:GORNE_WIERSZE]):
        if wzorzec.search(w) or w.strip() == samotny:
            ostatnia = i
    return ostatnia


def rozbierz(tekst: str, pozycja: int | None) -> ln.Naglowek:
    """Nagłówek aktu rozebrany od kotwicy sprawdzonej numerem pozycji.

    `ln.rozbierz` sama szuka kotwicy, więc dostaje tekst, w którym pierwszym
    wierszem jest kotwica właściwa: albo znaleziona żywa pagina, albo wiersz
    dostawiony przed blokiem tytułowym, gdy paginy w tekście nie ma.
    """
    wiersze = ln._wiersze(tekst)
    kotwica = _kotwica(wiersze, pozycja)
    if kotwica is not None:
        podstawiony = wiersze[kotwica:]
    else:
        podstawiony = [f"Poz. {pozycja}" if pozycja else "Poz. 0"] + wiersze
    wynik = ln.rozbierz("\n".join(podstawiony))
    calosc = ln.rozbierz(tekst)
    for pole in ("wojewodztwo", "publikator", "rok", "data_ogloszenia", "miasto_ogloszenia"):
        if getattr(wynik, pole) in (None, ""):
            setattr(wynik, pole, getattr(calosc, pole))
    wynik.pozycja = pozycja
    wynik.braki = ln._braki(wynik)
    return wynik
