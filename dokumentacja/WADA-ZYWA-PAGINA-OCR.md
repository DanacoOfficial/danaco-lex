# Żywa pagina dziennika wklejona w treść aktu — wada wydobycia tekstu

Ustalone: 2026-09-16, na prawie miejscowym. **Dotyczy całej bazy, nie jednego obszaru.**
Ta sama wada wyszła tego dnia na aktach centralnych, gdzie OCR skanów dwułamowych
rozsypuje kolejność czytania i psuje numerację jednostek.

## Na czym polega

Skład PDF-a powtarza na każdej stronie żywą paginę dziennika urzędowego. Wydobycie
tekstu bierze ją za treść i wkleja w środek przepisu. OCR dodatkowo gubi w niej litery,
bo pagina jest drobna i stoi przy krawędzi strony:

```
…w Dzienniku Urzędowym Województwa Dolnośląskiego. Przewodnicząca Rady Miejskiej:
Bogusława Potocka Dz enn k U zędowy Wo ewódz wa Do noś ąsk ego – 30 – Poz 35 Za ączn k…
```

`Dziennik Urzędowy Województwa Dolnośląskiego` zamienia się w `Dz enn k U zędowy
Wo ewódz wa Do noś ąsk ego`, a `Załącznik` w `Za ączn k`.

## Dlaczego to boli

Nagłówek załącznika przestaje być rozpoznawalny, więc **granica części normatywnej
przepada**. Ostatni paragraf aktu wchłania cały załącznik — w prawie miejscowym dawało
to jednostki po 60–90 tysięcy znaków, brane potem za tabelę wziętą za treść przepisu.

Powód odkładany do kolejki mówił „jednostka dłuższa niż próg — tabela wzięta za treść",
co kierowało pracę na rozpoznawanie tabel. To był fałszywy trop: próg długości jest
objawem, przyczyną jest zgubiona granica załącznika.

## Pomiar

Próbka 1000 aktów prawa miejscowego odłożonych z tym powodem: żywa pagina w treści
w **100 %** przypadków. W 43 % segmentator nie znalazł ani jednej granicy załącznika.

## Co z tym zrobiono

`baza/segmentacja/lokalne_jednostki.py` odsiewa przed rozbiorem żywą paginę i stopkę
strony (`WZ_ZYWA_PAGINA`, `WZ_STOPKA_STRONY`) oraz rozpoznaje nagłówek załącznika
w postaci nadgryzionej przez OCR (`WZ_ZALACZNIK_OCR`). Zysk zmierzony na tej samej
próbce: **2,1 %** — za mało, żeby uznać sprawę za zamkniętą, ale reguła jest poprawna
i została w kodzie, bo pagina nigdy nie jest treścią przepisu.

## Gdzie naprawdę leży rozwiązanie

**Po stronie wydobycia tekstu, nie segmentatora.** Segmentator sprząta po wadzie, której
nie powinien dostać. Właściwe naprawy, w kolejności skuteczności:

1. Odcinać żywą paginę przy wydobyciu z PDF-a — pagina ma stałe położenie na stronie,
   więc obcięcie marginesu góra/dół załatwia ją bez zgadywania po treści.
2. Dla skanów dwułamowych wymusić kolejność czytania po łamach, zanim pójdą do OCR-u.
3. Dopiero na końcu reguły tekstowe takie jak te w segmentatorze.

Dopóki punkt 1 nie jest zrobiony, każdy kolejny obszar bazy dostanie tę samą wadę.

## Czego nie próbować od nowa

- **Rozpoznawania tabel po strukturze wiersza** — sprawdzone, to nie jest przyczyna.
- **Ucinania korpusu na podpisie organu** — sprawdzone na 1000 aktach, zysk 1,9 %
  wobec 2,1 % bez tej reguły, czyli żaden. Zmiana została wycofana.

## Ponowne wydobycie z obcięciem marginesu — sprawdzone i odrzucone

Rozważone 2026-09-16 jako „usunięcie przyczyny zamiast łatania skutku". **Nie wykonane.**
Trzy ustalenia, każde wystarczające samo w sobie:

1. **Źródłowych PDF-ów nie ma.** `pozyskiwanie/akty-lokalne/pobierz_tekst_vps.py` zapisuje
   w nagłówku: „PDF trafia do bufora, pdftotext robi z niego tekst, PDF znika". W składzie
   `zrodla/01-akty-prawne/lokalne` zostało 56 PDF-ów przy 1,63 mln plików tekstu. Ponowne
   wydobycie wymagałoby pobrania ok. 43 tys. PDF-ów z serwerów szesnastu wydawców.
2. **Równoległy bieg nad aktami centralnymi zmierzył tę samą drogę na skanach, które już
   ma na dysku**: cięcie strony na łamy przed OCR-em wyprostowało 1 akt na 24 (ok. 4 %),
   a świeży OCR bywał słabszy od tekstu już w bazie — w 12 z 24 aktów nie dał ani jednego
   znacznika `Art.` czy `§`. Przy takim zysku pobranie nie ma uzasadnienia.
3. **Lustrzana wada nie występuje.** Na aktach centralnych plik niósł całą stronę dziennika,
   więc przed własnym `Art. 1` stał ogon pozycji poprzedniej — zdjęcie głowy odzyskało tam
   9 410 aktów. W prawie miejscowym sprawdzono odwrotność (cudzy początek *po* akcie) na
   próbce losowej 600 aktów z grupy: **1,0 %**. W 85 % numeracja w ogóle nie wraca do
   jedynki, bo ogonem jest załącznik — tabela budżetowa bez znaczników paragrafu.

## Skład grupy „luka w numeracji" (53 235)

Próbka losowa 600 aktów z całości grupy:

| ustalenie | udział |
|---|---:|
| numery paragrafów rosną — kolejność czytania poprawna | 59,3 % |
| jedno cofnięcie (załącznik albo cytat) | 21,7 % |
| wiele cofnięć — podejrzenie czytania w poprzek łamów | 18,0 % |

Ponowne wydobycie mogłoby dotyczyć najwyżej tych 18 %, nie całej grupy.
