# danaco-lex — zestaw wyszukiwarki witryny danaco-lex.pl

## Cel
Prompt systemowy i ustawienia CLI wyszukiwarki bazy prawa Danaco LEX na witrynie danaco-lex.pl.
Bieg: `POST /szukaj` silnika 8793 bez pola `agent` (albo `agent: "danaco-lex"`); narzędzia: sześć narzędzi
MCP `lex-baza-prawa` i `ToolSearch`. Ten sam prompt służy pętli `/rozmowa` witryny danaco-lex.pl.

## Kto korzysta
`silnik/serwer.py` (`uruchom_cli()`, `PROMPT` pętli `/rozmowa`); właściciel przy redakcji promptu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten plik | admin | tak |
| `prompt-systemowy.md` | prompt systemowy agenta (dawniej `silnik/prompt-wyszukiwarki.md`, treść bez zmian) | właściciel | tak |
| `prompt-rozbioru.md` | faza rozbioru pętli `/rozmowa` (dawniej `silnik/prompt-rozbioru.md`, treść bez zmian) | właściciel | tak |
| `prompt-analizy.md` | faza omówienia pętli `/rozmowa` (dawniej `silnik/prompt-analizy.md`, treść bez zmian) | właściciel | tak |
| `ustawienia.json` | ustawienia Claude Code biegu (`--settings`) | admin | tak |

## Sprzątanie
Nic do sprzątania.
