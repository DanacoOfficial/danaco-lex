# agenci — zestawy agentów AI trasy /szukaj silnika 8793

## Cel
Silnik 8793 obsługuje na trasie `/szukaj` dwa różne agenty: wyszukiwarkę witryny danaco-lex.pl i rozmowę
z bazą Danaco LEX w e-kancelaria.app (agent C). Każdy ma tu własne prompty faz pętli `/rozmowa`
(rozbiór, omówienie). Konfigurację Code CLI agenta `danaco-lex` (program, model, model zapasowy, prompt systemowy
`--system-prompt-file`, ustawienia `--settings`, narzędzia, zmienne) daje miejsce `lex-pl/search-service`
(`danaco-code-cli polecenie`); agent `e-kancelaria` do czasu własnego miejsca ma tu dodatkowo prompt systemowy
i ustawienia CLI, które zastępują wartości miejsca (`nadpisania_agenta`, model Sonnet 5.5 i zapasowy Haiku 5.5).
Bieg agenta ładuje wyłącznie swój zestaw; piaskownica `bwrap` montuje tylko katalog tego zestawu i plik
konfiguracji MCP, zasłania zarządzaną konfigurację serwera (`/etc/claude-code`), katalogi `/danaco-server`,
`/tmp`, `/var/lib`, a konfiguracja CLI biegu jest ulotna. Środowisko procesu CLI pochodzi z białej listy
(bez `LEX_SILNIK_SEKRET`). Podmiana treści agenta to zmiana jednego pliku w jego katalogu.

Wybór zestawu: pole `agent` żądania `POST /szukaj` albo `POST /rozmowa` (`"danaco-lex"` albo `"e-kancelaria"`).
Żądanie bez pola dostaje zestaw `danaco-lex` (zgodność z witryną danaco-lex.pl), nieznana nazwa — odpowiedź 400.
Sesja `/rozmowa` zachowuje zestaw z chwili startu (także przy `/rozmowa/doprecyzuj`).

## Kto korzysta
- `silnik/serwer.py` (`ZESTAWY_AGENTOW`, `zestaw_agenta`, `argumenty_zestawu`, `polecenie_w_piaskownicy`,
  `_wywolywacz`, `_watek_rozmowy`) i `silnik/petla.py` (`Wywolywacz`: ustawienia zestawu i piaskownica każdej fazy).
- Właściciel: redakcja promptów i tożsamości agentów (pliki `prompt-systemowy.md`).
- `silnik/proba_kontekstu.py` i `silnik/test_izolacja_agenta.py`: kontrola, że kontekst agenta nie zawiera
  treści spoza zestawu ani sekretu usługi.

## Wykaz
| Plik/katalog | Rola | Kto tworzy | Trwały |
|---|---|---|---|
| `README.md` | ten plik | admin | tak |
| `danaco-lex/` | wyszukiwarka witryny danaco-lex.pl (`/szukaj` bez pola `agent`) | właściciel | tak |
| `e-kancelaria/` | agent C: rozmowa z bazą Danaco LEX w e-kancelaria.app (`/szukaj`, `agent: "e-kancelaria"`) | właściciel | tak |

Pliki każdego zestawu:

| Plik | Rola |
|---|---|
| `prompt-systemowy.md` | prompt systemowy agenta (tożsamość i zasady); `/szukaj` i faza przeszukiwania `/rozmowa` |
| `prompt-rozbioru.md` | prompt fazy rozbioru pytania w pętli `/rozmowa` |
| `prompt-analizy.md` | prompt fazy omówienia materiału w pętli `/rozmowa` |
| `ustawienia.json` | ustawienia Claude Code biegu (`--settings`): wyłączenie skilli wbudowanych, pamięci, instrukcji git, atrybucji, konektorów claude.ai; język odpowiedzi |
| `README.md` | opis zestawu |

## Sprzątanie
Nic do sprzątania. Nowy agent trasy `/szukaj` dostaje nowy katalog z tymi samymi plikami i wpis w `ZESTAWY_AGENTOW`.
