# Wyszukiwanie w Danaco LEX — założenia Operatora

Dokument wiążący. Spisane rozstrzygnięcia Operatora, nie propozycje.
Stan: 16.09.2026.

## 1. Co niosą wektory

**Wektor niesie przede wszystkim słowa kluczowe**, nie całą treść przepisu.
Nie budujemy osadzeń z długich fragmentów tekstu — wektor ma być krótki.

Ustalenia wcześniejsze, nadal obowiązujące:
- model BGE-M3 przez ONNX (2,6× szybszy od PyTorcha na procesorze), okno 128;
- liczy się wyłącznie różnicę etykiet, nie przelicza całości od nowa;
- przy orzeczeniach klucz idzie po normie tezy i samej sygnaturze, bez nazwy sądu.

Wektorowanie wykonamy na RunPodzie, po domknięciu źródeł — nie wcześniej.

## 2. Kaskada filtrów

Nad wyszukiwaniem semantycznym stoi **kaskada filtrów, z których każdy zawęża
wynik poprzedniego**:

```
numer artykułu  →  rodzaj aktu prawnego  →  tytuł artykułu / przepisu
```

**Cel, dla którego to istnieje:** ktoś szukający czegoś w prawie karnym nie ma
dostawać wyników z prawa cywilnego. Filtr nie jest ozdobą interfejsu — jest
warunkiem trafności. Wynik spoza dziedziny pytania jest wynikiem błędnym,
choćby podobieństwo wektorowe było wysokie.

## 3. Czym filtrujemy dziedzinę

**Hasłami przedmiotowymi wydawcy**, nigdy własnym słownikiem. Mamy ich 2 476
(z `/eli/keywords`), pokrywają 136 561 aktów i dają 362 516 powiązań akt–hasło,
średnio 2,65 hasła na akt. Własny słownik dziedzin został raz zbudowany
i **wycofany na polecenie Operatora** — klasyfikację robi wydawca, my ją
powielamy.

## 4. Indeksowanie

Indeksem są **nasze numery DanacoLex** z `wspolne.indeks` (8,34 mln bytów,
każdy z numerem i adresem trwałym).

## 5. Podział materiału

Jednostką podziału jest:

```
numer artykułu  ·  tytuł artykułu (przepisu)  ·  nazwa aktu prawnego
```

Uwaga do rozstrzygnięcia przy projektowaniu: w tej bazie **26 134 akty centralne
i 243 556 aktów miejscowych nie mają podziału redakcyjnego z natury materiału**
(obwieszczenia, postanowienia o odznaczeniach, uchwały kolegiów RIO). Podział
musi je obsłużyć, bo inaczej wypadną z wyszukiwania w całości.

## 6. Dwa odbiory tego samego materiału

- **wyszukiwarka** — pytanie użytkownika, kaskada filtrów, wynik semantyczny;
- **boczne repozytorium** — całość zgrupowana i dostępna jako uporządkowany
  zasób, nie jako wynik wyszukiwania.

Oba muszą wyjść z tego samego podziału.

## Tor pełnotekstowy zdjęty — rozstrzygnięcie z 18.09.2026

**Nie przywracać. Poniżej są liczby, dla których to zapadło.**

Ten rozdział istnieje po to, żeby nikt — człowiek ani agent — nie „ożywił toru
pełnotekstowego" po raz drugi. Jeżeli czytasz to, bo zauważyłeś brakujące indeksy
GIN, skasowaną kolumnę `tsv` albo usługę, która zwraca mniej niż kiedyś: **tak
miało być**. To nie jest awaria do naprawienia ani regres do cofnięcia.

### Co dokładnie usunięto

| Kiedy | Co |
|---|---|
| 18.09.2026 | wszystkie indeksy GIN nad `to_tsvector('polski', …)` |
| 18.09.2026 | dziewięć plików toru w `baza/indeksy/` (`11-gin*.sql`, `11-pelnotekstowe.sql`, `11-trigram.sql`, `11-tor-doslowny.sql`, `11_tsv_brzmienia_online.py`, `porownaj_tor_doslowny.py`) |
| 18.09.2026 | kroki `kolumny`, `wypelnienie`, `wyzwalacze`, `gin`, `trigram`, `tor-doslowny` w `baza/indeksy/buduj_indeksy.py` |
| 18.09.2026 | klasa `TorPelnotekstowy` w `uslugi/zapytania/tory.py` i jej użycie w `uslugi/zapytania/usluga.py` |
| 18.09.2026 | kolumna `akty.brzmienie.tsv` (2 265 658 wierszy, 2 192 MB) i wyzwalacz `brzmienie_tsv_odswiez` |

Technika dokładania ciężkiej kolumny do żywej tabeli **nie zginęła** — leży
w `baza/naprawy/61_ciezka_kolumna_bez_blokady.py` jako wzorzec postępowania.

### Dlaczego — pomiar, nie przekonanie

Zbiór odniesienia `produkcja/bramka/zapytania-D.jsonl`, pomiar
pomiar ablacji torów z 15.09.2026 (zrzut zdjęty 21.09, wynik opisany niżej). Każdy tor zdjęto po kolei
i zmierzono, co zostaje.

**Pytania opisowe** — tak pyta prawnik, gdy zna sprawę, a nie zna przepisu
(„spółdzielnia spłaciła długi i zniknęła z rejestru, a proces wciąż trwa"), n=149:

| Układ | @1 | @5 | @10 |
|---|---:|---:|---:|
| sam wektor | **0,268** | 0,403 | 0,450 |
| wektor + pełnotekstowy (RRF) | 0,235 | 0,423 | 0,483 |
| **sam pełnotekstowy** | **0,047** | 0,121 | 0,154 |

Sam tor pełnotekstowy trafia na pierwszej pozycji w **4,7 %** przypadków, a dołożony
do wektora **obniża** pierwszą pozycję z 0,268 do 0,235. Dokłada pozycje dalsze,
psując tę jedyną, która się liczy.

**Pytania bliskie brzmieniu przepisu**, n=149: wektor sam 0,497 wobec 0,503 dla
złożenia — różnica **0,006**, czyli w granicach szumu na 149 zapytaniach.

**Pytania adresowe** („art. 415 k.c.", sygnatura), n=300 — jedyny zbiór, w którym
tor pełnotekstowy wygrywał: @1 0,740 wobec 0,650 dla samego wektora.
**I to jest właśnie powód, dla którego go zdejmujemy, a nie argument za nim.**
Wygrywał, bo ówczesne wektory liczono z **pełnych treści** — tym samym błędem
fundamentalnym, który Operator nazwał wprost. W obecnej koncepcji zapytanie
adresowe obsługuje tor dosłowny i numer DanacoLex: dopasowanie po numerze
artykułu i nazwie aktu, a nie przegląd 2,26 mln brzmień.

### Dlaczego jest niezgodny z koncepcją

1. **Wektory mają być krótkie** — numer artykułu, nazwa aktu, tytuł znaczeniowy
   jako osobne wektory. Indeks nad pełną treścią jest przeciwieństwem tego założenia.
2. **Odpowiedź w milisekundach, nigdy powyżej dwóch sekund.** GIN nad 2,26 mln
   brzmień i 2,87 mln orzeczeń jest najcięższą częścią układu.
3. **Prawnik ma dostać dziesięć pozycji, nie ćwierć miliona.** Dopasowanie po
   słowach zwraca dziesiątki tysięcy trafień, bo w każdym orzeczeniu połowa słów
   jest ta sama — ranking po nakładaniu się słów tego nie ratuje.
4. **Klucz przywołania to numer DanacoLex**, nie fraza.

### Czego oczekiwać po usunięciu

Usługi `uslugi/zapytania` i `most/` odpowiadają dalej, ale **wyłącznie torem
wektorowym i dosłownym**, i zwracają mniej niż przed zmianą. To jest stan
zamierzony na czas przebudowy, nie usterka. Usługi i tak stoją na niepełnej
bazie (wektory pokrywają 5 % przepisów i 0 % orzecznictwa) i po przebudowie
idą do napisania od nowa.

**Jeżeli agent zgłasza, że „coś zostało usunięte i usługa nie działa jak dawniej"
— to nie jest powód do przywracania.** Powodem byłby wyłącznie nowy pomiar na
zbiorze odniesienia pokazujący, że tor pełnotekstowy poprawia pierwszą pozycję.
Bez takiego pomiaru odpowiedź brzmi: nie.
