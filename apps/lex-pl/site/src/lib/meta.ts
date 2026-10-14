import type { Metadata } from "next";

export const ADRES_SERWISU = "https://danaco-lex.pl";

/**
 * Adres kanoniczny i Open Graph jednej podstrony.
 *
 * Powód istnienia: w Next.js pole `openGraph` NIE jest scalane w głąb — strona,
 * która ustawia sam `title`, dziedziczy `openGraph.title` i `openGraph.url`
 * z layoutu. Skutkiem było `og:url` wskazujące stronę główną z każdej podstrony
 * i `og:title` niezależny od tytułu strony (wada z przeglądu prezentacji 05.09.2026).
 * Każda strona przekazuje więc własny tytuł, opis i ścieżkę.
 *
 * @param tytul   tytuł strony — ten sam, który trafia do `metadata.title`
 * @param opis    opis strony — ten sam, który trafia do `metadata.description`
 * @param sciezka ścieżka od korzenia, np. "/o-bazie"; "/" dla strony głównej
 */
export function ogStrony(tytul: string, opis: string, sciezka: string): Metadata {
  const adres = sciezka === "/" ? ADRES_SERWISU : `${ADRES_SERWISU}${sciezka}`;
  return {
    alternates: { canonical: adres },
    openGraph: {
      title: tytul,
      description: opis,
      url: adres,
      siteName: "Danaco LEX",
      locale: "pl_PL",
      type: "website",
    },
  };
}
