import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Komentarze",
  description:
    "Komentarze do przepisów powiązane z artykułem. Kiedy sięgnąć po komentarz, " +
    "a kiedy wystarczy orzecznictwo.",
  alternates: { canonical: "https://danaco-lex.pl/komentarze" },
  openGraph: {
    title: "Komentarze",
    description: "Komentarze do przepisów powiązane z artykułem. Kiedy sięgnąć po komentarz, " +
    "a kiedy wystarczy orzecznictwo.",
    url: "https://danaco-lex.pl/komentarze",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Baza"
      tytul="Komentarze"
      wprowadzenie={`${liczba(STAN_BAZY.komentarze)} komentarzy przypiętych do konkretnych artykułów. Wyszukiwarka sięga po nie sama, gdy zagadnienie jest sporne.`}
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Do czego służą</h2>
      <p>
        Przepis mówi, co obowiązuje. Orzeczenie mówi, jak sąd to zastosował w konkretnej
        sprawie. Komentarz porządkuje stanowiska tam, gdzie wykładnia jest sporna —
        i wskazuje, które z nich ma oparcie w orzecznictwie.
      </p>

      <h2>Kiedy wyszukiwarka po nie sięga</h2>
      <p>
        Automatycznie, gdy pytanie dotyczy wykładni albo gdy zagadnienie jest w orzecznictwie
        niejednolite. Możesz też zawęzić wyszukiwanie do komentarzy żetonem zakresu przy
        polu zapytania.
      </p>

      <h2>Jak są powiązane</h2>
      <p>
        Każdy komentarz jest przypięty do artykułu, nie do aktu jako całości.
        Dzięki temu przy artykule widzisz od razu, czy istnieje do niego komentarz, i nie
        musisz przeglądać całego tomu.
      </p>

      <h2>Czego tu nie ma</h2>
      <p>
        Baza nie zawiera piśmiennictwa naukowego poza komentarzami do przepisów: monografii,
        artykułów w czasopismach ani glos. Zbiór komentarzy jest też wyraźnie mniejszy niż
        zbiór orzecznictwa — {liczba(STAN_BAZY.komentarze)} pozycji wobec{" "}
        {liczba(STAN_BAZY.orzeczenia)} orzeczeń. Brak komentarza do przepisu jest tu regułą,
        nie wyjątkiem.
      </p>

      <p style={{ marginTop: "2rem" }}>
        <Link href="/szukaj">Otwórz wyszukiwarkę →</Link>
      </p>
    </Dokument>
  );
}
