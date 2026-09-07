import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Aktualność danych",
  description:
    "Jak często baza jest odświeżana, co oznacza data odniesienia przy wyniku i jak " +
    "sprawdzić, czy przepis obowiązuje w Twojej dacie.",
  alternates: { canonical: "https://danaco-lex.pl/aktualnosc" },
  openGraph: {
    title: "Aktualność danych",
    description: "Jak często baza jest odświeżana, co oznacza data odniesienia przy wyniku i jak " +
    "sprawdzić, czy przepis obowiązuje w Twojej dacie.",
    url: "https://danaco-lex.pl/aktualnosc",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Baza"
      tytul="Aktualność danych"
      wprowadzenie="Prawo się zmienia, a baza jest zdjęciem stanu z konkretnego dnia. Ten dokument mówi, z jakiego, i jak z tym pracować."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "data", nazwa: "Data odniesienia" },
        { id: "cykl", nazwa: "Cykl aktualizacji" },
        { id: "stany", nazwa: "Stany jednostki" },
        { id: "sprawdzenie", nazwa: "Jak sprawdzić samodzielnie" },
      ]}
    >
      <h2 id="data">Data odniesienia</h2>
      <p>
        Przy każdym wyniku wyszukiwania widzisz datę odniesienia. Jest to dzień, względem
        którego należy czytać odpowiedź. Nie chowa się za żadną interakcją i nie znika na
        wąskim ekranie — wzięcie brzmienia archiwalnego za obowiązujące to najpoważniejsze
        ryzyko tego produktu.
      </p>

      <h2 id="cykl">Cykl aktualizacji</h2>
      <p>
        Akty prawne i orzecznictwo są pobierane cyklicznie i wciągane do bazy od razu, bez
        pośredniej poczekalni. Oznacza to, że materiał pobrany danego dnia jest tego samego
        dnia przeszukiwalny.
      </p>
      <p>
        Opóźnienie, które pozostaje, leży po stronie źródeł: orzeczenie musi najpierw
        zostać opublikowane w zbiorze publicznym, a to potrafi trwać tygodnie od wydania.
        Tego serwis nie skróci.
      </p>

      <h2 id="stany">Stany jednostki</h2>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Stan</th>
              <th>Co oznacza</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>
                <span className="stan stan-obowiazujacy">obowiązujący</span>
              </td>
              <td>Jednostka obowiązuje w dacie odniesienia.</td>
            </tr>
            <tr>
              <td>
                <span className="stan stan-uchylony">uchylony</span>
              </td>
              <td>Jednostka została uchylona; brzmienie ma znaczenie historyczne.</td>
            </tr>
            <tr>
              <td>
                <span className="stan stan-przyszly">przyszły</span>
              </td>
              <td>Brzmienie wejdzie w życie po dacie odniesienia.</td>
            </tr>
            <tr>
              <td>
                <span className="stan stan-archiwalny">archiwalny</span>
              </td>
              <td>Brzmienie sprzed nowelizacji, zachowane do porównania.</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        Kolor nie jest jedynym nośnikiem informacji — każdemu stanowi towarzyszy słowo,
        czytelne również dla osób nierozróżniających barw i dla czytników ekranu.
      </p>

      <h2 id="sprawdzenie">Jak sprawdzić samodzielnie</h2>
      <p>
        Każda jednostka ma metrykę aktu: publikator, datę wejścia w życie i status. To
        wystarczy, żeby w minutę zweryfikować brzmienie w Dzienniku Ustaw.
      </p>
      <p>
        <strong>
          Przed powołaniem przepisu w piśmie procesowym zawsze sprawdź go w publikatorze
          urzędowym.
        </strong>{" "}
        Serwis jest narzędziem wyszukiwawczym, nie źródłem urzędowym — mówi o tym również{" "}
        <Link href="/zastrzezenia">Zastrzeżenia prawne</Link>.
      </p>
    </Dokument>
  );
}
