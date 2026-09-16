# Akty samorządów zawodowych — gałąź `SamorzadZaw`

Samorządy zawodowe nie wydają dziennika urzędowego, więc gałęzi nie da się nazwać
skrótem publikatora, jak `DzU`, `MP` czy `DzUrzMin`. Gałąź nosi skrót zbioru, a
samorząd jest podkatalogiem — wzorem `DzUrzWoj/<wojewodztwo>`. Nazwa pliku niesie
samorząd i organ, który akt podjął: `SamorzadZaw-nra-kza_2025_44.txt` to uchwała
nr 44 Krajowego Zjazdu Adwokatury z 2025 r. Oznaczenie czytane jest z nagłówka
samego aktu, nie z nazwy pliku na serwerze wydawcy — ta bywa przypadkowa i niesie
śmieci serwisu. Wzorzec sprawdza `kontrola/kontrola_skladu.py`.

## nra — Adwokatura

| | |
|---|---|
| Adres | https://www.adwokatura.pl/regulaminy/ |
| Pobrane | 48 dokumentów (stan 2026-09-16) |
| Postać u wydawcy | PDF z natywną warstwą tekstową |
| Postać u nas | czysty tekst; PDF nie jest przechowywany |
| Nazwa pliku | nazwa nadana przez wydawcę, zmienione samo rozszerzenie |
| Podział na katalogi | dział wydawcy, nie nasz |
| Licencja | wydawca nie deklaruje warunków ponownego wykorzystania |

Skrypt: `pozyskiwanie/korporacje/nra_pobierz.py`. Powtórne uruchomienie dobiera
tylko to, czego nie ma — plików istniejących nie rusza. PDF-y wydawcy nie są
przechowywane: mają natywną warstwę tekstową, więc obraz niczego nie dokłada.

## Rozpoznanie pozostałych samorządów (2026-09-16, sprawdzone żądaniem)

* **radcowie prawni (KIRP)** — zbiór aktów samorządu stoi za logowaniem
  (`bip.kirp.pl/kir/akty-prawne` przekierowuje na `bsrp.kirp.pl/login`).
  Publicznie dostępne są pojedyncze dokumenty, nie zbiór.
* **notariusze (KRN)** — `bip.krn.org.pl/akty-prawne` odpowiada HTTP 200, ale
  strona jest pusta: zero odnośników do dokumentów.
* **lekarze (NIL)** — `nil.org.pl/dokumenty`, rzędu 8,5 tys. dokumentów z lat
  1989–2026, z numerem i datą. Warstwa tekstowa w PDF-ach wydawcy to skan z
  OCR-em gubiącym polskie znaki, więc treść powstaje z własnego OCR.
* **aptekarze (NIA)** — `bip.nia.org.pl`, rzędu 150–250 plików. Ta sama wada
  i to samo rozwiązanie.

Dla obu skany PDF **zostają na dysku, poza składem** (`zrodla/90-poza-baza/`).
Są jedynym egzemplarzem obrazu: lepszy model OCR da kiedyś lepszy wynik tylko
wtedy, gdy obraz przetrwa. Do składu wchodzi wyłącznie tekst, i tylko taki, który
przeszedł sprawdzian jakości — próg udziału liter i obecność polskich znaków
diakrytycznych. Tekst poniżej progu nie wchodzi ani do składu, ani do bazy: idzie
na listę do przeglądu. Lepiej zostawić akt bez tekstu niż wpisać bełkot.

## Układy zbiorowe pracy

Rejestru nie ma i nie ma czego pobierać. Ustawa z 5 listopada 2025 r. o układach
zbiorowych pracy i porozumieniach zbiorowych (Dz.U. 2025 poz. 1661) każe ministrowi
utworzyć Krajową Ewidencję Układów Zbiorowych Pracy dopiero w terminie 2 lat od
wejścia w życie (art. 52 ust. 1), czyli do ok. 13 grudnia 2027 r. Nawet po
uruchomieniu w BIP mają być publikowane dane ewidencji **z wyłączeniem treści**
układu (art. 34 ust. 3), a samo odwzorowanie cyfrowe — na wniosek w trybie dostępu
do informacji publicznej (art. 32 ust. 2).

## Dlaczego źródła interpretacji podatkowych zostają jako `.json.gz`

Zasada „w repozytorium wyłącznie pliki tekstowe" dotyczy **składu**
`zrodla/00-tekst-jednolity`, nie katalogu źródeł surowych. Interpretacje z Eureki
leżą w `zrodla/90-poza-baza/interpretacje` jako nietknięty ładunek wydawcy wraz
z jego metadanymi i tak zostają — rozbicie ich na pliki tekstowe zdublowałoby
bazę i zgubiło metadane. Treść jest już w schemacie `interpretacje_budowa`.
Kolejny bieg niech nie uznaje tego za naruszenie.
