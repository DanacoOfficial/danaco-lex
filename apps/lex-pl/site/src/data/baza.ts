/**
 * Liczby opisujące bazę. Jedno miejsce — te same wartości na stronie głównej,
 * w „Co jest w bazie" i w dokumentacji. Stan zmierzony na danaco-data
 * zapytaniami tylko-do-odczytu do lex.db 2026-09-05 ok. 13:45 UTC:
 *   orzeczenia / akty / artykuly  — /api/stan witryny wewnętrznej (liczone 13:36),
 *   autotezy                      — autotezy_ai WHERE status='zaakceptowana',
 *   komentarze, linie, klauzule   — count(*) na tabelach,
 *   fragmenty                     — count(*) FROM chunki_int8,
 *   powiazania                    — count(*) FROM orzeczenie_przepisy,
 *   ZBIORY_SADOW                  — GROUP BY sad_typ na tabeli orzeczenia.
 * Każda liczba pokazywana użytkownikowi ma pochodzić stąd, nie z literału w stronie.
 */
export const STAN_BAZY = {
  data: "2026-09-05",
  orzeczenia: 3_169_293,
  artykuly: 912_236,
  akty: 37_944,
  autotezy: 83_696,
  komentarze: 3_378,
  linie: 1_115,
  klauzule: 7_463,
  fragmenty: 37_321_913,
  powiazania: 16_186_335,
  rozmiarGiB: 102,
} as const;

/**
 * Rozkład orzecznictwa wg typu sądu — pomiar `GROUP BY sad_typ` z 2026-09-05.
 * Klucz odpowiada segmentowi adresu /orzecznictwo/przeglad/<klucz>.
 * `przyklad` to sygnatura SPRAWDZONA w bazie tego samego dnia (patrz protokół
 * etapu E6): na stronie prawnej nie wolno pokazać sygnatury, której nikt nie odpytał.
 */
export const ZBIORY_SADOW = {
  sn: { nazwa: "Sąd Najwyższy", n: 202_892, przyklad: "III CZP 42/04" },
  sa: { nazwa: "Sądy apelacyjne", n: 89_740, przyklad: "I ACa 1016/22" },
  so: { nazwa: "Sądy okręgowe", n: 159_554, przyklad: "II Ca 1583/17" },
  sr: { nazwa: "Sądy rejonowe", n: 31_752, przyklad: "I C 273/25" },
  nsa: { nazwa: "Naczelny Sąd Administracyjny", n: 445_957, przyklad: "II FSK 1234/07" },
  wsa: { nazwa: "Wojewódzkie sądy administracyjne", n: 1_802_482, przyklad: "III SA/Wa 1500/10" },
  tk: { nazwa: "Trybunał Konstytucyjny", n: 10_031, przyklad: "K 45/07" },
  kio: { nazwa: "Krajowa Izba Odwoławcza", n: 22_094, przyklad: "KIO 1234/15" },
  interpretacje: {
    nazwa: "Interpretacje podatkowe",
    n: 198_254,
    przyklad: "0111-KDIB1-1.4010.10.2021.2.EJ",
  },
} as const;

export type KluczZbioru = keyof typeof ZBIORY_SADOW;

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
  {
    nazwa: "Klauzule niedozwolone",
    liczba: STAN_BAZY.klauzule,
    opis:
      "Postanowienia wzorców umów wpisane do rejestru UOKiK, z sygnaturą sądu " +
      "i branżą.",
    href: "/klauzule",
  },
] as const;

export function liczba(n: number): string {
  return n.toLocaleString("pl-PL");
}

/** „3,17 mln", „912 tys." — do zdań opisowych i metadanych, zawsze z tych samych liczb. */
export function liczbaZaokraglona(n: number): string {
  if (n >= 1_000_000) {
    return `${(n / 1_000_000).toLocaleString("pl-PL", { maximumFractionDigits: 2 })} mln`;
  }
  if (n >= 1_000) {
    return `${Math.round(n / 1_000).toLocaleString("pl-PL")} tys.`;
  }
  return liczba(n);
}
