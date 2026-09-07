import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { GALEZIE } from "@/data/kodeksy";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Orzecznictwo",
  description:
    "3,17 mln orzeczeń SN, sądów apelacyjnych, okręgowych, rejonowych, administracyjnych " +
    "i Trybunału Konstytucyjnego. Przeszukiwane po znaczeniu, nie tylko po słowach.",
  alternates: { canonical: "https://danaco-lex.pl/orzecznictwo" },
  openGraph: {
    title: "Orzecznictwo",
    description: "3,17 mln orzeczeń SN, sądów apelacyjnych, okręgowych, rejonowych, administracyjnych " +
    "i Trybunału Konstytucyjnego. Przeszukiwane po znaczeniu, nie tylko po słowach.",
    url: "https://danaco-lex.pl/orzecznictwo",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Baza"
      tytul="Orzecznictwo"
      wprowadzenie={`${liczba(STAN_BAZY.orzeczenia)} orzeczeń, ${liczba(STAN_BAZY.autotezy)} autotez i ${liczba(STAN_BAZY.linie)} linii orzeczniczych. Nie musisz znać sygnatury ani terminologii — wystarczy opisać zagadnienie.`}
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Zacznij od zagadnienia</h2>
      <p>
        Poniżej gałęzie prawa z przykładowymi pytaniami. Kliknięcie uruchamia wyszukiwanie —
        zobaczysz przy okazji, jakie zapytania system ułoży za Ciebie.
      </p>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))",
          gap: "1.25rem",
          margin: "2rem 0 2.5rem",
        }}
      >
        {GALEZIE.map((g) => (
          <div key={g.nazwa} className="lx-karta" style={{ padding: "1.375rem" }}>
            <h3 style={{ fontSize: "1.125rem", marginTop: 0, marginBottom: "0.375rem" }}>
              {g.nazwa}
            </h3>
            <p style={{ margin: "0 0 0.875rem", fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
              {g.opis}
            </p>
            <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "0.5rem" }}>
              {g.pytania.map((p) => (
                <li key={p}>
                  <Link
                    href={`/szukaj?q=${encodeURIComponent(p)}`}
                    style={{ fontSize: "0.875rem", color: "var(--color-text-link)" }}
                  >
                    {p}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      <h2>Co znajdziesz przy orzeczeniu</h2>
      <ul>
        <li>Sygnaturę, sąd i datę wydania.</li>
        <li>Tezę redakcyjną, a gdy jej nie ma — autotezę, wyraźnie oznaczoną.</li>
        <li>Powołane przepisy, powiązane z artykułem.</li>
        <li>Orzeczenia cytowane i cytujące, o ile baza zna powiązanie.</li>
      </ul>

      <h2>Autotezy</h2>
      <p>
        Znaczna część orzeczeń sądów powszechnych ma tylko uzasadnienie, bez tezy. Dla
        orzeczeń SN, SA i SO baza zawiera {liczba(STAN_BAZY.autotezy)} tez wyprowadzonych
        maszynowo z uzasadnień.
      </p>
      <p>
        Autoteza pomaga znaleźć orzeczenie. Do zacytowania w piśmie służy uzasadnienie —
        autoteza nigdy nie jest podawana jako teza redakcyjna.
      </p>

      <h2>Linie orzecznicze</h2>
      <p>
        {liczba(STAN_BAZY.linie)} linii spina orzeczenia rozstrzygające to samo zagadnienie
        w ten sam sposób. Linia pokazuje kierunek wykładni, a nie pojedyncze rozstrzygnięcie —
        to zwykle mocniejszy argument niż jedno orzeczenie.
      </p>

      <p style={{ marginTop: "2rem" }}>
        Zanim powołasz orzeczenie, przeczytaj <Link href="/granice">Czego nie robimy</Link> —
        w szczególności o tym, że brak trafienia nie dowodzi braku orzeczenia.
      </p>
    </Dokument>
  );
}
