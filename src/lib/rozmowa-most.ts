/**
 * Most strumienia rozmowy — nadajnik ramek kontraktu KONTRAKT-ROZMOWY.md 1.0.0.
 *
 * Docelowo strumień nadaje silnik analityczny (`LEX_ROZMOWA_URL` + `/rozmowa`).
 * Dopóki go nie ma, most składa ramki sam, ale **materiał bierze z żywej bazy**
 * przez API LEX (`/narzedzie_szukaj`, `/orzeczenie`) — żadne trafienie,
 * sygnatura ani treść nie powstaje tu z niczego.
 *
 * Podział ról jest ostry: ten plik odpowiada za rundy, budżety i kształt ramek.
 * Omówienie analityczne (`lex.analiza`) układa model w silniku; most go tylko
 * przenosi i — gdy budżet czasu nie starczy — zamyka turę powodem `limit_czasu`,
 * zamiast dopisywać cokolwiek od siebie.
 */

import { randomUUID } from "crypto";

const API = process.env.LEX_API_URL || "http://10.66.0.2:8761";
const TOKEN = process.env.LEX_API_TOKEN || "";
const API_LIMIT_MS = Number(process.env.LEX_API_LIMIT_MS || 30_000);

/** Budżety — kontrakt § 9. Środowisko nadpisuje po nazwie z kontraktu. */
function budzet(nazwa: string, domyslnie: number): number {
  const v = process.env["DANACO_LEX_ROZMOWA_" + nazwa.toUpperCase()];
  const n = v === undefined ? NaN : Number(v);
  return Number.isFinite(n) && n > 0 ? n : domyslnie;
}

export const BUDZET = {
  rundy_maks: budzet("rundy_maks", 6),
  rundy_maks_zlozone: budzet("rundy_maks_zlozone", 10),
  czas_do_pierwszego_wyniku_s: budzet("czas_do_pierwszego_wyniku_s", 20),
  czas_calkowity_s: budzet("czas_calkowity_s", 90),
  brak_postepu_rund: budzet("brak_postepu_rund", 2),
  pytania_maks_sesja: budzet("pytania_maks_sesja", 2),
  pytania_maks_tura: budzet("pytania_maks_tura", 1),
  pytanie_ttl_s: budzet("pytanie_ttl_s", 120),
  prog_dopytania: budzet("prog_dopytania", 0.5),
  limit_domyslny: budzet("limit_domyslny", 12),
  limit_maks: budzet("limit_maks", 50),
  wywolan_szukaj_maks: budzet("wywolan_szukaj_maks", 24),
  sesja_ttl_s: budzet("sesja_ttl_s", 900),
  bufor_ramek: budzet("bufor_ramek", 500),
  sse_retry_ms: budzet("sse_retry_ms", 3000),
  sse_puls_s: budzet("sse_puls_s", 15),
};

export type Repozytorium = "przepisy" | "orzecznictwo" | "komentarze" | "linie";

export const POWODY: Record<string, string> = {
  pokrycie: "Zakończono: każdy rozpoznany wątek zapytania ma trafienie.",
  limit_rund: "Zakończono po {n} rundach (limit {m}). Wyniki mogą być niepełne.",
  limit_czasu: "Zakończono po {s} s (limit {l} s). Wyniki mogą być niepełne.",
  budzet: "Zakończono: wyczerpany budżet sesji. Wyniki mogą być niepełne.",
  brak_postepu: "Zakończono: dwie kolejne rundy nie przyniosły nowych trafień.",
};

/* ───────────────────────────── łącze do API LEX ───────────────────────────── */

async function lex<T>(sciezka: string, dane: Record<string, unknown>): Promise<T | null> {
  if (!TOKEN) return null;
  const stoper = new AbortController();
  const budzik = setTimeout(() => stoper.abort(), API_LIMIT_MS);
  try {
    const odp = await fetch(API + sciezka, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Danaco-Lex-Token": TOKEN },
      body: JSON.stringify(dane),
      signal: stoper.signal,
      cache: "no-store",
    });
    if (!odp.ok) return null;
    return (await odp.json()) as T;
  } catch {
    return null;
  } finally {
    clearTimeout(budzik);
  }
}

/* ───────────────────── rozbiór zapytania na wymiary ───────────────────── */

const RODZAJE: { rodzaj: string; wzor: RegExp; nazwa: (m: RegExpMatchArray) => string }[] = [
  {
    rodzaj: "jednostka_redakcyjna",
    // Litery polskie w klasie po obu stronach wielkości — brak wielkich liter
    // polskich był wadą starego dopasowania (specyfikacja § 7).
    wzor: /\bart(?:\.|yku[łl]\w*)?\s*(\d+[a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ]*(?:\s*[¹²³⁴⁵⁶⁷⁸⁹]|\^\d+|\(\d+\))?)/gi,
    nazwa: (m) => "art. " + m[1].trim(),
  },
  {
    rodzaj: "sad",
    wzor: /\b(S[ąa]d(?:u|em|owi)?\s+Najwy[żz]sz\w+|SN|NSA|Trybuna[łl]\w*\s+Konstytucyjn\w+|TK|WSA)\b/g,
    nazwa: (m) => m[1],
  },
  {
    rodzaj: "termin",
    wzor: /\b(przedawnie\w+|termin\w*|bieg\s+terminu|prekluz\w+)\b/gi,
    nazwa: (m) => m[1].toLowerCase(),
  },
  {
    rodzaj: "kwota",
    wzor: /\b(\d[\d\s]*(?:,\d+)?)\s*(z[łl]|PLN|tys\.|mln)\b/gi,
    nazwa: (m) => m[0].trim(),
  },
  {
    rodzaj: "okres",
    wzor: /\b(?:od|po|przed|w)\s+(\d{4})\s*(?:r\.|roku)?\b/gi,
    nazwa: (m) => "rok " + m[1],
  },
];

/** Sygnatura w pytaniu (np. „III CZP 26/24”) — wskazuje konkretne orzeczenie. */
const WZOR_SYGNATURY = /\b([IVXLC]{1,5}|K|P|U|SK|Kp|Kpt)\s+([A-ZŁŚŻŹĆĄĘÓ]{1,5}(?:\/[A-Za-zŁŚŻŹĆĄĘÓ]{1,4})?)\s+(\d+)\/(\d{2,4})\b/;

export type Wymiar = { id: string; nazwa: string; rodzaj: string; wartosc_rozpoznana: string | null };

export function rozbierz(fraza: string): {
  wymiary: Wymiar[];
  ocena: number;
  zlozone: boolean;
  sygnatura: string | null;
  zbiory: Repozytorium[];
} {
  const wymiary: Wymiar[] = [];
  const widziane = new Set<string>();
  const dodaj = (nazwa: string, rodzaj: string, wartosc: string | null) => {
    const klucz = rodzaj + "|" + nazwa.toLowerCase();
    if (widziane.has(klucz) || wymiary.length >= 8) return;
    widziane.add(klucz);
    wymiary.push({ id: "w" + (wymiary.length + 1), nazwa, rodzaj, wartosc_rozpoznana: wartosc });
  };

  const sygn = fraza.match(WZOR_SYGNATURY);
  if (sygn) dodaj(sygn[0], "instytucja", sygn[0]);

  for (const r of RODZAJE) {
    r.wzor.lastIndex = 0;
    let m: RegExpMatchArray | null;
    while ((m = r.wzor.exec(fraza)) !== null) {
      dodaj(r.nazwa(m), r.rodzaj, r.rodzaj === "jednostka_redakcyjna" ? r.nazwa(m) : null);
      if (r.wzor.lastIndex === m.index) r.wzor.lastIndex++;
    }
  }

  // Wątek główny: fraza bez słów funkcyjnych. To on niesie instytucję prawną
  // i bez niego rozbiór pustego zapytania nie miałby ani jednego wymiaru.
  //
  // `\b` w JavaScripcie liczy granicę słowa po ASCII, więc `\bsą\b` trafiało
  // w środek wyrazu „sąsiad" i zostawiało „siad". Granicę wyznaczamy więc
  // jawnie: początek/koniec albo znak spoza polskiego alfabetu.
  const GRANICA = "(?:^|[^a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ0-9])";
  const KONIEC = "(?![a-ząćęłńóśźżA-ZĄĆĘŁŃÓŚŹŻ0-9])";
  const FUNKCYJNE = "czy|jak|jaki\\w*|kiedy|co|gdzie|dla|oraz|i|w|z|na|o|do|od|po|przez|jest|są|się|mi|za|kto";
  const rdzen = fraza
    .replace(WZOR_SYGNATURY, " ")
    .replace(new RegExp(`${GRANICA}(?:${FUNKCYJNE})${KONIEC}`, "gi"), " ")
    .replace(/\s+/g, " ")
    .trim();
  if (rdzen) dodaj(rdzen.slice(0, 90), "instytucja", null);

  // Określoność: im więcej rozpoznanych kotwic twardych (sygnatura, artykuł,
  // sąd), tym mniej sensu ma dopytywanie. Próg z kontraktu = 0,50.
  const twarde = wymiary.filter((w) =>
    ["jednostka_redakcyjna", "sad", "kwota", "okres"].includes(w.rodzaj),
  ).length;
  const dlugosc = fraza.trim().split(/\s+/).length;
  let ocena = sygn ? 0.95 : Math.min(0.95, 0.18 + twarde * 0.28 + Math.min(dlugosc, 14) * 0.022);
  ocena = Math.round(ocena * 100) / 100;

  const zlozone = wymiary.length >= 4 || dlugosc >= 18;
  const zbiory: Repozytorium[] = sygn
    ? ["orzecznictwo", "przepisy", "linie", "komentarze"]
    : ["przepisy", "orzecznictwo", "komentarze", "linie"];

  return { wymiary, ocena, zlozone, sygnatura: sygn ? sygn[0] : null, zbiory };
}

export function slownieOkreslonosc(o: number): "ogolne" | "czesciowo_okreslone" | "okreslone" {
  return o < 0.34 ? "ogolne" : o < 0.67 ? "czesciowo_okreslone" : "okreslone";
}

/* ───────────────── plan rund: co dokładnie idzie do bazy ───────────────── */

export type Runda = {
  /** `klucz` = odczyt po sygnaturze; `szukaj` = narzędzie pełnotekstowe. */
  rodzaj: "klucz" | "szukaj";
  zapytanie: string;
  zbiory: Repozytorium[];
  filtry: Record<string, unknown>;
  limit: number;
  opis: string;
  wymiary: string[];
};

export function planRund(fraza: string, r: ReturnType<typeof rozbierz>, maks: number): Runda[] {
  const plan: Runda[] = [];
  const L = BUDZET.limit_domyslny;

  // Sygnatura idzie ODCZYTEM PO KLUCZU, nie wyszukiwaniem pełnotekstowym.
  // Pomiar: `narzedzie_szukaj("III CZP 26/24")` rozbija sygnaturę na tokeny
  // („iii" AND „czp" AND „26" AND „24"), trafia w 45 571 kandydatów i oddaje
  // zero. Odczyt po kluczu oddaje to jedno orzeczenie w ułamku sekundy.
  if (r.sygnatura) {
    plan.push({
      rodzaj: "klucz",
      zapytanie: r.sygnatura,
      zbiory: ["orzecznictwo"],
      filtry: {},
      limit: 1,
      opis: `otwieram orzeczenie o sygnaturze ${r.sygnatura}`,
      wymiary: [r.wymiary[0]?.id].filter(Boolean) as string[],
    });
  }

  // Repozytoria idą OSOBNO, a nie jednym zapytaniem o wszystko naraz.
  // Powód jest mierzalny: jedno zapytanie o cztery zbiory trwa 17,4 s,
  // samo o przepisy — 6,5 s. Przy jednym zapytaniu pierwsza karta pojawia
  // się na granicy dwudziestosekundowego warunku odbioru; przy rozbiciu
  // podstawa prawna jest na ekranie w siódmej sekundzie, a reszta dochodzi.
  // Rozbicie jest też zgodne z § 4 specyfikacji: osobne zapytanie i limit
  // na każde repozytorium.
  plan.push({
    rodzaj: "szukaj",
    zapytanie: fraza,
    zbiory: ["przepisy"],
    filtry: {},
    limit: L,
    opis: "szukam podstawy prawnej do całego pytania",
    wymiary: r.wymiary.map((w) => w.id),
  });
  plan.push({
    rodzaj: "szukaj",
    zapytanie: fraza,
    zbiory: ["orzecznictwo"],
    filtry: {},
    limit: L,
    opis: "szukam orzecznictwa do całego pytania",
    wymiary: r.wymiary.map((w) => w.id),
  });
  plan.push({
    rodzaj: "szukaj",
    zapytanie: fraza,
    zbiory: ["komentarze", "linie"],
    filtry: {},
    limit: L,
    opis: "sprawdzam piśmiennictwo i linie orzecznicze",
    wymiary: r.wymiary.map((w) => w.id),
  });

  const jednostki = r.wymiary.filter((w) => w.rodzaj === "jednostka_redakcyjna");
  for (const j of jednostki.slice(0, 2)) {
    plan.push({
      rodzaj: "szukaj",
      zapytanie: j.nazwa,
      zbiory: ["przepisy", "komentarze"],
      filtry: {},
      limit: L,
      opis: `pobieram brzmienie i komentarze do ${j.nazwa}`,
      wymiary: [j.id],
    });
  }

  const sady = r.wymiary.filter((w) => w.rodzaj === "sad");
  const rdzen = r.wymiary.find((w) => w.rodzaj === "instytucja" && w.nazwa !== r.sygnatura);
  if (sady.length && rdzen) {
    plan.push({
      rodzaj: "szukaj",
      zapytanie: rdzen.nazwa,
      zbiory: ["orzecznictwo"],
      filtry: { sad_typ: sady[0].nazwa.toUpperCase().startsWith("S") ? "SN" : sady[0].nazwa },
      limit: L,
      opis: `szukam orzecznictwa ${sady[0].nazwa} o: ${rdzen.nazwa}`,
      wymiary: [sady[0].id, rdzen.id],
    });
  }

  if (rdzen) {
    plan.push({
      rodzaj: "szukaj",
      zapytanie: rdzen.nazwa,
      zbiory: ["linie", "komentarze"],
      filtry: {},
      limit: L,
      opis: `sprawdzam linie orzecznicze i piśmiennictwo do: ${rdzen.nazwa}`,
      wymiary: [rdzen.id],
    });
  }

  const terminy = r.wymiary.filter((w) => w.rodzaj === "termin");
  if (terminy.length && rdzen) {
    plan.push({
      rodzaj: "szukaj",
      zapytanie: `${terminy[0].nazwa} ${rdzen.nazwa}`,
      zbiory: ["orzecznictwo", "przepisy"],
      filtry: {},
      limit: L,
      opis: `domykam wątek terminu: ${terminy[0].nazwa}`,
      wymiary: [terminy[0].id, rdzen.id],
    });
  }

  return plan.slice(0, maks);
}

/* ────────────────── wykonanie rundy przeciw API LEX ────────────────── */

/**
 * Identyfikator stabilny wg kontraktu § 4.1 — `numer_kanon` przed `numer`.
 * Narzędzie API wylicza go samo; ta funkcja jest zapasem na wypadek rekordu
 * z innej trasy i jednym miejscem, w którym reguła jest zapisana po naszej stronie.
 */
export function identyfikator(rep: Repozytorium, w: Record<string, unknown>): string | null {
  if (rep === "przepisy") {
    const akt = String(w.akt_skrot || "").trim();
    const numer = String(w.numer_kanon || w.numer || "").trim();
    return akt && numer ? `przepis:${akt}:${numer}` : null;
  }
  const id = w.id;
  if (id === undefined || id === null || id === "") return null;
  const przedrostek = rep === "orzecznictwo" ? "orzeczenie" : rep === "komentarze" ? "komentarz" : "linia";
  return `${przedrostek}:${id}`;
}

/**
 * Slug jednostki — kontrakt § 7.2. Obecne `art-${numer}` sklejało `1029^1`
 * do `art-10291` i myliło art. 1029¹ z art. 10291; tu daszek staje się myślnikiem.
 */
export function slugJednostki(numer_kanon: string | null, numer: string): string {
  const zrodlo = (numer_kanon || numer || "").toString().trim();
  return "art-" + zrodlo.toLowerCase().replace(/\^/g, "-").replace(/[^\w-]+/g, "-");
}

export type ZwrotRundy = {
  trafienia: Record<Repozytorium, Record<string, unknown>[]>;
  liczba_wszystkich: Partial<Record<Repozytorium, number | null>>;
  zakres_liczby: Partial<Record<Repozytorium, "okno" | "baza">>;
  fasety: Record<string, unknown>;
  material_niepelny: boolean;
  czas_ms: number;
};

/**
 * Jedna runda przeciw narzędziu `szukaj` API LEX.
 *
 * Trasa `/narzedzie_szukaj` to narzędzie z parametrami z § 2.2 specyfikacji,
 * zbudowane przez wątek „narzędzie": przyjmuje `zbiory`, `filtry` i `limit`,
 * oddaje rekordy w postaci kontraktowej (`repozytorium`,
 * `identyfikator_stabilny`, `slug_jednostki`, `kolejnosc_w_akcie`) oraz
 * **pełną treść** wraz z licznikami `liczba_wszystkich` i `zakres_liczby`.
 *
 * Poprzednik (`/szukaj_pakiet`) oddawał wyłącznie `migawka`, więc most musiał
 * dociągać treść osobnym wywołaniem na każdy rekord. Tamta droga jest usunięta:
 * dwadzieścia dodatkowych żądań na rundę odsuwało pierwszy widoczny wynik poza
 * dwudziestosekundowy warunek odbioru, a przy nierównym zwrocie groziło
 * pokazaniem migawki jako całości.
 */
const PUSTE_TRAFIENIA = (): Record<Repozytorium, Record<string, unknown>[]> => ({
  przepisy: [],
  orzecznictwo: [],
  komentarze: [],
  linie: [],
});

/**
 * Odczyt orzeczenia po sygnaturze — trasa kluczowa, poza wyszukiwaniem.
 *
 * Użytkownik, który wpisuje „III CZP 26/24", nie prosi o wyszukiwanie, tylko
 * o jeden dokument. Puszczanie takiego pytania przez pełny tekst jest błędem
 * merytorycznym i mierzalnym: narzędzie rozbija sygnaturę na cztery tokeny
 * i zwraca zero mimo 45 571 kandydatów.
 */
async function odczytPoSygnaturze(sygnatura: string): Promise<ZwrotRundy> {
  const t0 = Date.now();
  const odp = await lex<Record<string, unknown>>("/orzeczenie", {
    sygnatura,
    od: 0,
    dlugosc: 20000,
  });
  const trafienia = PUSTE_TRAFIENIA();
  if (odp && odp.znaleziono !== false && odp.id !== undefined) {
    const tekst = String(odp.tekst || "");
    const teza = String(odp.teza || "");
    trafienia.orzecznictwo = [
      {
        ...odp,
        repozytorium: "orzecznictwo",
        identyfikator_stabilny: `orzeczenie:${odp.id}`,
        ranga: 1,
        warstwy: ["klucz-sygnatura"],
        tresc_pelna: teza || tekst,
        teza_zrodlo: teza ? "teza" : "sentencja",
        znakow_calosci: Number(odp.tekst_znakow ?? tekst.length) || tekst.length,
        znakow_przekazanych: (teza || tekst).length,
        calosc: Boolean(teza) || tekst.length >= Number(odp.tekst_znakow ?? tekst.length),
      },
    ];
  }
  return {
    trafienia,
    liczba_wszystkich: { orzecznictwo: trafienia.orzecznictwo.length },
    zakres_liczby: { orzecznictwo: "baza" },
    fasety: {},
    material_niepelny: false,
    czas_ms: Date.now() - t0,
  };
}

export async function wykonajRunde(runda: Runda): Promise<ZwrotRundy> {
  if (runda.rodzaj === "klucz") return odczytPoSygnaturze(runda.zapytanie);

  const t0 = Date.now();
  const dane: Record<string, unknown> = {
    zapytanie: runda.zapytanie,
    zbiory: runda.zbiory,
    limit: Math.min(runda.limit, BUDZET.limit_maks),
    od: 0,
    // Wymaganie przekrojowe kontraktu: serwer nie ucina treści.
    tresc_pelna: true,
    ...runda.filtry,
  };

  const odp = await lex<{
    trafienia?: Record<string, Record<string, unknown>[]>;
    liczba_wszystkich?: Record<string, number>;
    zakres_liczby?: Record<string, "okno" | "baza">;
    fasety?: Record<string, unknown>;
    material_niepelny?: boolean;
  }>("/narzedzie_szukaj", dane);

  const puste = PUSTE_TRAFIENIA();
  if (!odp) {
    return {
      trafienia: puste,
      liczba_wszystkich: {},
      zakres_liczby: {},
      fasety: {},
      material_niepelny: false,
      czas_ms: Date.now() - t0,
    };
  }

  const liczby: Partial<Record<Repozytorium, number | null>> = {};
  const zakresy: Partial<Record<Repozytorium, "okno" | "baza">> = {};
  for (const rep of runda.zbiory) {
    puste[rep] = odp.trafienia?.[rep] || [];
    const n = odp.liczba_wszystkich?.[rep];
    liczby[rep] = typeof n === "number" ? n : null;
    zakresy[rep] = odp.zakres_liczby?.[rep];
  }

  return {
    trafienia: puste,
    liczba_wszystkich: liczby,
    zakres_liczby: zakresy,
    fasety: odp.fasety || {},
    material_niepelny: Boolean(odp.material_niepelny),
    czas_ms: Date.now() - t0,
  };
}

/* ─────────────────────────── ramki i nadajnik ─────────────────────────── */

export type Nadajnik = {
  id_sesji: string;
  nr: number;
  wyslij: (typ: string, dane: Record<string, unknown>) => void;
  puls: () => void;
};

export function nadajnik(zapis: (tekst: string) => void, id_sesji: string = randomUUID()): Nadajnik {
  const n: Nadajnik = {
    id_sesji,
    nr: 0,
    wyslij(typ, dane) {
      n.nr += 1;
      const koperta = { typ, id_sesji: n.id_sesji, nr: n.nr, czas: new Date().toISOString(), ...dane };
      zapis(`id: ${n.nr}\nevent: ${typ}\ndata: ${JSON.stringify(koperta)}\n\n`);
    },
    // Puls NIE podnosi numeru — inaczej wznowienie po `Last-Event-ID`
    // przeskakiwałoby ramki z treścią (kontrakt § 2.1).
    puls() {
      zapis(`: puls ${new Date().toISOString()}\n\n`);
    },
  };
  return n;
}

/** Czy wolno dopytać — kontrakt § 9: próg 0,50 i limity liczby pytań. */
export function wolnoDopytac(ocena: number, zadanych_sesja: number, zadanych_tura: number): boolean {
  return (
    ocena < BUDZET.prog_dopytania &&
    zadanych_sesja < BUDZET.pytania_maks_sesja &&
    zadanych_tura < BUDZET.pytania_maks_tura
  );
}

/**
 * Pytanie doprecyzowujące. Reguła kontraktu jest twarda: pytanie wolno zadać
 * tylko wtedy, gdy odpowiedź ZMIENI ZBIÓR WYNIKÓW. Dlatego opcje są budowane
 * z gałęzi prawa, które realnie rozdzielają zapytanie na inne zbiory bazy,
 * a nie z uprzejmości wobec użytkownika.
 */
export function ulozPytanie(
  fraza: string,
  numer: number,
): { id_pytania: string; tresc: string; opcje: { wartosc: string; etykieta: string; skutek: string }[]; czym_zmienia: string } | null {
  const f = fraza.toLowerCase();
  const galezie: { wartosc: string; etykieta: string; skutek: string; slowa: RegExp }[] = [
    {
      wartosc: "cywilne",
      etykieta: "sprawa cywilna",
      skutek: "zawęzi do Kodeksu cywilnego i orzecznictwa izby cywilnej",
      slowa: /umow|odszkodow|zap[łl]at|w[łl]asnoś|s[ąa]siad|zalanie|najem|spadek|zachowek|wierzyteln/,
    },
    {
      wartosc: "pracy",
      etykieta: "sprawa pracownicza",
      skutek: "zawęzi do Kodeksu pracy i orzecznictwa izby pracy",
      slowa: /prac(a|y|ownik|odawc)|wynagrodzen|zwolnien|wypowiedzen|urlop/,
    },
    {
      wartosc: "karne",
      etykieta: "sprawa karna",
      skutek: "zawęzi do Kodeksu karnego i orzecznictwa izby karnej",
      slowa: /przest[ęe]pstw|kar[ay]|oskar[żz]|wyrok skazuj|kradzie[żz]|oszust/,
    },
    {
      wartosc: "administracyjne",
      etykieta: "sprawa administracyjna",
      skutek: "zawęzi do orzecznictwa sądów administracyjnych i decyzji organów",
      slowa: /decyzj|organ|urz[ąa]d|podatk|budowlan|zezwolen|koncesj/,
    },
  ];

  const trafione = galezie.filter((g) => g.slowa.test(f));
  // Pytanie ma sens tylko wtedy, gdy w grze zostaje więcej niż jedna gałąź.
  // Gdy fraza jednoznacznie wskazuje jedną — pytanie niczego by nie zmieniło.
  const opcje = (trafione.length >= 2 ? trafione : galezie).slice(0, 4);
  if (trafione.length === 1) return null;

  return {
    id_pytania: "p" + numer,
    tresc: "W jakiej sprawie szukasz? Odpowiedź rozdziela zupełnie inne zbiory bazy.",
    opcje: opcje.map(({ wartosc, etykieta, skutek }) => ({ wartosc, etykieta, skutek })),
    czym_zmienia:
      "rozdziela zapytanie na osobne gałęzie prawa — inne akty, inne izby, inne zbiory orzeczeń",
  };
}

/** Odpowiedź użytkownika dopisana do frazy — bez niej dopytanie byłoby ozdobą. */
export function zastosujOdpowiedz(fraza: string, odpowiedz: { wybrana_opcja?: string; tekst?: string; pominieto?: boolean } | null): string {
  if (!odpowiedz || odpowiedz.pominieto) return fraza;
  const dopisek = (odpowiedz.tekst || "").trim() || ETYKIETY_GALEZI[odpowiedz.wybrana_opcja || ""] || "";
  return dopisek ? `${fraza} — ${dopisek}` : fraza;
}

const ETYKIETY_GALEZI: Record<string, string> = {
  cywilne: "sprawa cywilna",
  pracy: "sprawa pracownicza",
  karne: "sprawa karna",
  administracyjne: "sprawa administracyjna",
};
