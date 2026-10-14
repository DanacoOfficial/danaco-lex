# services/lex/assistant — kod usługi danaco-lex-assistant (do P11 wdrażany poza repozytorium: environments/production/asystent/app)

## Cel

Kod usługi `danaco-lex-assistant` (backend Asystenta AI). Zmienne usługi: `/etc/danaco/secrets/danaco-lex/assistant.env`.

## Kto korzysta

Usługa `danaco-lex-assistant`, właściciel.

## Wykaz

| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | opis katalogu | admin (przeprowadzka 11.10.2026) | tak |
| `asystent.py` | serwer HTTP Asystenta: przyjmuje pytania i uruchamia Claude Code z mostem MCP | admin | tak |
| `__pycache__/` | pamięć podręczna Pythona. Zawartość zarządzana przez Python (bajtkod). | Python | nie |

## Sprzątanie

Pamięć podręczna Pythona (`__pycache__`) odtwarza się sama; resztę usuwa wyłącznie właściciel, przez kosz.
