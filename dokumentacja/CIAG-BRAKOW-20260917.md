# Ciąg braków do dociągnięcia — stan 17.09.2026

Wykaz jest zleceniem dla biegu dociągowego. Każda pozycja ma źródło, miarę braku
i miejsce zapisu **na naszym serwerze**. Nic nie może zostawać po stronie usługi
zewnętrznej ani w pamięci sesji: pobrana paczka ma być zapisana na dysk, zanim
ruszy następna, a bieg ma być wznawialny po zerwaniu.

## Stan bazy

| Zbiór | U nas |
|---|---|
| Akty krajowe (Dz.U., M.P.) | 164 434 |
| Prawo miejscowe | 1 679 270 |
| Akty UE | 108 209 |
| Dzienniki resortowe | 28 409 |
| Akty samorządu zawodowego | 11 420 |
| Interpretacje podatkowe | 29 176 (wykaz 2022–2026: 130 749) |
| Orzeczenia | 2 871 304, w tym 10 713 bez treści |
| Piśmiennictwo | 106 publikacji |
| Wzory pism | 92 |

## Pozycje do dociągnięcia

1. **Interpretacje podatkowe (Eureka, mf.gov.pl)** — brak 101 573 z wykazu
   2022–2026; wykaz wydawcy sięga 198 254, LEX ma około 537 tys. **Punkt API
   przestał odpowiadać** (przekroczenie czasu na `/api/public/v1/*`, strona WWW
   odpowiada 200). Do rozstrzygnięcia: odstęp, godziny nocne, nagłówki, droga
   przez stronę WWW zamiast API.
   Zapis: `zrodla/interpretacje-eureka/dokumenty/<rok>/`.

2. **Orzecznictwo TSUE i Sądu UE (CELLAR)** — 102 803 sygnatur CELEX sektora 6
   ma polską wersję, u nas 18 019. Bieg trwa (`dzienniki/tsue-cellar.log`).
   Zapis: `zrodla/orzeczenia/tsue-cellar/`.

3. **Dzienniki resortowe** — około 44 tys. pozycji poniżej wykazów wydawców
   (27 publikatorów). Zapis: `zrodla/01-akty-prawne/dzienniki-resortowe-*`.

4. **Prawo miejscowe, województwo mazowieckie** — około 136 tys. pozycji;
   wydawca dławi ruch, bieg łagodny `baza/robocze/mazowieckie-lagodny.sh`.

5. **Organy podatkowe i administracyjne** — izby skarbowe, Krajowa Informacja
   Skarbowa, wojewodowie, regionalne izby obrachunkowe, samorządowe kolegia
   odwoławcze. Brak rozpoznanego kanału maszynowego — do ustalenia.

6. **Orzeczenia bez treści** — 10 713 wierszy ma metrykę bez dokumentu.
   Do dociągnięcia z portali orzeczeń albo do oznaczenia jako niedostępne.

7. **Prawo UE bez polskiego tekstu** — 7 300 sygnatur CELEX, dla których CELLAR
   oddaje 404 we wszystkich trzech postaciach. Sprawdzone ręcznie: zasób nie
   istnieje pod tą sygnaturą. Do ustalenia: postać skonsolidowana ma w CELLAR
   inny identyfikator niż CELEX z przyrostkiem daty.

8. **Piśmiennictwo** — 106 publikacji to ślad; źródła otwarte (repozytoria
   uczelniane, CEON, Biblioteka Nauki) nie były przeglądane.

## Reguły biegu

- Zapis atomowy: plik tymczasowy i przemianowanie; gotowy plik pomijany.
- Każdy bieg pisze dziennik do `dzienniki/<nazwa>.log` i wznawia się po zerwaniu.
- Żadnego kasowania i przepisywania tabel na żywej bazie; wpisy addytywne
  z rejestrem cofnięcia w `naprawy.*`.
- Dławienie po stronie wydawcy nie jest powodem do zaprzestania — zwalniamy
  tempo i wracamy, nie rezygnujemy.
