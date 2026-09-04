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
    "Biblioteka prawa bez ograniczeń i wyszukiwarka, która szuka za Ciebie — " +
    "do 200 pytań miesięcznie.",
  zawiera: [
    "Biblioteka bez ograniczeń — ustawy, wyroki, komentarze, linie orzecznicze",
    "Wyszukiwarka, której pytasz zwykłym zdaniem — do 200 pytań miesięcznie",
    "Przy każdym zdaniu odpowiedzi konkretny przepis albo wyrok",
    "Historia pytań — wracasz do wątku, kiedy chcesz",
    "Zapisane przepisy i wyroki pod ręką",
    "Wyroki do pobrania w PDF, z pełnym uzasadnieniem",
  ],
  pozaZakresem: [
    "Porady prawnej — serwis pokazuje przepisy i wyroki, nie ocenia sprawy",
    "Pism procesowych i reprezentacji przed sądem",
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
