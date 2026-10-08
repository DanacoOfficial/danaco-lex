# e-kancelaria — zestaw agenta C (rozmowa z bazą Danaco LEX w e-kancelaria.app)

## Cel
Prompt systemowy i ustawienia CLI agenta, który prowadzi „Rozmowę z bazą Danaco LEX” na
`/przepisy/szukaj` w e-kancelaria.app. Bieg: `POST /szukaj` silnika 8793 z polem `agent: "e-kancelaria"`;
narzędzia: sześć narzędzi MCP `lex-baza-prawa` i `ToolSearch`.

Prompt na start (08.10.2026) jest kopią promptu zestawu `danaco-lex` bez zmian merytorycznych.
Treść redaguje właściciel; zmiana tego pliku nie wpływa na witrynę danaco-lex.pl.

## Kto korzysta
`silnik/serwer.py`, `uruchom_cli()`; e-kancelaria.app (`aplikacja/src/lib/rozmowa-silnik.ts`) przez pole
`agent`; właściciel przy redakcji promptu.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten plik | admin | tak |
| `prompt-systemowy.md` | prompt systemowy agenta C | właściciel | tak |
| `prompt-rozbioru.md` | faza rozbioru pętli `/rozmowa` z `agent: "e-kancelaria"` (na start kopia z `danaco-lex`) | właściciel | tak |
| `prompt-analizy.md` | faza omówienia pętli `/rozmowa` z `agent: "e-kancelaria"` (na start kopia z `danaco-lex`) | właściciel | tak |
| `ustawienia.json` | ustawienia Claude Code biegu (`--settings`) | admin | tak |

## Sprzątanie
Nic do sprzątania.
