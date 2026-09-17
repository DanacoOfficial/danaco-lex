"""Etap 1 i 3 gałęzi wersjonowania: oś czasu na poziomie AKTU.

Z rejestru ELI składamy dla każdego łańcucha aktu ciąg wersji: wersja 1 od wejścia
w życie tekstu pierwotnego, każda następna od dnia skutku kolejnej nowelizacji,
ostatnia zamknięta datą uchylenia albo otwarta. Punkty cięcia biorą się z krawędzi
„Akty zmieniające", bo tylko one niosą datę skutku zmiany dla opisywanego aktu —
pola entryIntoForce i repealDate opisują wyłącznie początek i koniec całego aktu.

Wynik: zrodla/wyciag/naprawa/akty-wersje.jsonl, wiersz na wersję.
"""

import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import reguly_osi_czasu as reg

KATALOG_WYNIKU = "/danaco/projekty/danaco-lex/zrodla/wyciag/naprawa"
PLIK_WERSJE = os.path.join(KATALOG_WYNIKU, "akty-wersje.jsonl")
PLIK_METRYKA = os.path.join(KATALOG_WYNIKU, "METRYKA-akty-wersje.json")
PLIK_AKTY_ZRODLO = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty/akty_zrodlo.0001.jsonl.zst"
PLIK_AKTY = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty/akty.0001.jsonl.zst"

# Status z rejestru, który oznacza, że akt przestał obowiązywać. Potrzebny, by odróżnić
# „brak daty końca, bo akt nadal obowiązuje" od „brak daty końca, choć akt już nie
# obowiązuje" — to drugie jest luką materiału i musi dostać jawny powód.
STATUSY_WYGASZONE = {
    "uchylony", "uznany za uchylony", "uchylony wykazem", "wygaśnięcie aktu",
    "nieobowiązujący - uchylona podstawa prawna", "brak mocy prawnej",
    "nieobowiązujący - przyczyna nieustalona", "akt jednorazowy",
}


def dzien_wczesniej(iso):
    d = datetime.date.fromisoformat(iso) - datetime.timedelta(days=1)
    return d.isoformat()


def czytaj_zst_jsonl(sciezka):
    """Czyta skompresowany JSONL bajtami i dzieli po b"\\n".

    Nie używamy splitlines(): łamie także na U+0085 i U+2028, które występują w tytułach
    aktów przeniesionych ze skanów i rozrywają wiersz JSON w połowie.
    """
    import subprocess
    proc = subprocess.Popen(["zstd", "-dc", sciezka], stdout=subprocess.PIPE)
    reszta = b""
    for kawalek in iter(lambda: proc.stdout.read(1 << 20), b""):
        reszta += kawalek
        czesci = reszta.split(b"\n")
        reszta = czesci.pop()
        for w in czesci:
            if w.strip():
                yield json.loads(w.decode("utf-8"))
    if reszta.strip():
        yield json.loads(reszta.decode("utf-8"))
    proc.stdout.close()
    proc.wait()


RE_SKROT_JAK_ELI = __import__("re").compile(r"^(?:DU|MP)/\d{4}/\d+$")
PLIK_TJ_POWIAZANIA = "/danaco/projekty/danaco-lex/zrodla/01-akty-prawne/wykaz/akty/akty_tj_powiazania.0001.jsonl.zst"


def wczytaj_skroty():
    """eli -> skrót repozytorium.

    Repozytorium trzyma ten sam akt pod dwoma nazwami: mnemonicznym skrótem („KK") oraz
    samym adresem ELI. Pierwszeństwo ma mnemonik, bo tylko on jest tożsamością nadaną
    przez repozytorium; adres ELI mamy już w polu eli_lancucha i powtarzanie go w polu
    skrot nie niosłoby żadnej informacji.
    """
    mapa = {}
    for w in czytaj_zst_jsonl(PLIK_AKTY_ZRODLO):
        eli, skrot = w.get("eli"), w.get("skrot")
        if not (eli and skrot):
            continue
        if eli not in mapa or (RE_SKROT_JAK_ELI.match(mapa[eli]) and not RE_SKROT_JAK_ELI.match(skrot)):
            mapa[eli] = skrot
    for w in czytaj_zst_jsonl(PLIK_TJ_POWIAZANIA):
        eli, skrot = w.get("eli_macierzysty"), w.get("skrot_macierzysty")
        if eli and skrot and (eli not in mapa or RE_SKROT_JAK_ELI.match(mapa[eli])):
            if not RE_SKROT_JAK_ELI.match(skrot):
                mapa[eli] = skrot
    return mapa


def zbierz_krawedzie(rejestr, glowa, kopie):
    """Zbiera z głowy łańcucha i z jego kopii tekstu jednolitego wszystkie krawędzie
    niosące datę. Kopie dokładamy, bo nowelizacje ogłoszone po tekście jednolitym bywają
    zapisane wyłącznie przy obwieszczeniu, jako „Nowelizacje po tekście jednolitym"."""
    zmiany = {}
    konce = []
    for eli in [glowa] + list(kopie):
        ref = (rejestr.get(eli) or {}).get("references") or {}
        for klucz in (reg.KRAWEDZ_ZMIENIAJACE, reg.KRAWEDZ_NOWELIZACJE_PO_TJ):
            for k in ref.get(klucz) or []:
                data = reg.data_poprawna(k.get("date"))
                cel = k.get("id")
                if data and cel:
                    zmiany.setdefault(data, set()).add(cel)
        for klucz in (reg.KRAWEDZ_UCHYLAJACE, reg.KRAWEDZ_UCHYLENIA_Z):
            for k in ref.get(klucz) or []:
                data = reg.data_poprawna(k.get("date"))
                if data:
                    konce.append((data, k.get("id"), klucz))
    return zmiany, konce


def ustal_poczatek(wpis):
    for pole, etykieta, pewnosc in (
        ("entryIntoForce", "ELI:entryIntoForce", "wysoka"),
        ("validFrom", "ELI:validFrom", "wysoka"),
        ("promulgation", "ELI:promulgation", "srednia"),
        ("announcementDate", "ELI:announcementDate", "srednia"),
    ):
        data = reg.data_poprawna(wpis.get(pole))
        if data:
            return data, etykieta, pewnosc
    return None, None, "brak"


def ustal_koniec(wpis, konce):
    data = reg.data_poprawna(wpis.get("repealDate"))
    if data:
        return data, "ELI:repealDate", "wysoka"
    data = reg.data_poprawna(wpis.get("expirationDate"))
    if data:
        return data, "ELI:expirationDate", "wysoka"
    if konce:
        najwczesniejszy = min(konce)
        return najwczesniejszy[0], "ELI:references:" + najwczesniejszy[2], "srednia"
    return None, None, "brak"


def main():
    os.makedirs(KATALOG_WYNIKU, exist_ok=True)
    rejestr = reg.wczytaj_rejestr()
    do_macierzystego, kopie_tj = reg.zbuduj_mape_lancuchow(rejestr)
    skroty = wczytaj_skroty()

    licznik = {
        "wpisow_rejestru": len(rejestr),
        "kopii_tekstu_jednolitego": len(do_macierzystego),
        "lancuchow": 0,
        "wersji": 0,
        "lancuchow_ze_skrotem_repozytorium": 0,
        "os_kompletna": 0,
        "os_czesciowa": 0,
        "os_brak": 0,
        "poczatek_wysoka": 0,
        "poczatek_srednia": 0,
        "poczatek_brak": 0,
        "koniec_wysoka": 0,
        "koniec_srednia": 0,
        "koniec_brak_akt_obowiazuje": 0,
        "koniec_brak_akt_wygaszony": 0,
        "zmian_przed_wejsciem_w_zycie": 0,
        "zmian_po_uchyleniu": 0,
        "krawedzi_zmiany_bez_daty": 0,
        "lancuchow_z_wieloma_wersjami": 0,
        "najdluzszy_lancuch_wersji": 0,
        "najdluzszy_lancuch_eli": None,
    }
    powody_braku = {}

    with open(PLIK_WERSJE, "w", encoding="utf-8") as wy:
        for eli, wpis in rejestr.items():
            if eli in do_macierzystego:
                continue
            licznik["lancuchow"] += 1
            kopie = kopie_tj.get(eli, [])
            skrot = skroty.get(eli)
            if skrot:
                licznik["lancuchow_ze_skrotem_repozytorium"] += 1

            for k in ((wpis.get("references") or {}).get(reg.KRAWEDZ_ZMIENIAJACE) or []):
                if not reg.data_poprawna(k.get("date")):
                    licznik["krawedzi_zmiany_bez_daty"] += 1

            zmiany, konce = zbierz_krawedzie(rejestr, eli, kopie)
            poczatek, zr_pocz, pew_pocz = ustal_poczatek(wpis)
            koniec, zr_kon, pew_kon = ustal_koniec(wpis, konce)
            status = wpis.get("status")
            wygaszony = status in STATUSY_WYGASZONE or wpis.get("inForce") == "NOT_IN_FORCE"

            licznik["poczatek_" + ("wysoka" if pew_pocz == "wysoka" else "srednia" if pew_pocz == "srednia" else "brak")] += 1
            if pew_kon == "wysoka":
                licznik["koniec_wysoka"] += 1
            elif pew_kon == "srednia":
                licznik["koniec_srednia"] += 1
            elif wygaszony:
                licznik["koniec_brak_akt_wygaszony"] += 1
            else:
                licznik["koniec_brak_akt_obowiazuje"] += 1

            # Daty tekstów jednolitych łańcucha — dla każdej wersji wskazujemy ostatnie
            # obwieszczenie ogłoszone przed jej początkiem. To nie jest data wersji, tylko
            # wskazanie, w którym dokumencie szukać brzmienia z tego okresu.
            tj = []
            for kopia in kopie:
                w2 = rejestr.get(kopia) or {}
                d = reg.data_poprawna(w2.get("announcementDate")) or reg.data_poprawna(w2.get("promulgation"))
                if d:
                    tj.append((d, kopia))
            tj.sort()

            if poczatek is None:
                powod = "rejestr ELI bez entryIntoForce, validFrom, promulgation i announcementDate"
                powody_braku[powod] = powody_braku.get(powod, 0) + 1
                licznik["os_brak"] += 1
                licznik["wersji"] += 1
                wy.write(json.dumps({
                    "eli_lancucha": eli, "skrot": skrot, "wersja_nr": 1,
                    "obowiazuje_od": None, "obowiazuje_do": koniec,
                    "podstawa_zmiany": "brak daty początkowej", "akt_zmieniajacy": [],
                    "zrodlo_daty": None, "pewnosc": "brak",
                    "tytul": wpis.get("title"), "typ": wpis.get("type"),
                    "status_rejestru": status, "publikator": wpis.get("displayAddress"),
                    "tj_biezacy": None, "kopii_tj": len(kopie),
                    "zmian_w_lancuchu": len(zmiany),
                    "powod": powod,
                }, ensure_ascii=False) + "\n")
                continue

            punkty = sorted(d for d in zmiany if d > poczatek and (koniec is None or d <= koniec))
            licznik["zmian_przed_wejsciem_w_zycie"] += sum(1 for d in zmiany if d <= poczatek)
            licznik["zmian_po_uchyleniu"] += sum(1 for d in zmiany if koniec is not None and d > koniec)

            granice = [poczatek] + punkty
            if len(granice) > 1:
                licznik["lancuchow_z_wieloma_wersjami"] += 1
            if len(granice) > licznik["najdluzszy_lancuch_wersji"]:
                licznik["najdluzszy_lancuch_wersji"] = len(granice)
                licznik["najdluzszy_lancuch_eli"] = eli

            # Oś kompletna: początek z pola wprost deklarującego wejście w życie oraz
            # domknięty koniec albo akt nadal obowiązujący. Oś częściowa: początek
            # wyprowadzony z ogłoszenia albo akt wygaszony bez daty wygaśnięcia.
            if pew_pocz == "wysoka" and (pew_kon == "wysoka" or not wygaszony):
                licznik["os_kompletna"] += 1
            else:
                licznik["os_czesciowa"] += 1

            for nr, od in enumerate(granice, start=1):
                do = dzien_wczesniej(granice[nr]) if nr < len(granice) else koniec
                if do is not None and do < od:
                    # Dwie nowelizacje tego samego dnia albo uchylenie w dniu wejścia
                    # w życie — wersja zerowej długości. Zapisujemy od=do, nie ujemną.
                    do = od
                biezacy_tj = None
                for d, kopia in tj:
                    if d <= od:
                        biezacy_tj = kopia
                    else:
                        break
                wiersz = {
                    "eli_lancucha": eli,
                    "skrot": skrot,
                    "wersja_nr": nr,
                    "obowiazuje_od": od,
                    "obowiazuje_do": do,
                    "podstawa_zmiany": "tekst pierwotny" if nr == 1 else "nowelizacja",
                    "akt_zmieniajacy": sorted(zmiany.get(od, [])) if nr > 1 else [],
                    "zrodlo_daty": zr_pocz if nr == 1 else "ELI:references:" + reg.KRAWEDZ_ZMIENIAJACE,
                    "pewnosc": pew_pocz if nr == 1 else "wysoka",
                    "tytul": wpis.get("title"),
                    "typ": wpis.get("type"),
                    "status_rejestru": status,
                    "publikator": wpis.get("displayAddress"),
                    "tj_biezacy": biezacy_tj,
                    "kopii_tj": len(kopie),
                    "zmian_w_lancuchu": len(punkty),
                }
                if nr == len(granice):
                    if koniec:
                        wiersz["powod_konca"] = zr_kon
                    elif wygaszony:
                        wiersz["powod_konca"] = "status %s, rejestr bez daty zakończenia" % status
                    else:
                        wiersz["powod_konca"] = "wersja otwarta — akt obowiązuje"
                licznik["wersji"] += 1
                wy.write(json.dumps(wiersz, ensure_ascii=False) + "\n")

    licznik["powody_braku_osi"] = powody_braku
    with open(PLIK_METRYKA, "w", encoding="utf-8") as f:
        json.dump(licznik, f, ensure_ascii=False, indent=1)
    print(json.dumps(licznik, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
