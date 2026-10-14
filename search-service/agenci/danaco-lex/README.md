# danaco-lex — zestaw wyszukiwarki witryny danaco-lex.pl

## Cel
Prompty faz pętli `/rozmowa` wyszukiwarki bazy prawa Danaco LEX na witrynie danaco-lex.pl.
Bieg: `POST /szukaj` i `POST /rozmowa` silnika 8793 bez pola `agent` (albo `agent: "danaco-lex"`); narzędzia: sześć narzędzi
MCP `lex-baza-prawa` i `ToolSearch`. Prompt systemowy (`/szukaj` i faza przeszukiwania `/rozmowa`) oraz ustawienia
CLI tego agenta są w miejscu Code CLI `lex-pl/search-service` (od 13.10.2026; `danaco-config`:
`danaco-system-prompt-config/lex-pl/search-service/instrukcja.md` i `danaco-code-cli-config/danaco-lex-pl-config/search-service/`),
a nie w tym katalogu.

## Kto korzysta
`serwer.py` (`_zestaw`, `_wywolywacz`) i `petla.py` (`Wywolywacz`: prompty faz rozbioru i omówienia); właściciel przy redakcji promptów.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten plik | admin | tak |
| `prompt-rozbioru.md` | faza rozbioru pętli `/rozmowa` (dawniej `silnik/prompt-rozbioru.md`, treść bez zmian) | właściciel | tak |
| `prompt-analizy.md` | faza omówienia pętli `/rozmowa` (dawniej `silnik/prompt-analizy.md`, treść bez zmian) | właściciel | tak |

## Sprzątanie
Nic do sprzątania.
