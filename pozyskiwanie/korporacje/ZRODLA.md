# NRA — uchwały i regulaminy Adwokatury

Gałąź nazwana od wydawcy: Naczelna Rada Adwokacka (adwokatura.pl). Zbiór obejmuje
uchwały Krajowego Zjazdu Adwokatury i regulaminy organów adwokatury wystawione
w dziale „Regulaminy" na stronie wydawcy.

| | |
|---|---|
| Adres | https://www.adwokatura.pl/regulaminy/ |
| Pobrane | 48 dokumentów (stan 2026-09-16) |
| Postać u wydawcy | PDF z natywną warstwą tekstową |
| Postać u nas | czysty tekst; PDF nie jest przechowywany |
| Nazwa pliku | nazwa nadana przez wydawcę, zmienione samo rozszerzenie |
| Podział na katalogi | dział wydawcy, nie nasz |
| Licencja | wydawca nie deklaruje warunków ponownego wykorzystania |

Skrypt: `pozyskiwanie/korporacje/nra_pobierz.py`. Powtórne uruchomienie dobiera
tylko to, czego nie ma — plików istniejących nie rusza.

## Czego tu nie ma i dlaczego

Rozpoznanie pozostałych samorządów zawodowych (2026-09-16, sprawdzone żądaniem):

* **radcowie prawni (KIRP)** — zbiór aktów samorządu stoi za logowaniem
  (`bip.kirp.pl/kir/akty-prawne` przekierowuje na `bsrp.kirp.pl/login`).
  Publicznie dostępne są pojedyncze dokumenty, nie zbiór.
* **notariusze (KRN)** — `bip.krn.org.pl/akty-prawne` odpowiada HTTP 200, ale
  strona jest pusta: zero odnośników do dokumentów.
* **lekarze (NIL)** — `nil.org.pl/dokumenty`, rzędu 8,5 tys. dokumentów z lat
  1989–2026, z numerem i datą. Do wzięcia, ale wymaga dwóch rzeczy: sterowania
  AJAX-ową paginacją oraz własnego OCR — warstwa tekstowa w PDF-ach wydawcy to
  skan z OCR-em gubiącym polskie znaki, nieużyteczny dla bazy prawa.
* **aptekarze (NIA)** — `bip.nia.org.pl`, rzędu 150–250 plików. Ta sama wada:
  skany ze zepsutym OCR-em.

## Układy zbiorowe pracy

Rejestru nie ma i nie ma czego pobierać. Ustawa z 5 listopada 2025 r. o układach
zbiorowych pracy i porozumieniach zbiorowych (Dz.U. 2025 poz. 1661) każe ministrowi
utworzyć Krajową Ewidencję Układów Zbiorowych Pracy dopiero w terminie 2 lat od
wejścia w życie (art. 52 ust. 1), czyli do ok. 13 grudnia 2027 r. Nawet po
uruchomieniu w BIP mają być publikowane dane ewidencji **z wyłączeniem treści**
układu (art. 34 ust. 3), a samo odwzorowanie cyfrowe — na wniosek w trybie dostępu
do informacji publicznej (art. 32 ust. 2).
