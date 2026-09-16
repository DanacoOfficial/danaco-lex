# Bieg tez Qwen3.5 — notatki robocze (15.09.2026 wieczór)

## Przebiegi

- Próba (proba-qwen35/): paczka 0001, Qwen3.5 vs Pan Paragraf, zestawienie `POROWNANIE-paczka-0001.md`.
- Bieg 1 (`stan.json`, pody 01–10, paczki 0002–0051): 8 podów komplet; 08 i 09 bez wyników (sterownik z CUDA 12.x
  za stary dla PyTorch cu130). Powtórka: pod 11 (ten sam zły host), pody 12–13 z `allowedCudaVersions: ["13.0"]` — komplet.
- Bieg 2 (`stan-bieg2.json`, pody 21–30, paczki 0052–0151, 10 na poda): pody 21–22 z generatorem w czuwaniu,
  23–30 ze starym (kończy się po paczkach — stan „czeka-bez-modelu”, dogranie uruchamia ponownie).
  DOLEJ 10 zapisany 21:43 → paczki 0152–0251. Kolejny DOLEJ dla biegu 2 ma zakres 0252–0351 (zarezerwowany).
- Bieg 3 (`stan-bieg3.json`, pody 31–40, paczki 0352–0451, `--auto-dolej 10`): 5×A100 1,59 USD/h, 5×H100 NVL 3,19 USD/h.
  Proces biegu 3 liczy następne numery globalnie (wszystkie stany + `ZAREZERWOWANE-DO`).
- Bieg 4 (`stan-bieg4.json`, pody 41–50, paczki 0452–0551, `--auto-dolej 10`), uruchomiony ok. 21:48 na polecenie
  Operatora. Przy 30 podach koszt ok. 60–70 USD/h wobec salda ok. 55 USD — strażnik salda w procesach biegów 3 i 4.

- Bieg 4b (`stan-bieg4b.json`, pody 44–50, paczki 0482–0551): 7 podów nie powstało w biegu 4 (brak kart A100/H100);
  ponowione z `--karty` rozszerzonym o RTX PRO 6000 Blackwell, H100 HBM3, H200 — wszystkie na RTX PRO 6000 (1,69 USD/h).

## Wektory tez v3

- Etykiety `etykiety-tezy3-v2.jsonl` (147 003 tezy, bez fragmentów uzasadnień; norma z rozbioru 132 048, surowa 4 259,
  bez normy 10 696), wektory policzone na CPU 92,8 min, kolekcja `lex_tezy_v3` zasilona 21:48 — 147 003 punkty,
  alias `tezy` nieprzestawiony (przedsionek).
- Zapytania kontrolne (`dzienniki/kontrola-lex-tezy-v3.log`): „art. 415 k.c.”, „art. 233 § 1 k.p.c.”, „art. 5 k.c.”,
  „art. 148 k.k.” — wszystkie 5 pierwszych wyników z właściwą normą (podobieństwo 0,73–0,82). „zachowek przedawnienie” —
  wyniki o przedawnieniu, bez zachowku: część tez z bazy AI to hasła tematyczne (np. „przedawnienie roszczeń o …”).

## Zdarzenia 21:52–21:56

- Plik DOLEJ jest wspólny dla wszystkich procesów sterujących — zapisany dla biegu 2 został przejęty przez proces biegu 4
  (pody 41–42 dostały 0552–0571). Plików DOLEJ więcej nie używać przy kilku procesach naraz.
- Pody 23–26, 28–30 zatrzymane z panelu RunPod przez Operatora (21:54:45–21:55:27), pody 36–40 i 43 zniknęły z konta.
  Proces `stan-bieg2-nowy.json` (21:54) dogrywał paczki zatrzymanym podom — połączenia zrywane. Nieprzerobione paczki
  spisuje `resztki.py` do `RESZTKI.txt`.

- `resztki.py` (21:57): 148 paczek bez wyników na podach zatrzymanych lub usuniętych (po odjęciu paczek podów
  działających). `rozdaj_resztki.py --na-pod 10` dogrywa je podom z generatorem w czuwaniu; rozdane w `ROZDANE.json`.
  Proces `stan-bieg2-nowy.json` dalej przydziela paczki podom usuniętym (np. pod 27: 0606–0615) — po rozdaniu
  ponowić `resztki.py`.

- RTX PRO 6000 Blackwell (pody 44–50): vLLM 0.29 przerywa start silnika błędem „FlashInfer requires GPUs with sm75
  or higher” (pod 48, 21:58:31). Próba obejścia na podzie 48: `VLLM_ATTENTION_BACKEND=TRITON_ATTN` (21:59).
  Druga próba na 48 padła na OOM — stary, zawieszony generator trzymał pamięć karty; w dzienniku także
  „SM 12.x requires CUDA >= 12.9” (torch widzi zdolność 12.0). `start_bieg.sh` ustawia Triton na Blackwell; pody
  44–47, 49, 50 uruchomione ponownie 22:01 z tą wersją, 48 pominięty (zawieszony proces). `rozdaj_resztki.py` pomija
  karty Blackwell do czasu potwierdzenia, że silnik na nich wstaje.
- 22:02 drugie rozdanie resztek (równolegle): 80 paczek na pody A100 w czuwaniu, 68 nierozdanych w `RESZTKI.txt`.
  Na Blackwell po restarcie vLLM wybiera FLASH_ATTN mimo `VLLM_ATTENTION_BACKEND=TRITON_ATTN`, wagi wczytane
  (ok. 37 GB) — wynik startu silnika do sprawdzenia.
- 22:03 Blackwell: silnik pada na OOM przy przechwytywaniu grafów CUDA (96 GB, udział 0,92). Generator czyta
  `DANACO_GPU_MEM` i `DANACO_EAGER`; `start_bieg.sh` na Blackwell ustawia eager i 0,85. Sprawdzone na atrapie.
  22:04 zatrzymane zawieszone generatory na 44–50 i start od nowa z tą wersją.
- 22:03 z konta zniknęły pody 31, 32, 33 (A100). Działają A100: 22, 34, 35, 41, 42.
- 22:05 Operator: „o 100 tys. za mało” — przyjęte jako zapas pracy. `zrodla/wyciag/tezy-paczki-v2/buduj_paczki_v3.py`
  buduje paczki 1001–2000 (ten sam układ, pule bez orzeczeń z paczek 0001–1000), dopisuje MANIFEST. Procesy sterujące
  mają `OSTATNIA_PACZKA = 1000` w pamięci — dla paczek powyżej 1000 potrzebny nowy proces albo `rozdaj_resztki.py`.
- 22:06 Blackwell po trybie eager nadal pada (OOM i „SM 12.x requires CUDA >= 12.9” — obraz runpod/pytorch ma
  CUDA 12.8). Pody 44–50 usunięte przez API (0 wyników, ok. 17 min × 7 × 1,69 USD/h). Na przyszłość: Blackwell tylko
  z obrazem CUDA ≥ 12.9 albo wcale.
- 22:06 bieg 5 (`stan-bieg5.json`, pody 51–57, paczki 0656–0725, `--auto-dolej 10`), karty A100/H100.
- 22:09 Operator usunął pody 35 i 51–57 oraz przerwał `buduj_paczki_v3.py` (zapisane pliki paczek 1001–ok. 1750,
  bez wpisów w MANIFEST — dopisanie następuje dopiero na końcu budowy). Zostały pody 34, 41, 42 (6,41 USD/h).
  Nowych podów i budowy paczek nie uruchamiam bez polecenia Operatora.

## Uwaga na numerację

Proces biegu 2 (uruchomiony 21:38) liczy numery wyłącznie ze swojego stanu. Dla biegu 2 wolny jest już tylko
jeden DOLEJ (0252–0351). Kolejne dogrania biegu 2 dopiero po jego przejęciu przez nowszy proces.

## Błędy procesu, które zostały poprawione

1. Start przez SSH blokował kanał (lista `cd && … &`) — polecenie w tle jako osobna instrukcja.
2. `pgrep -f` trafiał we własną linię polecenia — warunek na istnienie dziennika biegu.
3. Nazwa karty `NVIDIA H100 80GB HBM` spoza wyliczenia API — poprawne `HBM3`, lista sprawdzona ze specyfikacją.
4. Model wczytywany przy każdej paczce — jedno uruchomienie na wszystkie paczki poda.
5. Pody kasowane po skończeniu — zostają włączone (czuwanie), wyłączenie wyłącznie plikiem ZAKONCZ.
