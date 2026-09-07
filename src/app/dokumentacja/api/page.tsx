import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "API dla instytucji",
  description:
    "Dostęp maszynowy do bazy Danaco LEX: uwierzytelnianie kluczem, czynności, limity " +
    "dzienne i kontrakt odpowiedzi. Dla kancelarii, wydawców i uczelni.",
  alternates: { canonical: "https://danaco-lex.pl/dokumentacja/api" },
  openGraph: {
    title: "API dla instytucji",
    description: "Dostęp maszynowy do bazy Danaco LEX: uwierzytelnianie kluczem, czynności, limity " +
    "dzienne i kontrakt odpowiedzi. Dla kancelarii, wydawców i uczelni.",
    url: "https://danaco-lex.pl/dokumentacja/api",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const CZYNNOSCI = [
  ["/szukaj", "zapytanie, zakres, liczba", "Wyszukiwanie w wybranym zakresie albo pakiet materiału."],
  ["/artykul", "akt, jednostka", "Brzmienie jednostki redakcyjnej wraz z metryką aktu."],
  ["/komentarz", "akt, jednostka", "Komentarze przypięte do wskazanej jednostki."],
  ["/orzecznictwo", "zapytanie, liczba", "Wyszukiwanie wyłącznie w orzeczeniach."],
  ["/aktualnosc", "akt, jednostka, data", "Metryka aktu: status, wejście w życie, publikator."],
  ["/prowenancja", "sygnatura", "Pochodzenie orzeczenia i kontrola źródła."],
  ["/wiernosc", "teza, sygnatura", "Sprawdzenie, czy teza jest wierna treści orzeczenia."],
  ["/pakiet", "zagadnienie", "Przepisy, orzecznictwo i komentarze do jednego zagadnienia."],
];

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumentacja"
      tytul="API dla instytucji"
      wprowadzenie="Dostęp maszynowy do bazy dla kancelarii, wydawnictw prawniczych, uczelni i systemów wewnętrznych. Poniżej kontrakt; o klucz występuje się mailem."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "dostep", nazwa: "Jak uzyskać dostęp" },
        { id: "uwierzytelnianie", nazwa: "Uwierzytelnianie" },
        { id: "czynnosci", nazwa: "Czynności" },
        { id: "przyklad", nazwa: "Przykład" },
        { id: "limity", nazwa: "Limity" },
        { id: "zasady", nazwa: "Zasady korzystania" },
      ]}
    >
      <h2 id="dostep">Jak uzyskać dostęp</h2>
      <p>
        Klucz nadajemy indywidualnie. Napisz na{" "}
        <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>, podając nazwę
        instytucji, przewidywane zastosowanie i szacowaną liczbę zapytań dziennie. Dostęp
        do samej bazy dla instytucji wyceniamy osobno; limity ustalamy pod obciążenie.
      </p>

      <h2 id="uwierzytelnianie">Uwierzytelnianie</h2>
      <p>
        Klucz przekazuje się w nagłówku <code>X-Danaco-Klucz</code>. Żądania bez klucza albo
        z kluczem nieznanym otrzymują odpowiedź o braku uprawnienia. Klucza nie umieszcza
        się w adresie ani w parametrach zapytania.
      </p>

      <h2 id="czynnosci">Czynności</h2>
      <p>
        Wszystkie czynności przyjmują żądanie <code>POST</code> z treścią w formacie JSON
        i zwracają JSON.
      </p>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Ścieżka</th>
              <th>Pola</th>
              <th>Co zwraca</th>
            </tr>
          </thead>
          <tbody>
            {CZYNNOSCI.map(([sciezka, pola, opis]) => (
              <tr key={sciezka}>
                <td>
                  <code>{sciezka}</code>
                </td>
                <td style={{ fontSize: "0.875rem" }}>{pola}</td>
                <td>{opis}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 id="przyklad">Przykład</h2>
      <pre>
        <code>{`curl -X POST https://api.danaco-lex.pl/szukaj \\
  -H "Content-Type: application/json" \\
  -H "X-Danaco-Klucz: dlx_..." \\
  -d '{"zapytanie":"przedawnienie roszczenia z faktury","zakres":"orzecznictwo","liczba":10}'`}</code>
      </pre>
      <p>
        Odpowiedź zawiera trafienia rozwiązane do rekordów bazy — każde z identyfikatorem,
        sygnaturą albo oznaczeniem jednostki. Trafienie, którego nie da się rozwiązać do
        rekordu, nie jest zwracane.
      </p>

      <h2 id="limity">Limity</h2>
      <p>
        Limit dzienny jest przypisany do klucza i liczony od północy UTC. Wysokość
        limitu ustalamy przy wydaniu klucza — nie ma jednej wartości domyślnej.
        Po przekroczeniu czynności zwracają odmowę do końca doby.
      </p>
      <p>
        Zapytania pełnotekstowe na całym zbiorze są kosztowne — jeśli planujesz masowe
        przetwarzanie, napisz do nas zamiast rozkładać je na wiele kluczy.
      </p>

      <h2 id="zasady">Zasady korzystania</h2>
      <ul>
        <li>
          Dane pochodzą ze źródeł publicznych; przy ich dalszym udostępnianiu podaj
          pochodzenie i datę pobrania.
        </li>
        <li>
          Nie prezentuj wyniku API jako porady prawnej ani jako urzędowego tekstu przepisu.
        </li>
        <li>
          Zachowaj oznaczenia stanu jednostki — usunięcie ich z interfejsu tworzy ryzyko,
          którego cały ten projekt unika.
        </li>
        <li>Nie odsprzedawaj dostępu bez uzgodnienia.</li>
      </ul>

      <p style={{ marginTop: "2rem" }}>
        Zobacz też <Link href="/licencja">Licencję i źródła</Link> oraz{" "}
        <Link href="/granice">Czego nie robimy</Link>.
      </p>
    </Dokument>
  );
}
