/**
 * Cennik w jednym miejscu. Te same wartości na stronie głównej, na `/cennik`
 * i — po etapie E — w kwocie liczonej po stronie serwera przy płatności.
 * Kwoty w groszach, żeby nie liczyć na liczbach zmiennoprzecinkowych.
 */
export const OKRES_PROBNY_DNI = 7;

export const PRO = {
  nazwa: "Pro",
  cenaGrosze: 29_900,
  cena: "299 zł",
  okres: "miesięcznie",
  opis:
    "Repozytorium prawa bez ograniczeń i inteligentne wyszukiwanie " +
    "z miesięcznym limitem kredytów.",
  zawiera: [
    "Repozytorium bez ograniczeń — akty, orzecznictwo, komentarze, linie orzecznicze",
    "Inteligentne wyszukiwanie zwykłym zdaniem, z jawnym śladem kwerendy",
    "Każde zdanie odpowiedzi z kotwicą do jednostki redakcyjnej albo sygnatury",
    "Historia wyszukiwań z powrotem do wątku",
    "Zapisane akty i orzeczenia",
    "Pobieranie orzeczeń jako dokumentów PDF",
  ],
  pozaZakresem: [
    "Porada prawna — serwis podaje materiał źródłowy, nie rozstrzyga sprawy",
    "Pisma procesowe i reprezentacja przed sądem",
  ],
} as const;

/** Zdania o dostępie, używane w kilku miejscach — jedno brzmienie, nie trzy. */
export const DOSTEP = {
  krotko: `${OKRES_PROBNY_DNI} dni bezpłatnie, potem ${PRO.cena} miesięcznie`,
  probny:
    `Rejestracja otwiera ${OKRES_PROBNY_DNI} dni bezpłatnego dostępu do repozytorium ` +
    "i wyszukiwarki. Nie pobieramy w tym czasie opłaty i nie prosimy o kartę.",
  poProbnym:
    `Po ${OKRES_PROBNY_DNI} dniach dostęp do repozytorium i wyszukiwarki wymaga ` +
    `pakietu ${PRO.nazwa}. Strony tematyczne, słownik i dokumenty zostają otwarte.`,
} as const;
