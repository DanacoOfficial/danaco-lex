#!/usr/bin/env python3
"""Etap 7 — metryka biegu usuwania duplikatów WSA/NSA (zbiera liczby z etapów 0–6)."""
import json, shutil
P = "/danaco/uzytkownik/danaco-root/tmp/claude-1001/-danaco-projekty-danaco-lex/9d66e8af-8f01-4c15-8a85-2e5bd2b152a2/scratchpad/duplikaty-agent"
e4 = json.load(open(f"{P}/robocze/przed/etap4-podsumowanie.json"))
e3 = json.load(open(f"{P}/robocze/przed/etap3c-podsumowanie.json"))
po = json.load(open(f"{P}/robocze/po/etap3-podsumowanie.json"))
bil = json.load(open(f"{P}/wynik/bilans-przed-po.json"))
m = {
 "opis": "Fizyczne usunięcie duplikatów orzeczeń WSA i NSA (decyzja Operatora z 14.09.2026). Usunięte rekordy w koszu systemowym; mapa przepięć danaco_id i id z lex.db.",
 "data": "2026-09-14",
 "definicja_zastosowana": {
  "sad": "nazwa sądu z własnej treści (tytuł zrzutu, tabela portalu, początek sentencji); sprzeczność tylko gdy oba rekordy mają sąd z treści i są różne; nazwa rodzajowa WSA nie przeczy konkretnemu",
  "tresc": "korpus od znacznika Sentencji, bez nagłówka zrzutu i tez redakcyjnych, NFKC, małe litery, tylko litery i cyfry; identyczny skrót blake2b ALBO dokładny Jaccard szyngli 9-znakowych >= 0.95 ALBO kadłubek (<500 znaków treści, >=100 znaków korpusu) zawarty w całości w pełnej treści tej samej sprawy",
  "sprzecznosci_wykluczajace": ["data wydania z treści różna (kotwica/wiersz zrzutu/portal)", "data rozpoznania z treści różna", "rodzaj rozstrzygnięcia różny", "sygnatura własna różna (nagłówek treści; bez nagłówka — metryka kanału innego niż archiwum-danaco)", "brak wspólnej sygnatury (metryka albo nagłówek)", "kadłubek: data z nagłówka różna (wariant ścisły)"],
  "kandydaci": "grupy sygnatury (z nagłówka i z metryki, bez podziału na organ) + klasy identycznego skrótu + LSH MinHash 16x8, szacunek >= 0.80"
 },
 "precyzja": {
  "runda1": {"par": 307, "blednych": 4, "precyzja": 0.987, "bledy": ["773022 (korpus 'referendarz sądowy') przypięty do 3 różnych postanowień I SA/Bd 90/14", "2511009/2511013 NSA bez sygnatury — dwa różne postanowienia"], "zaostrzenie": "wspólna sygnatura wymagana; kadłubek >= 100 znaków korpusu i ścisła data z nagłówka"},
  "runda2": {"par": 303, "blednych": 0, "precyzja": 1.0, "warstwy": {"losowa": 200, "podobienstwo<1": 50, "rozne-katalogi-WSA-NSA": 25, "data-z-naglowka-rozna": 25, "kadlubek": 3}},
  "proba_ta_sama_sygnatura_nie_duplikat": {"par": 160, "roznych_dokumentow": 160},
  "proba_ta_sama_tresc_rozna_sygnatura": {"par": 100, "roznych_dokumentow": 100, "uwaga": "seryjne postanowienia w kolejnych sprawach tego samego dnia"}
 },
 "usuniete": {"razem": e4["usunietych"], "WSA": bil["tresc_WSA"]["usuniete"], "NSA": bil["tresc_NSA"]["usuniete"],
              "wedlug_organu_i_kanalu": {k.split("|",1)[1]: v for k, v in e4["liczniki"].items() if k.startswith("usuniety|")},
              "podstawa": {k.split("|",1)[1]: v for k, v in e4["liczniki"].items() if k.startswith("podstawa|")},
              "powod_wyboru_ocalalego": {k.split("|",1)[1]: v for k, v in e4["liczniki"].items() if k.startswith("powod|")},
              "ocalalych_przyjmujacych": e4["ocalalych_przyjmujacych"]},
 "przejete_do_ocalalych": {k.split("|",1)[1]: v for k, v in e4["liczniki"].items() if k.startswith("przejete|")} | {"data_nieprzejeta_sprzeczna_z_trescia": e4["liczniki"].get("data_nieprzejeta_sprzeczna_z_trescia_ocalalego", 0), "sad": 0, "wydzial": 0},
 "pozostawione_nie_duplikaty_przed_usunieciem": {k: v for k, v in e3.items() if not k.startswith("zmiana")},
 "bilans": {"tresc_WSA": bil["tresc_WSA"], "tresc_NSA": bil["tresc_NSA"], "wykaz_per_organ": bil["wykaz_per_organ"], "wykaz_wierszy": {"przed": 3027565, "po": 2554847}, "zgodnosc": bil["zgodnosc"]},
 "kontrola_koncowa": {"par_kandydatow": sum(v for k, v in po.items() if k.startswith("tor")), "duplikatow": sum(v for k, v in po.items() if k.startswith("tor") and "duplikat=True" in k), "rozklad": {k: v for k, v in po.items() if k.startswith("tor")}},
 "uwagi_do_decyzji_operatora": {
  "ocalale_w_pliku_innego_rocznika_po_przejeciu_daty": 93837,
  "pary_obciety_zrzut_archiwum_niekadlubek_pozostawione": 6266,
  "metryka_orzeczenia_wykaz_nieaktualna_dla_WSA_NSA": True,
  "inne_zbiory_z_danaco_id_do_przepiecia": ["naprawa/orzeczenia-wyzsze.jsonl", "naprawa/tezy-*.jsonl", "powiazania/", "galezie-orzeczen.jsonl.zst"]
 },
 "sciezki": {
  "mapa_przepiec": f"{P}/wynik/mapa-przepiec.jsonl",
  "kosz_usuniete": "/danaco/kosz/danaco-lex/duplikaty-WSA-NSA-20260914.jsonl.zst",
  "kosz_ocalale_przed_scaleniem": "/danaco/kosz/danaco-lex/duplikaty-WSA-NSA-20260914-ocalale-przed-scaleniem.jsonl.zst",
  "kosz_pliki_przed_zmiana": "/danaco/kosz/danaco-lex/duplikaty-WSA-NSA-20260914-pliki-przed-zmiana/",
  "kod": f"{P}/kod/", "dzienniki": f"{P}/dziennik/", "proby": f"{P}/wynik/"
 }
}
json.dump(m, open(f"{P}/wynik/METRYKA-duplikaty-WSA-NSA.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
shutil.copyfile(f"{P}/wynik/METRYKA-duplikaty-WSA-NSA.json", "/danaco/projekty/danaco-lex/zrodla/03-orzecznictwo/naprawy/METRYKA-duplikaty-WSA-NSA.json")
print(json.dumps(m["kontrola_koncowa"], ensure_ascii=False), m["przejete_do_ocalalych"])
