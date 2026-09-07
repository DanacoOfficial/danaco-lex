# Danaco LEX — wzorce interakcji wyszukiwarki

| | |
|---|---|
| **Dokument** | DL-WZ-01 |
| **Status** | wiążący dla wdrożenia interfejsu |
| **Wersja** | 1.0.0 · 2026-09-03 |
| **Warstwa** | własna Danaco LEX — żaden z tych wzorców nie występuje w e-kancelaria.app |
| **Komponenty** | `../design/system/komponenty/komponenty.css` |
| **Makiety** | `../design/makiety/makiety.html` |

Warstwa, w której projekt wizualny styka się z odpowiedzialnością prawną. Każdy wzorzec
odpowiada na jedno pytanie: skąd wzięła się odpowiedź, gdzie kończy się kompetencja
systemu i co użytkownik może z tym zrobić.

## 1. Kotwica źródła

Kotwica to indeks górny w kroju danych, na tle o kryciu 10 %, przypisany do konkretnej
pozycji listy źródeł pod odpowiedzią.

**[NIENEGOCJOWALNE]** Zdanie zawierające twierdzenie o treści prawa musi mieć kotwicę.

**[REGUŁA]** Zdania łączące i wprowadzające nie mają kotwicy i są odróżnione typograficznie
(kursywa kroju treści). Czytelnik ma widzieć, które zdanie jest twierdzeniem o prawie,
a które spoiwem wypowiedzi.

Stany: spoczynkowy, wskazany kursorem (podświetla odpowiadającą pozycję listy),
ogniskowany z klawiatury (obwódka `--shadow-focus`).

Dla czytnika ekranu kotwica ma etykietę w postaci `źródło 1: art. 118 Kodeksu cywilnego`,
nie samego numeru.

## 2. Wskaźnik pokrycia źródłami

Pięciostopniowy pasek. Miara jest zdefiniowana i sprawdzalna: **udział zdań z twierdzeniem,
które mają kotwicę, w liczbie wszystkich zdań z twierdzeniem**.

**[NIENEGOCJOWALNE]** Wskaźnik nie jest miarą pewności, trafności ani jakości odpowiedzi
i nie wolno go tak nazywać w interfejsie ani w materiałach.

**[REGUŁA]** Poniżej trzech stopni odpowiedź nie jest składana. Użytkownik dostaje listę
źródeł i komunikat „brak pokrycia” (punkt 6).

## 3. Data odniesienia

**[NIENEGOCJOWALNE]** Każdy ekran niesie żeton „stan na *dzień*” w pasku górnym.
Żeton jest elementem sterującym, nie metadaną w stopce.

**[REGUŁA]** Przy dacie innej niż bieżąca pasek zmienia barwę na złotą, a wszystkie żetony
stanu prawnego na stronie przeliczają się na wskazany dzień. Bez tego użytkownik może wziąć
wersję archiwalną za obowiązującą — i to jest najpoważniejsze ryzyko produktu.

## 4. Fasety

Cztery grupy: zakres (akty / orzeczenia / komentarze), czas (stan na dzień, zakres lat),
rodzaj aktu (ustawa / rozporządzenie / umowa międzynarodowa), organ (SN / NSA / TK / TSUE).

**[REGUŁA]** Wybrane fasety są widoczne jako usuwalne żetony nad wynikami. Filtr ukryty
w zwiniętym panelu jest filtrem, o którym użytkownik zapomni — i o którym nie będzie
wiedział, patrząc na wynik.

**[REGUŁA]** Stan faset jest zapisany w adresie strony. Wynik wyszukiwania musi dać się
przesłać innej osobie bez utraty warunków, w jakich powstał.

## 5. Cytowanie i eksport

Trzy postacie cytatu dostępne jednym ruchem:

1. urzędowa — `art. 118 ustawy z dnia 23 kwietnia 1964 r. — Kodeks cywilny (Dz.U. 1964 nr 16 poz. 93 ze zm.)`
2. skrócona — `art. 118 KC`
3. przypisowa — `Kodeks cywilny, art. 118, stan na 03.09.2026, Danaco LEX [dostęp: 03.09.2026]`

**[NIENEGOCJOWALNE]** Eksport PDF zawiera metrykę: datę pobrania, stan prawny i adres trwały
wersji. Wydruk aktu bez metryki jest w postępowaniu bezwartościowy.

## 6. Stany widoku

| Stan | Kiedy | Co mówi komunikat |
|---|---|---|
| Wczytywanie | zapytanie w toku | szkielet odwzorowuje przyszły układ tekstu, nie ogólny prostokąt |
| Pustka | brak trafień | co zrobić inaczej: nazwa instytucji prawnej zamiast opisu sytuacji |
| Błąd | treść niedostępna | co zrobić teraz i kiedy wrócić |
| Brak pokrycia | materiał jest, podstawa niepełna | czego system nie zrobi i dlaczego; lista źródeł mimo to |

**[REGUŁA]** Żaden komunikat nie kończy się na stwierdzeniu problemu. Każdy wskazuje
następny krok użytkownika.

## 7. Obsługa z klawiatury

| Skrót | Działanie |
|---|---|
| `/` | ustaw kursor w polu zapytania |
| `j` / `k` | następna / poprzednia jednostka redakcyjna |
| `c` | kopiuj cytat wskazanej jednostki |
| `g` | przełącz gęstość widoku |
| `v` | otwórz oś wersji aktu |
| `d` | ustaw datę odniesienia |
| `f` | otwórz fasety |
| `Esc` | zamknij okno, arkusz lub porównanie |

**[NIENEGOCJOWALNE]** Cały produkt daje się obsłużyć bez myszy. Kolejność ogniskowania
odpowiada kolejności czytania; pułapka ogniskowania obowiązuje w oknie modalnym i w arkuszu
wysuwanym.

## 8. Zgłoszenie błędu w treści

Formularz przypięty do jednostki redakcyjnej: rodzaj błędu, opis, wysłanie. Bez konta,
bez logowania. Zgłoszenie trafia do kolejki redakcyjnej z automatycznie dołączonym adresem
wersji jednostki.

**[ZALECENIE]** Widoczny licznik obsłużonych zgłoszeń i średni czas reakcji. Baza publiczna
żyje ze zgłoszeń; użytkownik zgłasza wtedy, gdy widzi, że kanał działa.

## 9. Granice systemu

**[NIENEGOCJOWALNE]** Zastrzeżenie jest komponentem o stałym miejscu w układzie: pod odpowiedzią,
nad listą źródeł, w kroju interfejsu, bez zmniejszania stopnia względem treści odpowiedzi.

Treść mówi trzy rzeczy w tej kolejności: co system zrobił, czego nie zrobił, co powinien
zrobić użytkownik. Trzy warianty: kontekstowy (przy odpowiedzi), skrócony (stopka serwisu),
pełny (strona metody).

**[NIENEGOCJOWALNE]** Zakazane sformułowania w całym produkcie: „porada prawna”,
„masz szansę”, „wygrasz”, „to oznacza, że w Twojej sprawie”. System nie zna sprawy użytkownika.

## 10. Lista kontrolna wdrożenia

1. Każde zdanie z twierdzeniem o treści prawa ma kotwicę.
2. Odpowiedź nie renderuje się bez listy źródeł.
3. Wskaźnik pokrycia liczy zdania, a nie ocenia jakość — i tak jest opisany w interfejsie.
4. Żeton daty odniesienia obecny na każdym ekranie i sterujący, nie ozdobny.
5. Fasety widoczne jako żetony; stan faset w adresie strony.
6. Trzy postacie cytatu dostępne jednym ruchem; eksport PDF z metryką.
7. Cztery stany widoku wdrożone, w tym stan braku pokrycia.
8. Produkt obsłużony w całości z klawiatury; kolejność ogniskowania zgodna z kolejnością czytania.
9. Zastrzeżenie w trzech wariantach, żaden pomniejszony.
10. Żadne zakazane sformułowanie z punktu 9 nie występuje w tekstach interfejsu.
