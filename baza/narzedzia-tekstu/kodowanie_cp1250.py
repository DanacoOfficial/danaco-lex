"""Naprawa pomylki kodowania w dziennikach wojewodzkich sprzed 2012 roku.

Objaw: "Dziennik Urzêdowy", "Odp³atnoœæ", "TREŒÆ", "MA£OPOLSKIEGO". Tekst zostal
zapisany bajtami strony kodowej 1250 (srodkowoeuropejskiej), a odczytany wedle
strony 1252 (zachodnioeuropejskiej). Kazdy bajt oddaje jeden znak, wiec pomylka
jest odwracalna co do znaku.

Wada jest INNA niz w aktach centralnych Dziennika Ustaw. Tam czcionka PDF miala
wlasny uklad glifow i mape trzeba bylo ustalac z kontekstow. Tu mapa wynika wprost
z obu stron kodowych i nie ma w niej nic uznaniowego - wylicza ja ponizsza petla.
"""

import re

# Mapa: znak wedle strony 1252 -> znak, ktory ten sam bajt ma na stronie 1250.
MAPA = {}
for _b in range(0x80, 0x100):
    try:
        _z, _p = bytes([_b]).decode("cp1252"), bytes([_b]).decode("cp1250")
    except (UnicodeDecodeError, ValueError):
        continue
    if _z != _p:
        MAPA[_z] = _p

# Znak potegi dwa nie ma sensownego odpowiednika: na stronie 1250 jego bajt to ogonek,
# ktory nie jest litera. W polskim akcie "m2" wystepuje wylacznie jako jednostka.
MAPA.pop("²", None)

# Znamiona pewne: litery zachodnioeuropejskie, ktore w polskim akcie prawnym nie
# wystepuja, a na stronie 1250 ten sam bajt jest polska litera. Ich obecnosc w wierszu
# dowodzi pomylki kodowania.
# Nie ma tu "n z tylda" - bywa w nazwiskach obcych.
ZNAMIONA_PEWNE = "êœæ¿Œ£ÊÆ¯Ÿ¥"

# Znamiona niepewne: potegi. "m3" zapisane znakiem potegi jest w aktach powszechne
# i POPRAWNE, a strona kodowa 1250 znaku potegi w ogole nie zawiera - jej bajt B3 to
# male "l z kreska". Wiersz z samym znakiem potegi i bez znamienia pewnego zostaje
# wiec nietkniety; inaczej "10 m3" zamienialoby sie w "10 ml".
ZNAMIONA_NIEPEWNE = "¹³"

ZNAMIONA = ZNAMIONA_PEWNE + ZNAMIONA_NIEPEWNE
# Prawdziwe polskie znaki diakrytyczne. "o z kreska" pomijamy - ma ten sam bajt
# na obu stronach kodowych, wiec w tekscie wadliwym wyglada poprawnie.
POLSKIE = "ąćęłńśźżĄĆĘŁŃŚŹŻ"

TABLICA = str.maketrans(MAPA)

# Jednostka miary z potega: "m3", "m2", "dm3". Wiersz bywa zlozeniem dwoch szpalt,
# z ktorych jedna jest zepsuta, a druga nie, wiec poprawna jednostka potrafi stac
# obok tekstu wadliwego. Takiego fragmentu podmiana nie dotyka.
JEDNOSTKA = re.compile(r"(?<![^\W\d_])(?:mm|cm|dm|km|m)[²³](?![^\W\d_])")


def dotkniety(t):
    """Czy tekst ma choc jeden wiersz z pewnym znamieniem pomylki kodowania."""
    return any(z in t for z in ZNAMIONA_PEWNE)


def napraw(t):
    """Naprawa idzie wierszami, nie calym plikiem.

    Czesc plikow jest mieszana: zywa pagina u gory strony bywa zepsuta, a tresc
    pod nia poprawna. Przeksztalcenie calego pliku podmienialoby wtedy takze znaki,
    ktore w poprawnej czesci sa na swoim miejscu - na przyklad "n z tylda" w nazwisku
    obcym. Wiersz bez znamion zostaje nietkniety.
    """
    wiersze = t.split("\n")
    for i, w in enumerate(wiersze):
        if any(z in w for z in ZNAMIONA_PEWNE):
            wiersze[i] = _wiersz(w)
    return "\n".join(wiersze)


def _wiersz(w):
    """Podmiana w wierszu, z pominieciem jednostek miary z potega."""
    czesci, od = [], 0
    for m in JEDNOSTKA.finditer(w):
        czesci.append(w[od:m.start()].translate(TABLICA))
        czesci.append(m.group(0))
        od = m.end()
    czesci.append(w[od:].translate(TABLICA))
    return "".join(czesci)


def naprawa_bezpieczna(przed, po):
    """Podmiana idzie znak w znak, wiec dlugosc musi zostac ta sama,
    a w wyniku nie moze zostac zaden znak wymagajacy podmiany."""
    return len(po) == len(przed) and not any(z in po for z in ZNAMIONA_PEWNE)
