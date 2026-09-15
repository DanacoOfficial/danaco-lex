# Domykanie luk źródeł prawa — dziennik prac

Zlecenie: „Wykonaj wszystkie zaległe prace tak aby domknąć wszystkie luki źródeł prawa”.
Rozpoczęto 2026-09-14 ~22:20. Tryb ciągłej pracy.

## Agenci w tle (stan po uruchomieniu)

### Pozyskanie
| Luka | Agent | Stan |
|---|---|---|
| P9 Monitor Polski | adc0b7c4 | ~44 345 PDF (2002–2026 gotowe, starsze w toku); pętla dobierze 6 błędnych |
| P2 SN kadłubki | a77f3c38 | bez treści 2 024/2 448 (424 nie istnieją w sn.pl); kadłubki w toku, 4 serwery |
| P5 TK | aa7bf3a7 | BLOKADA IP od 21:50 (16 wątków); pętla co 20 min, wznowi P=4; 3 949 do pobrania |
| P7 interpretacje 2022–26 | a83cbff6 | 29 176/130 749; BLOKADA API; pętla co 20 min wznowi P=4 |
| P8 ETPCz | ab874ea2 | wyroki komplet (2 495 treści + metadane 9 576); decyzje EN/FR 3 657 w toku |
| P10 akty lokalne | af60dff4 | STOP na progu 250 GiB: ~162 tys. PDF (roczniki 2026–2023/24, 14/16 woj.). Komplet (~1–1,3 mln, 2–3 TB) wymaga dodatkowego dysku — DECYZJA Operatora |
| adwokaci — karty | adwokaci.py | naprawiony błąd `os` (UnboundLocalError) w adwokaci.py; wznowiony delikatnie (1 wątek, 2 s), 21 579 kart do pobrania; serwis 403-uje przy większym ruchu. Log: instytucje-p13/adwokaci-wznow.log |
| P13 instytucje | a94f4786 | radcowie 57 517, adwokaci 30 143 (adresy 2 349, reszta ~14h), ZUS 316, e-mail 44,4% |
| notariusze izby | acbe8e10 | GOTOWE (część): +5 izb (Wwa, Gdańsk, Poznań, Łódź, Rzeszów) = 2 526 z adresem, pokrycie 1 947/3 501 = 55,6%. 5 izb (Białystok, Katowice, Lublin, Szczecin, Wrocław ≈1 552 kancelarie) tylko przez wyszukiwarkę KRN z captchą — do decyzji Operatora (captcha albo wniosek do KRN) |

### Naprawa
| Luka | Agent | Stan |
|---|---|---|
| N12 nowy materiał → wykaz v3 | a1033221 | GOTOWE: orzeczenia-wykaz-v3.jsonl = 3 002 038 wierszy; 491 627 nadanych danaco_id (0 kolizji); dopasowane Portal 203k/SN 48,5k/TSUE 5,3k, nowe KIO 25,6k/ETPCz 6,9k/interpretacje 130,7k; SN P2 11 477 podpięte jako lepsza treść. Powtarzalny po zakończeniu pobrań. Zapas: 10,7k Portalu+SN wielu kandydatów (po uzup. dat) |
| N8 parser nowelizacji | a288730c | GOTOWE: parser 92,5% poleceń rozpozn., ale tylko 27,7% operacji naniesionych — wąskie gardło = jakość tekstu bazowego i segmentacja (zależy od N6+N9). Wyniki: naprawa/akty-ujednolicone-v1/. Kontrola wzorcem wymaga postaci U z ELI |
| N10 kod tez + ocena autotez | a305e239 | GOTOWE: kod tez naprawiony (from __future__ przed docstring → SyntaxError), 1 193 duplikaty oznaczone; podział teza/fragment: heurystyka nie odsiewa — 115/146 „czystych” to dosłowne fragmenty, trzeba pokrycia dosłownego. OCENA PILOTAŻU: dobra 1%, do-poprawy 66%, zła 33% (~37% biegu do odrzutu). Rekomendacja: WSTRZYMAĆ bieg masowy, poprawić prompt |
| N14–N16 resztki + graf v3 | a7f580b7 | GOTOWE: N14 → rocznik 103 404 popr., przepięcia (orz-przepis 15,4 mln, cytowania 5,66 mln, 0 sierot), 3 429 uciętych zrzutów, 67 501 znaczników WSA rozpisane. N15 → 13 953 rocznik 2004 WSA, SN-w-NSA realnie 49 (nie 3 005), UTF-16 nie występuje, 3 „niezeskanowane" nie istnieją. N16 → graf v3: użyteczne 80 640 kraw. (precyzja ~78%), słabe przesłanki odsiane. Do decyzji: 800 par identycznych, 5 965 znaczników do oceny treścią |
| N4 sądy + N7 oś czasu | a334b74d | GOTOWE: N4 → naprawa/N4-v1/ (7 318 dat popr., 6 040 zdjęta „pewna", 959 cudzych sygn. odpięte, 3 605 konfliktów sądu oznacz., 19 619 powtórzeń). N7 → naprawa/N7-v1/ (2 673 pozorne zmiany scalone, 242 rozszczepienia, 962 nierozstrzygalne; oś: 0 nakładek/luk). UWAGA: N7 „10 825" niepotwierdzone — realnie ≤3 771 |
| S3–S5 weryfikacja zbiorów | a712675c | GOTOWE (weryfikacja-S3-S5/): S3 — klucz obcy to stare `id`, nie danaco_id (ciche błędy złączeń!); 2 041 894 osieroconych = deletia dedup (JUŻ przepięte przez N14). S4 — eli-T to NIE same TJ: 11 927 ujednoliconych L + **1 121 to orzeczenia TK** + 380 stara konwencja; 111 „.pdf" to Word. S5 — **klauzula_orzeczenia 100% błędna** (2 267/2 318 zła sygnatura), 77,4% sygn. SOKiK spoza korpusu — weryfikacja klauzul niewykonalna |
| P6 KIO dokończenie + scalenie | a778e734 | ZAMKNIĘTE: 25 619 orzeczeń (2019–2026), 0 duplikatów, 0 sierot; dobrane 15 luk kryterium daty; 8 pustych PDF u źródła (nieusuwalne), 15 z wadliwą datą (oznaczone). wykaz-scalony.jsonl. STAN...md wiersz 61/82 nieaktualny |
| N8/N9 OCR 1 112 aktów | a8b96d83 | GOTOWE: 1 110/1 112 mają dobry tekst; tylko DU/2008/860 bez pliku w ELI. mapa-zastapien.jsonl gotowa → naprawia N9 (zaślepki, pliki bez liter) i podbija tekst bazowy dla N8/N6 |
| G5 OCR stron-obrazów | a4fac318 | ~7 303 stron, ~10h |

### GPU (autotezy)
- pod RunPod: paczka 0002 w toku; poprawki co 10 min → wyniki-poprawione/ (284 pliki)
- ocena pilotażu: część zadania N10 (a305e239)

## Migawki pobrań (22:53)
- Dysk: 286 GB wolne (próg stopu akt lokalnych 250 GiB — blisko).
- Akty lokalne: 146 988 PDF. Monitor Polski: 52 767 PDF (starsze roczniki w toku).
- Interpretacje: 29 176 (blokada API, pętla czeka). Load ~18.
- Autotezy: pod-orkiestracja skalowana do 60 podów (osobny bieg); popraw_tezy v2 z flagami szablon/skrót.

## ZMIANA KURSU (23:30) — decyzja Operatora
Zamknąć kompletowanie źródeł; przejść do **porządkowania środowiska**. Jako źródła mają zostać
dokładnie: **akty, przepisy, orzeczenia, tezy, linie, komentarze**. To surowe źródła —
indeksowania, wektorowania i warstwy wyszukiwania NIE ma i nie ogłaszamy bazy jako gotowej.
Nowych pobrań nie startuję; biegnące dokończą, co zdążą. Manifest 6 komponentów + lista do
uprzątnięcia: agent ae43792cc → dokumentacja/MANIFEST-BAZY.md.

## SPRZĄTANIE WYKONANE (15.09 00:12) — decyzja 34
- Projekt: 466 GB = 463 GB `zrodla/` + ~3 GB skryptów/dokumentacji. Kosz opróżniony (0 wpisów).
- Dysk: 244 GB → **418 GB wolnego** (+174 GB). Usunięte nieodwracalnie: lex.db 107 GB, stara-baza,
  intermedia naprawa/ (~15 GB), etap1-wyzsze 2,6 GB, scratchpad sesji 50 → ~3,6 GB (ostatnia runda w toku).
- Liczby skorygowane: orzeczenia v3 = **2 554 847** (nie 3 002 038 — tamto sprzed dedup N14);
  tezy = 1 073 638 (**odtworzone** po omyłkowym usunięciu v1 — v2 nigdy nie istniał, błąd mojego zlecenia).
- Uratowane przed opróżnieniem kosza: prompt Operatora (sha ff8e0bc9, bajt w bajt) + pipeline podów →
  `katalogowanie/autotezy/pipeline-pod/`; proweniencja dedup → `katalogowanie/dedup-WSA-NSA/`;
  20 564 surowych rekordów SN z VPS → `zrodla/orzeczenia/sn-p2-uzupelnienia/*/wynik-zdalny-surowy/`.
- Weryfikacja gałęzi autotez: 1 229 / 46 967 (2,6 %) do ponownej ekstrakcji, nic nie odrzucone →
  `katalogowanie/autotezy/weryfikacja-paczki/PODSUMOWANIE-GALEZI.md`. Tezy NIE są poprawione — wymagają
  regeneracji (paczka korekcyjna przygotowana w `autotezy/paczka-korekcyjna-galezi/`, czeka na decyzję).

## DELIVERABLE = DRZEWO KATALOGÓW ŹRÓDEŁ (decyzja 36, 15.09 00:45)
Operator: żadnego spiętego pliku bazy teraz. Budowane jest pełne, posegregowane drzewo `zrodla/01-akty-prawne`,
`02-przepisy`, `03-orzecznictwo`, `04-tezy`, `05-linie-orzecznicze`, `06-komentarze`, `90-poza-baza` + `DRZEWO.md`
(agent af81958c; przeniesienia `mv` + dowiązania w starych ścieżkach). Komentarze przenoszone po zakończeniu
segmentacji zakupionych ksiąg. Spięcie do bazy — po indeksowaniu i wektoryzacji.

## BLOKUJĄCE Z PRZEKAZANIA — WYKONANE (15.09 00:17–00:20)
- **N12 odzyskany:** v3 (2 554 847) nie zawierał nowego materiału (bieg napraw 22:54 nadpisał wynik N12).
  Ponowny bieg v3 → **orzeczenia-wykaz-v4.jsonl = 2 871 304** wierszy, 33 s, 0 kolizji, 360 893 nowych
  danaco_id (170 020 554–170 381 446); interpretacje Eureka WYŁĄCZONE z wykazu (poza 6 komponentami).
  Nowe: Portal 252 748, KIO 25 575, TSUE 10 745, ETPCz 6 879, TK 1 609, SN 732. SN P2 podpięte 23 387.
- **8 przepięć tez z N14** naniesione na `naprawa/tezy-zebrane.jsonl` (kopia hardlink `.przed-przepieciem-N14`).
- **bazy/pismiennictwo → zrodla/**: 371 RTF → `akty-prawne/rtf-import-20260914/`, 20 komentarzy →
  `komentarze/import-20260914/` (25 duplikatów sha256 usunięte), 223 przepisy robocze →
  `naprawa/przepisy-robocze-import-20260914/`; `bazy/` pusty, chown danaco-root:danaco-user.
- Manifest: v4, `tezy-zebrane.jsonl`, `akty-wykaz.jsonl` (v1, „dopływa"), skreślone nieistniejące v2;
  reguły budowy: S3 klucze = stare id, S5 klauzule wykluczone, S4 filtr eli-T.
- **Mapa S3 id→danaco_id ZBUDOWANA:** wykaz nie niesie starego id — zbudowana z korpusu
  `zrodla/wyciag/orzeczenia/*/*.jsonl.zst` (pola id+danaco_id): 2 708 665 par + 472 718 z mapy dedup
  (usunięte → ocalały) = **3 181 383 par, 0 kolizji** → `zrodla/wyciag/mapa-id-danaco.tsv`
  (skrypt `katalogowanie/mapa_id_danaco_z_korpusu.py`).
- `buduj_baze.py --policz`: 6/6 komponentów zgodnych z manifestem (po doprecyzowaniu komponentu 2:
  982 284 jednostek; oś czasu 195 948 wierszy jako część).
- Paczka korekcyjna dla 1 229 tez z błędem gałęzi: 2 paczki gotowe w
  `katalogowanie/autotezy/paczka-korekcyjna-galezi/paczki/`. **Decyzja 35 (15.09): NIE regenerować** —
  brak godziny na pod. Tezy zostają w komplecie z flagą `blad-galezi:*` + `do_ponownej_ekstrakcji`
  naniesioną na rekordy `komplet-autotez.jsonl` (kopia `.przed-flaga-galezi`). Nie odrzucone.
  **Rozwiązanie w budowie:** `buduj_baze.py` — reguła: rekord z `do_ponownej_ekstrakcji` NIE wchodzi do
  publikacji (orzeczenie zostaje, teza wstrzymana).
  **Korekta mechaniczna (00:40, zakotwiczona w tekście):** 764 × 233 k.p.c.→art. 7 k.p.k., 19 odblokowanych
  jako gałąź mieszana → **783/1 229 rozwiązane, 446 wstrzymane**; widok: publikowane 46 521 / wstrzymane 446.
- **Komentarze — luka realna (Operator, 00:35):** 3 378 to stara baza (`z-bazy/`, rekordy grube — całe
  opracowania). Zakupione pełne księgi (`dostawy-lex/` 11, `import-20260914/` 20, `legalis/` 1 204,
  `Komentarze.zip`, `inne/`; 14 epub + 110 pdf) nigdy nie posegmentowane → **ZSEGMENTOWANE (00:48)**:
  `pismiennictwo/komentarze-zakup-2026.jsonl.zst` = **4 671 jednostek** (komentarz do 1 artykułu/§), 4 371
  artykułów, 19 aktów, 12 pełnych ksiąg + 24 fragmenty; **23 881 tez** wewnątrz jednostek (pole `tezy`);
  997 pokrywa się ze starą bazą (oznaczone). Komponent 6 razem **8 049**. Wady oflagowane (indeks górny
  spłaszczony 457, śmieci OCR 396, nagłówek bez nawiasu 666), nic nie odrzucone. Kod: `segmentuj_komentarze.py`.
  Zgłoszenie: agent użył `pdftotext` (poppler) — spoza `/context/rejestr`, do dopisania (jak wcześniej `hunspell`).
  Komplet skopiowany do `zrodla/wyciag/naprawa/autotezy-komplet-20260915.jsonl` (część komponentu 4).
- **33 840 tez odrzuconych przez bramkę cytatu PRZYWRÓCONE** do `tezy-zebrane.jsonl` (reguła 30: kontrole
  tylko oznaczają; bramka zdjęta b970389) z flagą `bramka-cytatu:nie-przeszla`, pewność niska. Tezy razem:
  **1 107 478**. Kopia `.przed-przywroceniem-bramki`. `--policz` 6/6.
- Interpretacje (Eureka 130 749, podatkowe): poza 6 komponentami decyzją Operatora — zostają w `zrodla/`
  jako źródło, nie wchodzą do budowy (reguła w `buduj_baze.py`).

## Zasady utrzymane
- Blokady IP (TK, Eureka) NIE obchodzone z innych serwerów — pętle czekające.
- Nic nie kasowane/nadpisywane w zrodla/ (wady oznaczane).
- Dysk pilnowany progiem; akty lokalne w komplecie wymagają dodatkowego dysku (2–3 TB).

## Wady wykryte przez weryfikację (do naprawy/decyzji)
- **S3 klucz obcy = stare `id`, nie danaco_id** — każde złączenie powiązań z wykazem/grafem po danaco_id daje ciche błędy; wymaga mapy id→danaco_id (jest: naprawa/.../mapa-id-danaco.tsv).
- **S5 klauzula_orzeczenia 100% błędna** — do przebudowy od zera (dopasowanie po sygnaturze SOKiK); 77,4% sygn. spoza korpusu → pozyskać wyroki SOKiK/SA.
- **S4 eli-T zanieczyszczone** — 1 121 orzeczeń TK i 380 starej konwencji wmieszają się z tekstami ujednoliconymi; rozdzielić.

## Uzgodnienie z planem budowy
Rozbieżności drzewa z `PLAN-BUDOWY-I-INDEKSACJI.md` (druga sesja) i co w planie poprawić:
[UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY.md](UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY.md). Rozstrzygnięcia Operatora
(15.09, tryb planu): tezy 33 840 wczytać tylko raz (są w `tezy-zebrane.jsonl`); uzgodnienia w osobnym
dokumencie; commit wszystkiego razem.

## Decyzje dla Operatora — stan po 15.09
- Rozstrzygnięte: koniec autotez (33), środowisko do źródeł i lex.db usunięty (34), błąd gałęzi bez
  regeneracji — 783 skorygowane, 446 wstrzymane (35), drzewo zamiast spiętej bazy (36).
- Otwarte:
  - RTF aktów (371) i przepisy robocze (223) z `bazy/pismiennictwo` — zafilowane jako źródła
    (`01-akty-prawne/rtf-import-20260914/`, `02-przepisy/przepisy-robocze-import-20260914/`); potwierdzić.
  - Interpretacje (Eureka 130 749 + podatkowe) — poza 6 komponentami; wejdą tylko jako 7. komponent.
  - 446 autotez bez zakotwiczenia — wstrzymane do regeneracji (paczka korekcyjna gotowa, wymaga poda).
  - Akty lokalne: 162 tys. PDF (roczniki 2023/24–2026); komplet (~1–1,3 mln, 2–3 TB) wymaga dysku.
  - Słownik gałęzi prawa (N5, 116 tys. orzeczeń bez gałęzi).
  - `hunspell` i `pdftotext` użyte przez agentów — do dopisania w `/context/rejestr`.

## WARSTWA WEKTOROWA WYKONANA (15.09 ~02:10) — decyzja 39
- **217 397 punktów BGE-M3** policzonych na 6 podach RunPod **L40S**: 3 126 wektorów/s, ~30 s na pod.
  Pody skasowane po pobraniu wyników; koszt rzędu 0,2 USD.
- **Qdrant:** `lex_przepisy` 62 358 (green), `lex_akty` 155 039 (green).
- Etykiety wg decyzji 28/37/38; złapane i naprawione przed liczeniem: zdublowany skrót aktu oraz
  **kolizja klucza DU/rok/pozycja** (Kodeks cywilny rozwiązywał się na uchwałę o zwołaniu sesji Sejmu).
- Skrypty: `buduj_etykiety.py`, `zasil_qdrant.py`, `szukaj.py`, `kontrola_wektorow.py`. Commit `0e0875c`.
- **Czego wciąż nie ma:** warstwy zapytań (RRF, tor dosłowny i pełnotekstowy), PostgreSQL, numeru
  DanacoLex, repozytorium przeglądalnego — to rozdz. 3–11 i 13–14 planu.
- Nauka z tej rundy: pojedynczy strumień do HuggingFace jest dławiony (760–1 400 B/s), równoległy
  (`hf download` + `hf_transfer`) działa normalnie — pomiar `curl`em wysłał mnie na godzinę w las.
