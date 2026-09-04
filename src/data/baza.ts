/**
 * Liczby opisujące bazę. Jedno miejsce — te same wartości na stronie głównej,
 * w „Co jest w bazie" i w dokumentacji. Stan zmierzony na danaco-data;
 * autotezy = tylko zaakceptowane (tyle pokazuje repozytorium).
 */
export const STAN_BAZY = {
  data: "2026-09-04",
  orzeczenia: 3_165_426,
  artykuly: 869_970,
  akty: 37_021,
  autotezy: 83_696,
  komentarze: 3_378,
  linie: 1_115,
  rozmiarGiB: 102,
} as const;

export const ZBIORY = [
  {
    nazwa: "Orzecznictwo",
    liczba: STAN_BAZY.orzeczenia,
    opis:
      "Orzeczenia Sądu Najwyższego, sądów apelacyjnych, okręgowych i rejonowych, " +
      "sądów administracyjnych oraz Trybunału Konstytucyjnego.",
    href: "/orzecznictwo",
  },
  {
    nazwa: "Przepisy",
    liczba: STAN_BAZY.artykuly,
    opis:
      "Jednostki redakcyjne aktów prawnych — artykuły, paragrafy, ustępy i punkty, " +
      "każda z metryką aktu i stanem obowiązywania.",
    href: "/przepisy",
  },
  {
    nazwa: "Akty prawne",
    liczba: STAN_BAZY.akty,
    opis:
      "Ustawy, rozporządzenia i akty wykonawcze wraz z publikatorem, datą wejścia " +
      "w życie i statusem.",
    href: "/przepisy",
  },
  {
    nazwa: "Autotezy",
    liczba: STAN_BAZY.autotezy,
    opis:
      "Tezy wyprowadzone maszynowo z uzasadnień orzeczeń SN, SA i SO — dla orzeczeń, " +
      "które własnej tezy redakcyjnej nie mają.",
    href: "/orzecznictwo",
  },
  {
    nazwa: "Komentarze",
    liczba: STAN_BAZY.komentarze,
    opis: "Komentarze do przepisów, powiązane z jednostką redakcyjną.",
    href: "/komentarze",
  },
  {
    nazwa: "Linie orzecznicze",
    liczba: STAN_BAZY.linie,
    opis:
      "Ustalone kierunki wykładni, spinające orzeczenia rozstrzygające to samo " +
      "zagadnienie.",
    href: "/orzecznictwo",
  },
] as const;

export function liczba(n: number): string {
  return n.toLocaleString("pl-PL");
}
