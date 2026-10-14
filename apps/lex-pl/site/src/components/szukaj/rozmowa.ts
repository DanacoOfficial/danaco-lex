/**
 * Stan okna rozmowy wyszukiwarki analitycznej.
 *
 * Typy odwzorowują KONTRAKT-ROZMOWY.md / kontrakt.json 1.0.0 (§ 3 — komunikaty
 * strumienia). Reduktor jest czysty i nie zna Reacta ani przeglądarki, żeby dało
 * się go odtworzyć w teście z nagranego strumienia ramek.
 *
 * Reguła nadrzędna kontraktu: **nic tu nie ucina treści**. Reduktor przepisuje
 * pola z ramki bez skracania; jedyne przycięcia w tym pliku dotyczą liczby ramek
 * przechowywanych w dzienniku, nie znaków w treści.
 */

export type Repozytorium = "przepisy" | "orzecznictwo" | "komentarze" | "linie";

export const REPOZYTORIA: Repozytorium[] = ["przepisy", "orzecznictwo", "komentarze", "linie"];

export const NAZWA_REPOZYTORIUM: Record<Repozytorium, string> = {
  przepisy: "Przepisy",
  orzecznictwo: "Orzecznictwo",
  komentarze: "Komentarze",
  linie: "Linie orzecznicze",
};

/* ─────────────────────────── ramki strumienia ─────────────────────────── */

type Wspolne = { typ: string; id_sesji: string; nr: number; czas: string };

export type Wymiar = {
  id: string;
  nazwa: string;
  rodzaj: string;
  wartosc_rozpoznana: string | null;
};

export type RamkaRozbior = Wspolne & {
  typ: "lex.rozbior";
  wymiary: Wymiar[];
  ocena_okreslonosci: number;
  okreslonosc_slownie: "ogolne" | "czesciowo_okreslone" | "okreslone";
  zbiory_planowane: Repozytorium[];
  zlozone: boolean;
  plan_rund?: string[];
};

export type OpcjaPytania = { wartosc: string; etykieta: string; skutek: string };

export type RamkaPytanie = Wspolne & {
  typ: "lex.pytanie";
  id_pytania: string;
  tresc: string;
  opcje: OpcjaPytania[];
  czy_mozna_pominac: boolean;
  pole_wlasne: boolean;
  zmienia_zbior: boolean;
  czym_zmienia: string;
  numer_pytania: number;
};

export type WywolanieSzukaj = {
  zapytanie: string;
  zbiory: Repozytorium[];
  filtry?: Record<string, unknown>;
  limit: number;
  od?: number;
};

export type RamkaPostep = Wspolne & {
  typ: "lex.postep_wyszukiwania";
  numer_rundy: number;
  rund_maks: number;
  zapytanie_wykonane: WywolanieSzukaj;
  liczba_trafien: number;
  liczba_nowych: number;
  opis: string;
  wymiary_pokryte: string[];
  czas_od_startu_ms: number;
};

/** Rekord repozytorium. Pola wspólne wg kontraktu § 7.1; reszta zależy od typu. */
export type Rekord = {
  repozytorium: Repozytorium;
  identyfikator_stabilny: string;
  ranga: number;
  warstwy: string[];
  przypis: string | null;
  licencja: string;
  [pole: string]: unknown;
};

export type Fasety = Record<string, { wartosc: string; liczba: number }[]>;

export type RamkaTrafienia = Wspolne & {
  typ: "lex.trafienia_czastkowe";
  repozytorium: Repozytorium;
  numer_rundy: number;
  rekordy: Rekord[];
  /** null = liczba nieustalona. Interfejs NIE podstawia tu długości tablicy. */
  liczba_wszystkich_w_repozytorium: number | null;
  /** okno = liczba z bieżącego okna kandydatów, baza = liczba z całej bazy. */
  zakres_liczby?: "okno" | "baza";
  pokazano_od: number;
  fasety?: Fasety;
  przyrostowo: boolean;
};

export type Przypis = { nr: number; trafienie: string };

export type SekcjaZPrzypisem = {
  zdanie: string;
  przypisy: Przypis[];
  wartosci_liczbowe?: { rodzaj: string; wartosc: string; jednostka?: string | null }[];
};

export type SekcjaWarunkowa = { zdanie: string; obecna: boolean; przypisy?: Przypis[] };

export type Stanowisko = { opis: string; przypisy: Przypis[] };

export type SekcjaOrzecznictwo = SekcjaZPrzypisem & {
  stanowisko: "dominujace" | "rozbiezne" | "jednolite" | "brak";
  stanowiska?: Stanowisko[];
};

export type Analiza = {
  ustalenie: SekcjaZPrzypisem;
  podstawa: SekcjaZPrzypisem;
  warunek: SekcjaZPrzypisem;
  orzecznictwo: SekcjaOrzecznictwo;
  luka: SekcjaWarunkowa;
  kierunek: SekcjaWarunkowa;
};

export type RamkaAnaliza = Wspolne & {
  typ: "lex.analiza";
  sekcje: Analiza;
  rejestr_przypisow: { nr: number; identyfikator_stabilny: string }[];
  kolejnosc_repozytoriow: Repozytorium[];
  wariantowe: boolean;
  budzet_niepelny: boolean;
  zastrzezenie: string;
  walidacja: { u2: "przeszla" | "nieudana"; poprawek: number };
};

export type PowodStopu = "pokrycie" | "limit_rund" | "limit_czasu" | "budzet" | "brak_postepu";

export type RamkaZakonczono = Wspolne & {
  typ: "lex.zakonczono";
  powod: PowodStopu;
  powod_tekst: string;
  rund_wykonanych: number;
  czas_calkowity_ms: number;
  trafien_lacznie: number;
  zapytania_wykonane: WywolanieSzukaj[];
  zuzycie: Record<string, number>;
};

export type RamkaBlad = Wspolne & {
  typ: "lex.blad";
  kod: string;
  komunikat: string;
  mozna_ponowic: boolean;
};

export type Ramka =
  | RamkaRozbior
  | RamkaPytanie
  | RamkaPostep
  | RamkaTrafienia
  | RamkaAnaliza
  | RamkaZakonczono
  | RamkaBlad;

/* ─────────────────────────────── stan tury ─────────────────────────────── */

export type StanPytania = {
  ramka: RamkaPytanie;
  /** Co użytkownik zrobił. `pominieto` = kliknął „szukaj mimo to”. */
  odpowiedz: { wybrana_opcja?: string; tekst?: string; pominieto?: boolean } | null;
};

export type Zbior = {
  rekordy: Rekord[];
  liczba_wszystkich: number | null;
  zakres_liczby: "okno" | "baza" | null;
  pokazano_od: number;
  fasety: Fasety | null;
};

export type Tura = {
  numer: number;
  fraza: string;
  rozbior: RamkaRozbior | null;
  pytania: StanPytania[];
  rundy: RamkaPostep[];
  zbiory: Record<Repozytorium, Zbior>;
  analiza: RamkaAnaliza | null;
  zakonczono: RamkaZakonczono | null;
  blad: RamkaBlad | null;
  /** Czas do pierwszej widocznej karty — pomiar odbiorczy, w ms od startu tury. */
  pierwsze_trafienie_ms: number | null;
  start_ms: number;
};

export type StanRozmowy = {
  id_sesji: string | null;
  tury: Tura[];
  /** Numer ostatniej ramki — do wznowienia przez `Last-Event-ID`. */
  ostatni_nr: number;
  pracuje: boolean;
};

function pustyZbior(): Zbior {
  return { rekordy: [], liczba_wszystkich: null, zakres_liczby: null, pokazano_od: 0, fasety: null };
}

export function pustaTura(numer: number, fraza: string, start_ms: number): Tura {
  return {
    numer,
    fraza,
    rozbior: null,
    pytania: [],
    rundy: [],
    zbiory: {
      przepisy: pustyZbior(),
      orzecznictwo: pustyZbior(),
      komentarze: pustyZbior(),
      linie: pustyZbior(),
    },
    analiza: null,
    zakonczono: null,
    blad: null,
    pierwsze_trafienie_ms: null,
    start_ms,
  };
}

export const STAN_POCZATKOWY: StanRozmowy = {
  id_sesji: null,
  tury: [],
  ostatni_nr: 0,
  pracuje: false,
};

/* ──────────────────────────────── zdarzenia ─────────────────────────────── */

export type Zdarzenie =
  | { rodzaj: "nowa_tura"; fraza: string; teraz_ms: number }
  | { rodzaj: "ramka"; ramka: Ramka; teraz_ms: number }
  | { rodzaj: "odpowiedz_na_pytanie"; id_pytania: string; wybrana_opcja?: string; tekst?: string; pominieto?: boolean }
  | { rodzaj: "rozlaczono" }
  | { rodzaj: "przywroc"; stan: StanRozmowy };

/** Zwraca kopię stanu z podmienioną ostatnią turą. */
function zTura(stan: StanRozmowy, zmien: (t: Tura) => Tura): StanRozmowy {
  if (!stan.tury.length) return stan;
  const tury = stan.tury.slice();
  tury[tury.length - 1] = zmien(tury[tury.length - 1]);
  return { ...stan, tury };
}

export function reduktor(stan: StanRozmowy, z: Zdarzenie): StanRozmowy {
  switch (z.rodzaj) {
    case "przywroc":
      return z.stan;

    case "nowa_tura":
      // Doprecyzowanie DOPISUJE turę, nie kasuje poprzedniej — bez tego
      // dopytywanie nie ma dokąd wrócić i cała rozmowa traci sens.
      return {
        ...stan,
        pracuje: true,
        tury: [...stan.tury, pustaTura(stan.tury.length + 1, z.fraza, z.teraz_ms)],
      };

    case "rozlaczono":
      return { ...stan, pracuje: false };

    case "odpowiedz_na_pytanie":
      // Odpowiedź (także pominięcie) wznawia bieg — okno wraca do stanu pracy.
      return zTura({ ...stan, pracuje: true }, (t) => ({
        ...t,
        pytania: t.pytania.map((p) =>
          p.ramka.id_pytania === z.id_pytania
            ? {
                ...p,
                odpowiedz: {
                  wybrana_opcja: z.wybrana_opcja,
                  tekst: z.tekst,
                  pominieto: z.pominieto,
                },
              }
            : p,
        ),
      }));

    case "ramka": {
      const r = z.ramka;
      const po = {
        ...stan,
        id_sesji: r.id_sesji || stan.id_sesji,
        ostatni_nr: Math.max(stan.ostatni_nr, r.nr || 0),
      };
      switch (r.typ) {
        case "lex.rozbior":
          return zTura(po, (t) => ({ ...t, rozbior: r }));

        case "lex.pytanie":
          // Powtórka tej samej ramki po wznowieniu nie może zdublować pytania.
          return zTura(po, (t) =>
            t.pytania.some((p) => p.ramka.id_pytania === r.id_pytania)
              ? t
              : { ...t, pytania: [...t.pytania, { ramka: r, odpowiedz: null }] },
          );

        case "lex.postep_wyszukiwania":
          return zTura(po, (t) =>
            t.rundy.some((x) => x.nr === r.nr) ? t : { ...t, rundy: [...t.rundy, r] },
          );

        case "lex.trafienia_czastkowe": {
          return zTura(po, (t) => {
            const stary = t.zbiory[r.repozytorium];
            // Klucz stabilny broni przed dublem po wznowieniu strumienia.
            const znane = new Set(stary.rekordy.map((x) => x.identyfikator_stabilny));
            const nowe = r.rekordy.filter((x) => !znane.has(x.identyfikator_stabilny));
            const rekordy = r.przyrostowo ? [...stary.rekordy, ...nowe] : r.rekordy;
            return {
              ...t,
              pierwsze_trafienie_ms:
                t.pierwsze_trafienie_ms ?? (rekordy.length ? z.teraz_ms - t.start_ms : null),
              zbiory: {
                ...t.zbiory,
                [r.repozytorium]: {
                  rekordy,
                  // Kontrakt § 3.2: null zostaje null. Nigdy nie podstawiamy
                  // długości tablicy — użytkownik czytałby okno jak całą bazę.
                  liczba_wszystkich: r.liczba_wszystkich_w_repozytorium,
                  zakres_liczby: r.zakres_liczby ?? null,
                  pokazano_od: r.pokazano_od,
                  fasety: r.fasety ?? stary.fasety,
                },
              },
            };
          });
        }

        case "lex.analiza":
          return zTura(po, (t) => ({ ...t, analiza: r }));

        case "lex.zakonczono":
          return { ...zTura(po, (t) => ({ ...t, zakonczono: r })), pracuje: false };

        case "lex.blad":
          return { ...zTura(po, (t) => ({ ...t, blad: r })), pracuje: false };
      }
      return po;
    }
  }
}

/* ───────────────────────── wyprowadzenie roli karty ──────────────────────── */

export type RolaKarty =
  | "podstawa_glowna"
  | "przeslanka"
  | "wyjatek"
  | "stanowisko_dominujace"
  | "stanowisko_odmienne"
  | "kontrargument"
  | "uzupelniajace";

export const NAZWA_ROLI: Record<RolaKarty, string> = {
  podstawa_glowna: "podstawa główna",
  przeslanka: "przesłanka",
  wyjatek: "wyjątek",
  stanowisko_dominujace: "stanowisko dominujące",
  stanowisko_odmienne: "stanowisko odmienne",
  kontrargument: "kontrargument",
  uzupelniajace: "materiał uzupełniający",
};

export type OpisRoli = {
  rola: RolaKarty;
  /** Zdanie omówienia, które tę kartę cytuje — nie tekst dopisany przez widok. */
  dlaczego: string;
  /** Identyfikator karty przeciwnej przy rozbieżności orzecznictwa. */
  przeciwna: string | null;
  /** Numery przypisów prowadzące do tej karty. */
  numery: number[];
};

/**
 * Kontrakt (§ 11.2) świadomie nie ustala roli karty — a zlecenie jej wymaga.
 * Rola jest więc WYPROWADZANA z tego, która sekcja omówienia kartę cytuje.
 * Nic tu nie jest zmyślane: uzasadnienie to zdanie modelu, nie nowy tekst.
 */
export function roleKart(analiza: RamkaAnaliza | null): Map<string, OpisRoli> {
  const mapa = new Map<string, OpisRoli>();
  if (!analiza) return mapa;
  const s = analiza.sekcje;

  const dopisz = (
    przypisy: Przypis[] | undefined,
    rola: RolaKarty,
    dlaczego: string,
    przeciwna: string | null = null,
  ) => {
    for (const p of przypisy || []) {
      const stary = mapa.get(p.trafienie);
      // Pierwsza sekcja, która kartę cytuje, nadaje rolę; kolejne dokładają
      // numer przypisu. Wyjątek: stanowisko odmienne przebija rolę słabszą,
      // bo sprzeczność musi być widoczna, choćby karta padła wcześniej.
      if (!stary || (rola === "stanowisko_odmienne" && stary.rola !== "stanowisko_odmienne")) {
        mapa.set(p.trafienie, {
          rola,
          dlaczego,
          przeciwna,
          numery: [...new Set([...(stary?.numery || []), p.nr])].sort((a, b) => a - b),
        });
      } else {
        stary.numery = [...new Set([...stary.numery, p.nr])].sort((a, b) => a - b);
      }
    }
  };

  dopisz(s.ustalenie.przypisy, "podstawa_glowna", s.ustalenie.zdanie);
  dopisz(s.podstawa.przypisy, "podstawa_glowna", s.podstawa.zdanie);
  dopisz(s.warunek.przypisy, "przeslanka", s.warunek.zdanie);

  const o = s.orzecznictwo;
  if (o.stanowisko === "rozbiezne" && (o.stanowiska?.length || 0) >= 2) {
    const st = o.stanowiska as Stanowisko[];
    // Pierwsze stanowisko to linia dominująca, każde kolejne — odmienna.
    // Karty dostają wzajemne odsyłacze, żeby sprzeczność dało się przejść
    // w obie strony, a nie tylko obejrzeć w jednej ramce.
    const pierwszy = st[0].przypisy[0]?.trafienie || null;
    st.forEach((x, i) => {
      const inny = i === 0 ? st[1]?.przypisy[0]?.trafienie || null : pierwszy;
      dopisz(x.przypisy, i === 0 ? "stanowisko_dominujace" : "stanowisko_odmienne", x.opis, inny);
    });
  } else {
    dopisz(
      o.przypisy,
      o.stanowisko === "brak" ? "uzupelniajace" : "stanowisko_dominujace",
      o.zdanie,
    );
  }

  if (s.kierunek.obecna) dopisz(s.kierunek.przypisy, "kontrargument", s.kierunek.zdanie);
  return mapa;
}

/** Identyfikator kotwicy w drzewie strony — jedyne źródło `id` dla kart. */
export function kotwicaKarty(identyfikator_stabilny: string): string {
  return "traf-" + identyfikator_stabilny.replace(/[^\w-]+/g, "_");
}

/* ──────────────────────────── stan w adresie ──────────────────────────── */

/** Kontrakt § 4 specyfikacji: stan w adresie, pushState (przycisk wstecz działa). */
export function adresRozmowy(base: string, fraza: string, rep: Repozytorium | null, tura: number): string {
  const a = new URL(base);
  a.searchParams.set("q", fraza);
  if (rep) a.searchParams.set("rep", rep);
  else a.searchParams.delete("rep");
  if (tura > 1) a.searchParams.set("tura", String(tura));
  else a.searchParams.delete("tura");
  return a.toString();
}

/**
 * Licznik „pokazano 15 z 342”. Bez `liczba_wszystkich` — bez kłamstwa.
 *
 * Drugi warunek nie jest ostrożnością na wyrost. Pomiar 05.09.2026:
 * `narzedzie_szukaj` przy zapytaniu o przepisy oddaje dwanaście rekordów
 * i jednocześnie `liczba_wszystkich = 0` z zakresem `baza`. Wypisanie tego
 * wprost dałoby „pokazano 12 z 0 w bazie” — zdanie, które podważa wszystko,
 * co obok niego stoi. Liczba mniejsza od tego, co widać, jest nieużyteczna
 * i okno mówi to wprost, zamiast ją pokazywać albo po cichu poprawiać.
 */
export function licznikZbioru(z: Zbior): string {
  const widoczne = z.rekordy.length;
  if (z.liczba_wszystkich === null || z.liczba_wszystkich < widoczne) {
    return `pokazano ${widoczne} — liczby wszystkich trafień usługa nie podaje`;
  }
  const skad = z.zakres_liczby === "baza" ? "w bazie" : "w przeszukanym oknie";
  return `pokazano ${widoczne} z ${z.liczba_wszystkich.toLocaleString("pl-PL")} ${skad}`;
}
