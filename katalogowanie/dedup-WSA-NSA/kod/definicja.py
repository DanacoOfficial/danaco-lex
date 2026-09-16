"""Rozstrzygnięcie „duplikat / nie duplikat" na podstawie pomiarów pary (etap 3).

Jedna funkcja dla przebiegu przed usunięciem, dla ponownego rozstrzygnięcia po
zaostrzeniu i dla kontroli końcowej — żeby „zero duplikatów po" mierzyło dane,
a nie różnicę wersji reguł.

Zaostrzenia wprowadzone po pierwszej próbie kontrolnej (precyzja 303/307 = 98,7 %,
poniżej progu 99,5 %):

1. `brak-wspolnej-sygnatury` — para musi mieć wspólną sygnaturę (z metryki albo
   z nagłówka treści). Jedyna para uznana za duplikat bez wspólnej sygnatury
   (2511009/2511013, NSA, obie bez sygnatury i bez dat) okazała się dwoma różnymi
   postanowieniami: „z dnia 24 i 26 lutego 1997" wobec „z dnia 28 marca 1997".
   Przy braku sygnatury podobieństwo treści nie odróżnia seryjnych postanowień.
2. `kadlubek-bez-tresci` — kadłubek musi mieć co najmniej 100 znaków korpusu
   znormalizowanego. Rekord 773022 miał korpus „referendarz sądowy" (2 słowa), który
   „zawiera się" w każdym postanowieniu referendarza; został przypięty do trzech
   różnych postanowień z lat 2014–2015. Zawieranie tak krótkiego napisu nie jest
   dowodem tożsamości dokumentu.
3. `kadlubek-data-z-naglowka-rozna` — przy kadłubku stosujemy wariant ścisły
   warunku daty (data z nagłówka, bez rozróżnienia daty wydania i rozpoznania),
   bo kadłubek ma za mało treści, żeby różnica dat wynikała tylko z rodzaju odczytu.
"""

MIN_KORPUS_KADLUBKA = 100


def rozstrzygnij(w):
    """Uzupełnia w miejscu `sprz` i `duplikat` pary zmierzonej w etapie 3."""
    sprz = [s for s in w["sprz"] if s not in ("brak-wspolnej-sygnatury", "kadlubek-bez-tresci",
                                              "kadlubek-data-z-naglowka-rozna")]
    if w["tresc"] and not w.get("sprawa"):
        sprz.append("brak-wspolnej-sygnatury")
    if w["tresc"] == "kadlubek-zawarty":
        n_kadlubka = w["na"] if w["zna"] < w["znb"] else w["nb"]
        if n_kadlubka < MIN_KORPUS_KADLUBKA:
            sprz.append("kadlubek-bez-tresci")
        if "data-z-naglowka-rozna" in w["znaczniki"]:
            sprz.append("kadlubek-data-z-naglowka-rozna")
    w["sprz"] = sprz
    w["duplikat"] = bool(w["tresc"]) and not sprz
    return w
