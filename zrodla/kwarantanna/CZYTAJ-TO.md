# Kwarantanna źródeł — co tu leży, dlaczego i kiedy zniknie

Sprawdzone plik po pliku 17 września 2026 r. Każdy katalog ma własny opis;
ten plik zbiera ustalenia i mówi wprost, co z czym zrobić.

| katalog | pozycji | co to jest | czy wolno skasować |
|---|---:|---|---|
| `2026-09-17-pdf-uszkodzone` | 198 | pobrania urwane w pół | **nie** — dopóki nie pobierzemy ich ponownie |
| `2026-09-16-nazwy-z-kosza-DzUrzCentr` | 508 | pliki z nazwą nadaną przez kosz | **tak**, bliźniaki w składzie są identyczne co do bajtu |
| `2026-09-16-prawo-miejscowe-braki` | 116 | pozycje, których wydawca nie daje w postaci tekstu | **nie** — to jedyny ślad po tych pozycjach |
| `scalenie-niemozliwy-rocznik-20260916` | 75 | pliki pod rocznikiem „9500", „9980" | **nie** przed porównaniem pozycja po pozycji |
| `MP-zeszyty-1946` | 1 | strona Monitora Polskiego z trzema pozycjami | **nie** — materiał do rozcięcia |

## 1. PDF-y urwane w pobraniu — 198 plików

**Ustalone, nie domniemane:** 196 ze 198 plików ma rozmiar będący **dokładną
wielokrotnością 4096 bajtów** (np. 1 835 008 = 448 × 4096; 163 840 = 40 × 4096),
żaden nie ma znacznika końca `%%EOF`, a `qpdf --check` mówi „file is damaged".
Wielokrotność rozmiaru strony pamięci i brak końca pliku to podpis **zapisu
przerwanego w pół**, nie uszkodzenia u wydawcy.

Sprawdzone też, że nie są zbędne: dla **197 ze 198** w składzie nie ma pliku
tekstowego o tym adresie, a wszystkie sprawdzone pozycje (2021: 310, 316, 378,
394) **stoją w wykazie wydawcy** — czyli akt istnieje i go nie mamy.

Dwa pliki odstają od reguły:

- `mazowieckie-2022-09797.pdf` (580 524 B) — urwany, ale nie na granicy strony;
- `DU_2007_189-urwany.pdf` (413 392 257 B) — **to nie jest nasza wina.** Pobrałem
  ten plik od wydawcy jeszcze raz i nowy pobór ma **ten sam odcisk md5**
  (`0e9805c2…`) co plik z kwarantanny. Uszkodzony jest oryginał u wydawcy.
  Ten jeden plik można skasować dopiero wtedy, gdy wydawca odda całość — dopóki
  oddaje to samo, kasowanie niczego nie da.

**Kiedy zniknie:** po ponownym pobraniu mazowieckiego. Dziś wydawca odrzuca
większość żądań (HTTP 403), więc weryfikacja pozycja po pozycji czeka na koniec
pobrania.

## 2. Nazwy z kosza, DzUrzCentr — 508 plików

Powód stoi w `POWOD.txt` tego katalogu i jest dowiedziony: dla każdego pliku
w składzie stoi bliźniak o prawidłowej nazwie i **identycznej treści co do
bajtu** (SHA-256, 508 par, zero bez pary). Stan publikatorów po oczyszczeniu:
ABW 486 aktów, GUM 22, UTK 196.

**To jedyny katalog, który wolno skasować od ręki** — nic w nim nie jest jedynym
egzemplarzem. Zostawiam go mimo to do czasu, aż Operator zdecyduje, bo koszt
trzymania to kilkadziesiąt megabajtów, a koszt pomyłki — 508 aktów.

## 3. Braki prawa miejscowego — 116 plików

To pozycje, dla których **wydawca nie daje treści w żadnej z trzech dróg**
pobrania. Wykaz droga po drodze stoi w `dzienniki/braki-domykanie/<woj>-<rok>.tsv`
i podaje kod odpowiedzi każdej próby. Rozkład powodów w całym wykazie:

| powód | pozycji |
|---|---:|
| tylko koperta podpisu, bez pliku (`200-xml-koperta`, 0 znaków) | 225 |
| brak pliku u wydawcy (404 na wszystkich drogach) | 58 |
| plik jest, ale po OCR daje 0 znaków (skan rysunku) | 12 |
| plik `.doc`, z którego wychodzi 0 znaków | 6 |
| poniżej progu 70 znaków po OCR | 6 |

Sprawdzone na przykładzie `podlaskie 2009 poz. 2672`: `text.pdf` → 406,
`GetActPdf` → 404, `GetFileXml` → 200, ale w odpowiedzi jest **strona HTML, nie
plik**. Treść tej pozycji u wydawcy po prostu nie istnieje w postaci tekstowej.

25 z tych 116 plików ma jeden bajt — to zapisane „nic", ślad po próbie. Reszta
to metryki załączników graficznych (np. `Załącznik do uchwały Nr XLI/304/2010
Rady Gminy Dobrzeń Wielki`, 7 wierszy).

**Kiedy zniknie:** nigdy w całości. Gdy dojdzie OCR radzący sobie z rysunkiem
technicznym, część da się odzyskać; reszta to granica zasobu wydawcy, nie nasza
zaległość.

## 4. Rocznik, którego nie ma — 75 plików

Nazwy `DzU_9500_125.txt`, `MP_9980_…` — zniekształcenie prawdziwego rocznika
regułą `19XY → 9XY0`. Sprawdzone na `DzU_9500_125.txt`: pod prawidłowym adresem
`DzU/1950/DzU_1950_125.txt` stoi w składzie **tekst pełniejszy** (z treścią
artykułów), a plik z kwarantanny niesie samą stronę tytułową z rejestru Sejmu.

**Kiedy zniknie:** po porównaniu pozycja po pozycji — 26 plików z tamtego biegu
już podmieniło skład, bo były dłuższe; te 75 były krótsze albo równe. Kasować
dopiero po takim porównaniu, nie hurtem.

## 5. Zeszyt Monitora Polskiego — 1 plik

`MP_2000_0230469.txt` — strona 814 Monitora Polskiego Nr 23 z 2000 r. z trzema
pozycjami naraz (469, 470, 471). Pod prawidłowym adresem `MP/2000/MP_2000_469.txt`
stoi w składzie ta sama strona, tyle że gorzej złożona. **Materiał do rozcięcia
po spisie treści**, nie do kasowania.
