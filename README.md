# /danaco-server/danaco-projects/danaco-lex-pl

## Cel
Projekt danaco-lex-pl: witryna danaco-lex.pl i konta użytkowników LEX (usługi danaco-lex-witryna, danaco-lex-konta-witryna).

## Kto korzysta
Usługi produkcyjne projektu na danaco-server, właściciel, konta admin i agent.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | admin | tak |
| `releases/` | wydania witryny danaco-lex.pl i dowiązanie current (usługa danaco-lex-witryna z releases/current); zostaje działające i jedno poprzednie | wdrożenie | tak |
| `repozytorium-witryna/` | repozytorium witryny danaco-lex.pl (serwis/current wskazuje ../../releases/current). Zawartość zarządzana przez git. | przeprowadzka | tak |
| `repozytorium-konta/` | repozytorium kont LEX: konta, konta-witryna, silnik (usługi danaco-lex-konta, danaco-lex-konta-witryna, danaco-lex-silnik). Zawartość zarządzana przez git. | przeprowadzka | tak |

## Sprzątanie
Bez automatycznego czyszczenia; kasowanie wyłącznie przez kosz, decyzją właściciela.
