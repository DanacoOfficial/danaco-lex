---
name: PRZEKAZANIE-SESJI
description: Przekazanie dla nowej sesji Danaco LEX — gdzie jesteśmy, co trwa, co zrobić dalej, jakie decyzje otwarte
product: Danaco LEX
version: 1.0.0
date: 15.09.2026
mark: przekazanie — przeczytaj to najpierw, potem pliki z sekcji „Najpierw przeczytaj"
---

# Przekazanie sesji — Danaco LEX (15.09.2026 ~02:40)

## Najpierw przeczytaj (w tej kolejności)
1. `dokumentacja/STAN-AGENTOW-I-ZADAN.md` — co działa w tle TERAZ, logi, decyzje otwarte.
2. `dokumentacja/STAN-BUDOWY.md` — tablica sąsiedniej sesji budującej bazę (jej domena, nie ruszać).
3. `dokumentacja/DECYZJE-OPERATORA.md` — decyzje 1–36 (wiążące).
4. `dokumentacja/NAPRAWY-DANYCH-BACKLOG.md` — 7 zaległych napraw z gotowymi poleceniami.
5. `dokumentacja/UZGODNIENIA-DRZEWO-A-PLAN-BUDOWY.md` — ścieżki kanoniczne, reguły S3/S4/S5.
6. `zrodla/DRZEWO.md` — układ drzewa źródeł.

## Gdzie jesteśmy
- **Źródła: drzewo gotowe** (decyzja 36 — na tym etapie NIE budujemy spiętego pliku bazy; drzewo katalogów).
  `zrodla/01-akty-prawne 02-przepisy 03-orzecznictwo 04-tezy 05-linie-orzecznicze 06-komentarze 90-poza-baza`.
  Stare ścieżki `zrodla/wyciag/...` to dowiązania (0 zerwanych). Kontrola: `python3 katalogowanie/buduj_baze.py --policz` → 6/6.
- **6 komponentów (rekordów):** akty 155 039 (tekst dopływa) · przepisy 982 284 (+ oś czasu 195 948) ·
  orzeczenia **v4 = 2 871 304** · tezy **1 107 478** (+ autotezy z podów 46 967, 446 wstrzymanych) ·
  linie 1 115 · komentarze **8 049** (3 378 stara baza + 4 671 z 12 zakupionych ksiąg).
- **Budowa bazy trwa** w SĄSIEDNIEJ sesji (PostgreSQL 18 + Qdrant): patrz `STAN-BUDOWY.md`. Nie wchodzić w
  `baza/ bazy/ uslugi/`. Wektory już policzone (bge-m3: lex_przepisy 56 742, lex_akty 155 039).
- **Środowisko posprzątane:** dysk ~414 GB wolnego, kosz pusty/mały; usunięto starą bazę lex.db (decyzja 34).

## Co trwa w tle (sprawdź logi, nie uruchamiaj drugi raz)
- **SOKiK/SA do klauzul** (S5): v2 zbudowana — `zrodla/90-poza-baza/klauzule/klauzula_orzeczenia-v2.jsonl`
  (7 463; dopasowane ~1 060, brak ~4 135). **XVII AmC I instancji niedostępne publicznie** — dalsze wyroki
  tylko wnioskiem do SOKiK (decyzja Operatora). Ogon pobierania dobiega; po nim `03_zbuduj_v2.py` raz jeszcze.
- **Kontrola słownika gałęzi: ZAKOŃCZONA — NIE zatwierdzony.** Werdykt „uwagi": to dobra taksonomia, ale
  nie słownik wykonawczy (pokrywa ~16 % luki, brak mapy organ→gałąź = 62 % sygnału, 57/465 kodów, metryki
  z innej migawki). Realna luka bez gałęzi w v4 = **381 782** (nie 116 019). Do dopracowania — backlog #1.
- **adwokaci P13**: `katalogowanie/instytucje-p13/adwokaci-wznow.log` (poza zakresem budowy).

## Do zrobienia dalej
1. **4 pody RunPod — czeka na decyzję o zadaniu.** Klucz: `/danaco/uzytkownik/danaco-root/.config/runpod-key`
   (600, poza repo — **rotować**, był w czacie). Operator: „uruchom 4 pody"+„rob co trzeba", ale zadania
   nie wskazał ([brak preferencji]). Warianty: (1) regeneracja 446 autotez — paczka gotowa
   `katalogowanie/autotezy/paczka-korekcyjna-galezi/`; (2) wektory kolejnej warstwy; (3) pełny bieg autotez.
   Pipeline: `katalogowanie/autotezy/pipeline-pod/`. NIE uruchamiać bez wskazania zadania (koszt GPU).
2. **Po zakończeniu budowy** — naprawy z backlogu w kolejności: #4 mapa zastąpień → `akty-tekst-v3`;
   #2 pełna segmentacja przepisów (982 284); #3 ponowny parser nowelizacji. (#5 wydzielenie TK z eli-T — zrobione 15.09 03:34.)
3. **eli-T**: rozstrzygnięte — liczy się rejestr ELI (organ wydający + tytuł), nie sufiks nazwy ani postać ELI. **1 725 orzeczeń TK, 93 stara konwencja, 11 626 tekstów ujednoliconych**; wydzielone. Otwarte: poz. 5a backlogu — 318 aktów w bazie ma za tekst wyrok TK, bo filtr ładowacza nie zna 320 orzeczeń o sufiksie `L`.

## Decyzje Operatora — otwarte
- **Słownik gałęzi** (#1) — zatwierdzenie po kontroli (patrz wyżej; delegowane mi warunkowo).
- **446 autotez** (#7) — regeneracja wymaga uchylenia decyzji 33 + poda (wariant 1 z pkt 1).
- **Akty lokalne** — komplet (~1–1,3 mln, 2–3 TB) wymaga dodatkowego dysku; mamy 162 tys. (roczniki 2023/24–2026).
- **Interpretacje** (Eureka 130 749 + podatkowe) — poza 6 komponentami; ewentualny 7. komponent.

## Reguły wiążące (nie łamać)
- Nic nie kasować w `zrodla/` (wady oznaczać); wyjątki: decyzja 29 (dedup WSA/NSA) i 34 (opróżnienie starej bazy).
- Nic na dysk systemowy (decyzja 18). Nie pobierać bez zgody Operatora (decyzja 8).
- Blokady serwisów (TK, Eureka, SOKiK) NIE obchodzić z innych serwerów — pętle czekające.
- Klucz obcy powiązań/grafu = stare `id` → złączać przez `zrodla/03-orzecznictwo/mapa-id-danaco.tsv` (3 181 383 par).
- Tezy wczytywać RAZ (33 840 już w `tezy-zebrane.jsonl`); `klauzula_orzeczenia` v1 błędna — używać v2; eli-T filtrować.
- Sekret RunPod nigdy do czatu/gita/logów.

Danaco Core CRS v1.1.0 / © Danaco Holding Group
