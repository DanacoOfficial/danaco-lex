import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Polityka prywatności",
  description:
    "Jakie dane serwis danaco-lex.pl przetwarza, jak długo i komu je powierza. " +
    "Serwis nie prowadzi kont i nie wymaga podawania danych.",
  alternates: { canonical: "https://danaco-lex.pl/polityka-prywatnosci" },
  openGraph: {
    title: "Polityka prywatności",
    description: "Jakie dane serwis danaco-lex.pl przetwarza, jak długo i komu je powierza. " +
    "Serwis nie prowadzi kont i nie wymaga podawania danych.",
    url: "https://danaco-lex.pl/polityka-prywatnosci",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Polityka prywatności"
      wprowadzenie="Serwis nie prowadzi kont użytkowników i nie wymaga podania jakichkolwiek danych, żeby z niego korzystać. Poniżej to, co mimo tego jest przetwarzane."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "administrator", nazwa: "Administrator" },
        { id: "zakres", nazwa: "Jakie dane są przetwarzane" },
        { id: "cele", nazwa: "Cele i podstawy prawne" },
        { id: "pomiar", nazwa: "Pomiar korzystania z serwisu" },
        { id: "odbiorcy", nazwa: "Odbiorcy danych" },
        { id: "okres", nazwa: "Okres przechowywania" },
        { id: "prawa", nazwa: "Twoje prawa" },
        { id: "orzeczenia", nazwa: "Dane osobowe w orzeczeniach" },
      ]}
    >
      <h2 id="administrator">Administrator</h2>
      <p>
        Administratorem danych jest Danaco Holding Group Sp. z o.o., prowadząca serwis
        danaco-lex.pl w ramach systemu Danaco Core CRS. Kontakt w sprawach danych:{" "}
        <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>.
      </p>

      <h2 id="zakres">Jakie dane są przetwarzane</h2>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Dane</th>
              <th>Skąd</th>
              <th>Uwagi</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>Treść zapytania</td>
              <td>od Ciebie</td>
              <td>
                Przekazywana do wyszukiwarki wyłącznie po to, żeby je wykonać. Nie jest wiązana
                z Twoją osobą ani z historią.
              </td>
            </tr>
            <tr>
              <td>Adres poczty konta</td>
              <td>od Ciebie</td>
              <td>
                Identyfikuje konto i służy do wysyłki jednorazowych odsyłaczy logowania oraz
                powiadomień o okresie bezpłatnym, płatnościach i limicie pytań. Przechowywany
                do usunięcia konta.
              </td>
            </tr>
            <tr>
              <td>Historia wyszukiwań i zapisane materiały</td>
              <td>z Twojego korzystania</td>
              <td>
                Treść pytań, odpowiedzi i zapisane akty lub orzeczenia — na Twoim koncie,
                do wglądu w panelu. Usuwane wraz z kontem (pytania są wtedy anonimizowane).
              </td>
            </tr>
            <tr>
              <td>Dane płatności</td>
              <td>od operatora płatności</td>
              <td>
                Identyfikator płatności, kwota, data i faktura. Dane karty pozostają u operatora
                płatności; Serwis ich nie przechowuje. Dane faktur przechowujemy przez okres
                wymagany przepisami podatkowymi.
              </td>
            </tr>
            <tr>
              <td>Adres IP</td>
              <td>połączenie</td>
              <td>
                Używany do naliczania limitu zapytań i zapisywany w dzienniku serwera
                z powodów bezpieczeństwa i do statystyki odwiedzin.
              </td>
            </tr>
            <tr>
              <td>Dane techniczne przeglądarki</td>
              <td>połączenie</td>
              <td>Nagłówki żądania w dzienniku serwera.</td>
            </tr>
            <tr>
              <td>Czas na stronie i przewinięcie</td>
              <td>z Twojego korzystania</td>
              <td>
                Czas, przez który strona była widoczna, największe przewinięcie i rozmiar okna;
                opis w części „Pomiar korzystania z serwisu”.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        Serwis <strong>nie zbiera</strong> imienia, nazwiska, adresu ani adresu poczty,
        chyba że napiszesz do nas sam. Nie prowadzimy kont użytkowników i nie profilujemy
        użytkowników.
      </p>

      <h2 id="cele">Cele i podstawy prawne</h2>
      <ul>
        <li>
          <strong>Wykonanie wyszukiwania</strong> — art. 6 ust. 1 lit. b RODO (podjęcie
          działań na żądanie osoby, której dane dotyczą).
        </li>
        <li>
          <strong>Bezpieczeństwo i stabilność serwisu, naliczanie limitów</strong> — art. 6
          ust. 1 lit. f RODO (prawnie uzasadniony interes administratora polegający na
          ochronie usługi przed nadużyciem).
        </li>
        <li>
          <strong>Statystyka odwiedzin i doskonalenie serwisu</strong> — art. 6 ust. 1 lit. f
          RODO (prawnie uzasadniony interes administratora polegający na ocenie, z jakich stron
          i jak długo korzystają odwiedzający).
        </li>
        <li>
          <strong>Rozpatrzenie zgłoszenia przesłanego mailem</strong> — art. 6 ust. 1 lit. f
          RODO (prowadzenie korespondencji).
        </li>
      </ul>

      <h2 id="pomiar">Pomiar korzystania z serwisu</h2>
      <p>
        Oprócz dziennika serwera krótki skrypt serwisu mierzy, jak długo strona była widoczna
        w oknie przeglądarki i jak głęboko ją przewinięto. Do pomiaru wysyłamy adres podstrony
        (bez wartości parametrów, poza oznaczeniami kampanii <code>utm_</code>), stronę, z której
        przechodzisz, czas widoczności, przewinięcie i rozmiar okna. Pomiar nie używa ciasteczek,
        niczego nie zapisuje w Twojej przeglądarce i nie nadaje identyfikatora łączącego kolejne
        odsłony lub wizyty. Nie jest wykonywany, jeśli przeglądarka przesyła sygnał Global Privacy
        Control albo Do Not Track.
      </p>
      <p>
        Masz prawo sprzeciwu wobec tego przetwarzania z przyczyn związanych z Twoją szczególną
        sytuacją (art. 21 RODO) — napisz na{" "}
        <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>.
      </p>

      <h2 id="odbiorcy">Odbiorcy danych</h2>
      <p>
        Treść zapytania jest przekazywana do wyszukiwarki wykonującego wyszukiwanie.
        Dostawcą wyszukiwarki jest Anthropic PBC (Stany Zjednoczone). Przekazanie następuje na
        podstawie standardowych klauzul umownych. Do wyszukiwarki trafia wyłącznie treść zapytania —
        bez adresu IP i bez danych identyfikujących.
      </p>
      <p>
        Infrastruktura serwerowa jest utrzymywana przez OVH SAS (Unia Europejska). Baza prawa
        nie jest wystawiona na sieć publiczną i jest osiągalna wyłącznie tunelem prywatnym
        między maszynami administratora.
      </p>
      <p>Danych nie sprzedajemy i nie udostępniamy do celów marketingowych.</p>

      <h2 id="okres">Okres przechowywania</h2>
      <ul>
        <li>Treść zapytania i wynik — na koncie użytkownika do czasu usunięcia konta; po usunięciu treść jest anonimizowana, a liczniki pozostają bez powiązania z osobą.</li>
        <li>Adres poczty, sesje i zapisane materiały — do usunięcia konta.</li>
        <li>Dokumenty księgowe — przez okres wymagany przepisami (5 lat od końca roku podatkowego).</li>
        <li>
          Dzienniki serwera i dane z pomiaru korzystania z serwisu — pełny adres IP przez 90 dni;
          potem z danych o odwiedzinach zostaje wyłącznie przybliżone miasto i kraj, bez adresu IP.
        </li>
        <li>Korespondencja mailowa — przez czas potrzebny do rozpatrzenia sprawy.</li>
      </ul>

      <h2 id="prawa">Twoje prawa</h2>
      <p>
        Przysługuje Ci prawo dostępu do danych, ich sprostowania, usunięcia, ograniczenia
        przetwarzania, wniesienia sprzeciwu oraz przenoszenia danych, a także prawo wniesienia
        skargi do Prezesa Urzędu Ochrony Danych Osobowych.
      </p>
      <p>
        Ponieważ nie prowadzimy kont, w większości wypadków nie jesteśmy w stanie powiązać
        danych z konkretną osobą — co samo w sobie ogranicza zakres przetwarzania.
      </p>

      <h2 id="orzeczenia">Dane osobowe w orzeczeniach</h2>
      <p>
        Baza zawiera orzeczenia pochodzące ze zbiorów publicznych. Występujące w nich dane
        osobowe pochodzą z tych zbiorów w postaci, w jakiej zostały opublikowane przez sądy —
        zwykle zanonimizowanej.
      </p>
      <p>
        Jeśli w treści orzeczenia dostępnego w Serwisie znajdują się Twoje dane, napisz na{" "}
        <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>. Wniosek
        rozpatrzymy, mając na uwadze zarówno Twoje prawa, jak i jawność orzecznictwa.
      </p>

      <p style={{ marginTop: "2rem" }}>
        Zobacz też <Link href="/polityka-cookies">Politykę cookies</Link>.
      </p>
    </Dokument>
  );
}
