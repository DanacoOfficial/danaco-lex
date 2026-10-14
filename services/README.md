# repositories/danaco-lex/services — usługi projektu

## Cel
Katalog `services/` monorepo `danaco-lex`: usługi projektu (`services/<produkt>/<usługa>`) uruchamiane z wydania przez `environments/<etap>/current`.

## Kto korzysta
Jednostki systemd z `deploy/systemd`, budowa wydania.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten opis | Danaco Agent (G3) | tak |
| `lex/` | produkt `lex`: `assistant/` (kod usługi danaco-lex-assistant (do P11 wdrażany poza repozytorium: environments/production/asystent/app)), `baza/`, `most/`, `produkcja/`, `uslugi/` | sesje rozwoju | tak |
| `lex-pl/` | produkt `lex-pl`: `.gitignore`, `accounts/`, `accounts-site/`, `search-service/` | sesje rozwoju | tak |

## Sprzątanie
Zawartość zarządzana przez git; zmiany przez commit w repozytorium projektu. Pozycję spoza wykazu dopisuje ten, kto ją zakłada.
