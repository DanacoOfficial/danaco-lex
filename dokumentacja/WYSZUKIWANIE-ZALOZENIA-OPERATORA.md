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
