"""Etap 6 — domknięcie metryki wykazu.

Metryka z etapu 3 niesie rachunek zbiorczy, ale nie niesie rozstrzygnięcia sporu, dla
którego cała weryfikacja powstała. Ten etap dokłada do niej sekcję `rozstrzygniecia`:
zarzut, sposób sprawdzenia, wynik liczbowy i wniosek. Bez tego metryka jest tabelą,
a nie odpowiedzią — a Operator potrzebuje odpowiedzi, którą da się zacytować.
"""

import json
import sys

SCIEZKA_METRYKI = sys.argv[1]
SCIEZKA_DAT = sys.argv[2]
SCIEZKA_KONTROLI = sys.argv[3]
SCIEZKA_SYGNATUR = sys.argv[4]

# Partia wsadowa, w której skupia się wada dat. Rozdzielenie po polu `zrodlo` było
# rozstrzygające: ten sam organ ma zupełnie inną jakość dat w zależności od tego,
# z której partii pochodzi rekord, więc zarzut nie dotyczy materiału, tylko partii.
PARTIA_WADLIWA = "archiwum-danaco"


def main():
    metryka = json.load(open(SCIEZKA_METRYKI, encoding="utf-8"))
    daty = json.load(open(SCIEZKA_DAT, encoding="utf-8"))
    kontrola = json.load(open(SCIEZKA_KONTROLI, encoding="utf-8"))
    sygnatury = json.load(open(SCIEZKA_SYGNATUR, encoding="utf-8"))

    wg_zrodla = daty["daty_wedlug_organu_i_zrodla"]
    partia, reszta = _sumuj(wg_zrodla, PARTIA_WADLIWA)
    admin_partia, _ = _sumuj(
        {k: v for k, v in wg_zrodla.items() if k.split("|")[0] in ("NSA", "WSA")},
        PARTIA_WADLIWA)

    metryka["rozstrzygniecia"] = {
        "daty": {
            "zarzut": "Dokumentacja starego systemu: `data_wyroku` błędna w 66,6 % próby "
                      "archiwum sądów administracyjnych.",
            "sposob_sprawdzenia":
                "Porównanie `data_wyroku` z datą odczytaną z nagłówka własnej treści "
                "orzeczenia. Pomiar objął wszystkie 3 181 383 orzeczenia, nie próbę — "
                "treść i tak była rozpakowywana do sumy kontrolnej. Odczyty pobierane "
                "trzema niezależnymi drogami (nagłówek sentencji, wiersz zrzutu, data "
                "rozpoznania); rozbieżność potwierdzona dwoma odczytami liczona osobno "
                "jako dowód, a nie poszlaka.",
            "wynik_calosc": {
                "sprawdzalnych": _p(metryka, "z_data_pewna") + _liczba_sprzecznych(metryka),
                "z_data_pewna": _p(metryka, "z_data_pewna"),
                "sprzecznych_z_trescia": _liczba_sprzecznych(metryka),
            },
            "wynik_partia_archiwum_danaco": partia,
            "wynik_partia_archiwum_danaco_sady_administracyjne": admin_partia,
            "wynik_pozostale_partie": reszta,
            "wniosek":
                "Zarzut potwierdza się, ale wyłącznie dla partii wsadowej "
                f"`{PARTIA_WADLIWA}`, nie dla materiału jako całości. W tej partii dla "
                "NSA sprzecznych z treścią jest 62,37 % dat, dla WSA 31,75 % — rząd "
                "wielkości zgodny z zarzutem. W partii `standardyprawa` te same organy "
                "mają 3,39 % i 5,87 %. Wada nie jest właściwością materiału, tylko "
                "jednego wsadu, i tam należy ją naprawiać.",
        },
        "sygnatury": {
            "zarzut": "`sygnatura` bywa sygnaturą pierwszej instancji, około 40 tys. rekordów.",
            "sposob_sprawdzenia":
                "Porównanie `sygnatura_norm` z sygnaturą odczytaną z nagłówka pisma, "
                "przed początkiem narracji sentencji. Różnice podzielone na kosmetyczne "
                "(ten sam numer inaczej zapisany) i rzeczywiste (inny kod repertorium, "
                "czyli sygnatura innego postępowania).",
            "wynik": sygnatury,
            "wniosek":
                "Zarzut potwierdza się. Rzeczywiście obcą sygnaturę — o innym kodzie "
                "repertorium niż sygnatura w treści — ma 34 117 rekordów, co odpowiada "
                "podanemu rzędowi 40 tys. Skupisko to sądy apelacyjne (15 552) i okręgowe "
                "(14 487), gdzie metryka niesie sygnaturę pierwszej instancji, a treść "
                "sygnaturę odwoławczą. Pozostałe 11 787 różnic to sam zapis, nie wada.",
        },
        "pozycje_nieorzecznicze": {
            "interpretacje_podatkowe": metryka["interpretacji_podatkowych_wydzielonych"],
            "inne_poza_interpretacjami":
                kontrola["pozycji_nieorzeczniczych_poza_interpretacjami"],
            "inne_wedlug_powodu": kontrola["nieorzecznicze_wedlug_powodu"],
            "wniosek":
                "Poza interpretacjami podatkowymi materiał nie zawiera pozycji "
                "nieorzeczniczych w liczbie mającej znaczenie: 16 opinii przy 3 mln "
                "orzeczeń. Interpretacje wydzielone w całości do osobnego zbioru.",
        },
    }
    metryka["sygnatury_sporne_wedlug_natury"] = kontrola["sygnatury_sporne_wedlug_natury"]
    metryka["nierozstrzygniete"] = {
        "daty_bez_odczytu_z_tresci":
            metryka["powody_niepewnej_daty"].get("brak-odczytu-z-tresci", 0),
        "daty_bez_tresci": metryka["powody_niepewnej_daty"].get("brak-tresci", 0),
        "pozycje_portalu_bez_tresci":
            metryka["powody_niepewnej_daty"].get("brak-tresci-do-potwierdzenia", 0),
        "orzeczenia_bez_galezi": metryka["wady"].get("brak-galezi", 0),
        "sady_bez_dopasowania_do_rejestru":
            metryka["wady"].get("sad-bez-dopasowania-do-rejestru", 0),
        "nazwy_sadow_z_drogi_zapasowej":
            metryka["wady"].get("nazwa-sadu-z-drogi-zapasowej", 0),
        "sygnatury_powtorzone_w_tym_samym_sadzie":
            metryka["wady"].get("sygnatura-powtorzona-w-tym-sadzie", 0),
        "uwaga":
            "Powtórzona sygnatura w tym samym sądzie przy różnej dacie NIE jest "
            "oznaczona jako duplikat, bo bywa nią postanowienie o sprostowaniu albo "
            "odrębne pismo w tej samej sprawie. Jest oznaczona jako wada do przeglądu "
            "przez Operatora.",
    }
    with open(SCIEZKA_METRYKI, "w", encoding="utf-8") as f:
        json.dump(metryka, f, ensure_ascii=False, indent=1)
    print("metryka domknięta", flush=True)


def _p(m, k):
    return m.get(k, 0)


def _liczba_sprzecznych(m):
    return m["powody_niepewnej_daty"].get("sprzeczna-z-trescia", 0)


def _sumuj(wg_zrodla, partia):
    """Sumuje wynik osobno dla wskazanej partii wsadowej i dla całej reszty."""
    def pusty():
        return {"razem": 0, "sprawdzalnych": 0, "zgodnych": 0, "sprzecznych": 0,
                "sprzecznych_dwa_odczyty": 0}
    a, b = pusty(), pusty()
    for klucz, v in wg_zrodla.items():
        cel = a if klucz.split("|", 1)[1] == partia else b
        for pole in cel:
            cel[pole] += v.get(pole, 0) or 0
    for cel in (a, b):
        cel["udzial_sprzecznych_procent"] = round(
            100.0 * cel["sprzecznych"] / cel["sprawdzalnych"], 2) if cel["sprawdzalnych"] else None
    return a, b


if __name__ == "__main__":
    main()
