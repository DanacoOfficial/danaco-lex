# /danaco-server/danaco-projects/danaco-lex-pl/environments/production — środowisko produkcyjne: `app` (wydana aplikacja), `config` (ustawienia), `data` (dane działającej usługi)

## Cel
środowisko produkcyjne: `app` (wydana aplikacja), `config` (ustawienia), `data` (dane działającej usługi)


## Kto korzysta
Usługi i konta serwera; właściciel katalogu nadrzędnego.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | porządkowanie 07.10.2026 | tak |
| `data/` | dane usług LEX PL: `witryna/` (danaco-lex, witryna), `konta/` (danaco-lex-konta), `silnik/` (danaco-lex-silnik), `repo/` (danaco-lex-repo) — katalogi domowe kont usług z ich bazami; poza gitem. Zawartość zarządzana przez usługi danaco-lex-*. | przeprowadzka | tak |

## Sprzątanie
NIEZNANE - do decyzji (brak automatycznego czyszczenia, dopóki właściciel nie ustali reguły).
