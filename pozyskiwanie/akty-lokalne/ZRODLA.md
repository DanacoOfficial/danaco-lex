# Źródła aktów prawa miejscowego — wojewódzkie dzienniki urzędowe

Stan rozpoznania: 2026-09-14. Wykaz domen: https://dziennikiurzedowe.gov.pl/dzienniki-wojewodztw.html

## Wspólny format (system Legislator, API ELI)

Wszystkie osiągnięte serwisy to ta sama aplikacja (Angular + IIS). Punkty dostępu:

| Zasób | Adres |
|---|---|
| wydawca, kod, roczniki | `GET /api/eli/acts` |
| wykaz rocznika (pełny, bez stronicowania) | `GET /api/eli/acts/{KOD}/{rok}` |
| metryka aktu | `GET /api/eli/acts/{KOD}/{rok}/{poz}` |
| tekst PDF | `GET /api/eli/acts/{KOD}/{rok}/{poz}/text.pdf` (zamiennie `GetActPdf.ashx?year=&book=0&position=`) |
| wykaz miesięczny z listą plików | `GET /api/positions?year=&month=&isList=true` |
| XML podpisany | `GetFileXml.ashx?signature=true&id=` (id wewnętrzne; `text.xml` zwraca 404) |

Uwagi: część instancji zwraca klucze PascalCase (Podlaskie, Łódzkie, Lubuskie — starsza wersja);
kilka serwerów wymaga nagłówka User-Agent i HTTP/1.1 (bez tego zrywa połączenie lub zwraca stronę WAF — Opolskie).
Metody HEAD zwracają 405.

## Województwa

| Województwo | Domena | Kod ELI | Roczniki | Aktów wg serwisu | Stan |
|---|---|---|---|---|---|
| dolnośląskie | edzienniki.duw.pl | POL_WOJ_DS | 2009–2026 | 107 841 | działa |
| kujawsko-pomorskie | edzienniki.bydgoszcz.uw.gov.pl | ? | ? | ? | przekroczenie czasu połączenia (z tego serwera) |
| lubelskie | edziennik.lublin.uw.gov.pl | POL_WOJ_LB | 2010–2026 | 98 417 | działa |
| lubuskie | dzienniki.luw.pl | POL_WOJ_LS | 2009–2026 | brak | działa (UA + HTTP/1.1) |
| łódzkie | dziennik.lodzkie.eu | POL_WOJ_LD | 2009–2026 | brak | działa (UA + HTTP/1.1) |
| małopolskie | edziennik.malopolska.uw.gov.pl | POL_WOJ_MP | 1999–2026 | 193 685 | działa (UA + HTTP/1.1) |
| mazowieckie | edziennik.mazowieckie.pl | ? | ? | ? | błąd HTTP/2 INTERNAL_ERROR; do ponowienia |
| opolskie | duwo.opole.uw.gov.pl | POL_WOJ_OP | 2001–2026 | 76 798 | działa (bez UA — strona WAF) |
| podkarpackie | edziennik.rzeszow.uw.gov.pl | POL_WOJ_PK | 2005–2026 | 96 204 | działa |
| podlaskie | edziennik.bialystok.uw.gov.pl | POL_WOJ_PL | 2009–2026 | brak | działa (PascalCase) |
| pomorskie | edziennik.gdansk.uw.gov.pl | POL_WOJ_PM | 2001–2026 | 97 351 | działa |
| śląskie | dzienniki.slask.eu | POL_WOJ_SL | 2005–2026 | 152 600 | działa |
| świętokrzyskie | edziennik.kielce.uw.gov.pl | POL_WOJ_SK | 2009–2026 | 79 871 | działa |
| warmińsko-mazurskie | edzienniki.olsztyn.uw.gov.pl | POL_WOJ_WM | 2010–2026 | 84 225 | działa |
| wielkopolskie | edziennik.poznan.uw.gov.pl | POL_WOJ_WP | 2010–2026 | 150 424 | działa |
| zachodniopomorskie | e-dziennik.szczecin.uw.gov.pl | POL_WOJ_ZP | 2009–2026 | 93 955 | działa |

„Aktów wg serwisu” (`deedsCount`) wydaje się zawyżone względem sumy wykazów rocznych (np. DS 2026: 4053 pozycje) — do weryfikacji po pobraniu wykazów.

## Pobieracz

`pobierz.py` — 16 województw równolegle, 2 wątki na domenę, roczniki od najnowszego, pomija istniejące pliki,
zapis przez `.part` + rename, zatrzymanie przy wolnym miejscu < 250 GiB. Wynik: `zrodla/akty-prawne/lokalne/{woj}/{rok}/{poz:05d}.pdf`
oraz `_wykaz.json` (bieżący rocznik: `_wykaz-RRRRMMDD.json`). Log: `pobieranie.log`.
Wznowienie: `nohup python3 -u pobierz.py [woj ...] >> pobieranie.log 2>&1 &`.

Do zrobienia: XML (osadzony w PDF / GetFileXml.ashx), kujawsko-pomorskie i mazowieckie.
