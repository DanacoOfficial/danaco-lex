/**
 * Pętla jednej tury rozmowy — od rozbioru do zakończenia.
 *
 * Wydzielona z trasy HTTP, żeby dała się odtworzyć w teście bez serwera:
 * `biegTury` dostaje nadajnik i sesję, a oddaje wyłącznie ramki kontraktu.
 */

import {
  BUDZET,
  POWODY,
  type Nadajnik,
  type Repozytorium,
  identyfikator,
  planRund,
  rozbierz,
  slownieOkreslonosc,
  slugJednostki,
  ulozPytanie,
  wolnoDopytac,
  wykonajRunde,
  zastosujOdpowiedz,
} from "./rozmowa-most";
import { czekajNaOdpowiedz, type Sesja } from "./rozmowa-sesje";

const ROZMOWA_URL = process.env.LEX_ROZMOWA_URL || "";

/** Czy strumień ma iść wprost z silnika analitycznego, gdy ten już istnieje. */
export function silnikAnalitycznyGotowy(): boolean {
  return ROZMOWA_URL.length > 0;
}

function tekstPowodu(powod: string, dane: Record<string, number>): string {
  return (POWODY[powod] || powod).replace(/\{(\w)\}/g, (_, k: string) => String(dane[k] ?? ""));
}

/**
 * Rekord w postaci kontraktowej. Pola wspólne § 7.1 są obowiązkowe dla każdego
 * repozytorium; `identyfikator_stabilny` jest kluczem przypisów i kotwic w oknie.
 */
function naKontrakt(
  rep: Repozytorium,
  surowy: Record<string, unknown>,
  ident: string,
): Record<string, unknown> {
  const wspolne = {
    repozytorium: rep,
    identyfikator_stabilny: ident,
    ranga: Number(surowy.ranga ?? 0),
    warstwy: (surowy.warstwy as string[]) || [],
    przypis: (surowy.przypis as string) ?? null,
    licencja: (surowy.licencja as string) || "Danaco LEX",
  };
  if (rep === "przepisy") {
    const numer = String(surowy.numer ?? "");
    const kanon = (surowy.numer_kanon as string) ?? null;
    return {
      ...surowy,
      ...wspolne,
      numer_kanon: kanon,
      slug_jednostki: slugJednostki(kanon, numer),
      // Kolejność redakcyjna, nie liczbowa — art. 505¹ nie ma miejsca
      // w porządku liczbowym (specyfikacja § 6.1).
      kolejnosc_w_akcie: Number(surowy.pozycja ?? 0) || null,
    };
  }
  return { ...surowy, ...wspolne };
}

export type WynikTury = { powod: string; trafien: number; czas_ms: number };

export async function biegTury(
  n: Nadajnik,
  s: Sesja,
  fraza: string,
  opcje: { przerwane: () => boolean },
): Promise<WynikTury> {
  const t0 = Date.now();
  const uplynelo = () => Date.now() - t0;
  const zaDlugo = () => uplynelo() > BUDZET.czas_calkowity_s * 1000;

  /* ── 1. rozbiór ─────────────────────────────────────────────────────── */
  const r = rozbierz(fraza);
  n.wyslij("lex.rozbior", {
    wymiary: r.wymiary,
    ocena_okreslonosci: r.ocena,
    okreslonosc_slownie: slownieOkreslonosc(r.ocena),
    zbiory_planowane: r.zbiory,
    zlozone: r.zlozone,
    plan_rund: [],
  });

  const rund_maks = r.zlozone ? BUDZET.rundy_maks_zlozone : BUDZET.rundy_maks;
  let wariantowe = false;
  let fraza_robocza = fraza;

  /* ── 2. dopytanie, jeśli odpowiedź zmieni zbiór wyników ──────────────── */
  if (wolnoDopytac(r.ocena, s.pytan_w_sesji, 0)) {
    const p = ulozPytanie(fraza, s.pytan_w_sesji + 1);
    if (p) {
      s.pytan_w_sesji += 1;
      n.wyslij("lex.pytanie", {
        ...p,
        czy_mozna_pominac: true,
        pole_wlasne: true,
        zmienia_zbior: true,
        numer_pytania: s.pytan_w_sesji,
      });
      const odp = await czekajNaOdpowiedz(s, p.id_pytania);
      // Pominięcie (przycisk „szukaj mimo to") albo cisza = bieg wariantowy.
      // Zbiór wyników powstaje wtedy bez zawężenia i JEST TAK OZNACZONY.
      wariantowe = Boolean(odp.pominieto);
      fraza_robocza = zastosujOdpowiedz(fraza, odp);
      s.fraza_wzbogacona = fraza_robocza;
    }
  }

  /* ── 3. rundy przeszukania ──────────────────────────────────────────── */
  const plan = planRund(fraza_robocza, rozbierz(fraza_robocza), rund_maks);
  const wykonane: Record<string, unknown>[] = [];
  const pokryte = new Set<string>();
  const wydane_w_turze = new Set<string>();
  const przeszukane = new Set<Repozytorium>();
  const liczby: Partial<Record<Repozytorium, number>> = {};
  let bez_postepu = 0;
  let material_niepelny = false;
  let powod: string | null = null;
  let wywolan = 0;

  for (let i = 0; i < plan.length; i++) {
    if (opcje.przerwane()) return { powod: "przerwane", trafien: wydane_w_turze.size, czas_ms: uplynelo() };
    if (zaDlugo()) { powod = "limit_czasu"; break; }
    if (wywolan >= BUDZET.wywolan_szukaj_maks) { powod = "budzet"; break; }

    const runda = plan[i];
    const zwrot = await wykonajRunde(runda);
    wywolan += 1;
    if (zwrot.material_niepelny) material_niepelny = true;

    let nowych = 0;
    let lacznie = 0;
    for (const rep of runda.zbiory) {
      const surowe = zwrot.trafienia[rep] || [];
      lacznie += surowe.length;
      const nowe: Record<string, unknown>[] = [];
      for (const w of surowe) {
        const ident = String(w.identyfikator_stabilny || "") || identyfikator(rep, w);
        if (!ident || wydane_w_turze.has(ident)) continue;
        wydane_w_turze.add(ident);
        s.wydane.add(ident);
        nowe.push(naKontrakt(rep, w, ident));
      }
      nowych += nowe.length;
      liczby[rep] = (liczby[rep] || 0) + nowe.length;

      if (nowe.length) {
        // Liczba wszystkich i jej zakres pochodzą Z NARZĘDZIA, nie z długości
        // tablicy. Podstawienie tu `nowe.length` byłoby kłamstwem o kompletności
        // bazy — użytkownik czyta „pokazano 12 z 12" jako „tyle jest".
        const razem = zwrot.liczba_wszystkich[rep];
        n.wyslij("lex.trafienia_czastkowe", {
          repozytorium: rep,
          numer_rundy: i + 1,
          rekordy: nowe,
          liczba_wszystkich_w_repozytorium: typeof razem === "number" ? razem : null,
          zakres_liczby: zwrot.zakres_liczby[rep] ?? "okno",
          pokazano_od: 0,
          fasety: (zwrot.fasety as Record<string, unknown>)?.[rep] ?? undefined,
          przyrostowo: true,
        });
      }
    }

    for (const w of runda.wymiary) if (nowych) pokryte.add(w);
    n.wyslij("lex.postep_wyszukiwania", {
      numer_rundy: i + 1,
      rund_maks,
      zapytanie_wykonane: {
        zapytanie: runda.zapytanie,
        zbiory: runda.zbiory,
        filtry: runda.filtry,
        limit: runda.limit,
        od: 0,
      },
      liczba_trafien: lacznie,
      liczba_nowych: nowych,
      opis: `runda ${i + 1}/${rund_maks} — ${runda.opis}`,
      wymiary_pokryte: [...pokryte],
      czas_od_startu_ms: uplynelo(),
    });
    wykonane.push({
      zapytanie: runda.zapytanie,
      zbiory: runda.zbiory,
      filtry: runda.filtry,
      limit: runda.limit,
      od: 0,
    });

    for (const rep of runda.zbiory) przeszukane.add(rep);

    bez_postepu = nowych === 0 ? bez_postepu + 1 : 0;
    if (bez_postepu >= BUDZET.brak_postepu_rund) { powod = "brak_postepu"; break; }

    // „Pokrycie" znaczy dwie rzeczy naraz: każdy rozpoznany wątek ma trafienie
    // ORAZ każde zapowiedziane repozytorium zostało przeszukane. Sam warunek
    // wątków wystarczał, żeby zamknąć turę po jednej rundzie o przepisy —
    // a użytkownik dostawał komunikat o pełnym pokryciu, nie widząc ani jednego
    // orzeczenia. To byłby fałszywy komunikat o kompletności.
    const watkiPokryte = r.wymiary.length > 0 && r.wymiary.every((w) => pokryte.has(w.id));
    const zbioryPrzeszukane = r.zbiory.every((rep) => przeszukane.has(rep));
    if (watkiPokryte && zbioryPrzeszukane) { powod = "pokrycie"; break; }
    if (i + 1 >= rund_maks) { powod = "limit_rund"; break; }
  }
  if (!powod) powod = "limit_rund";

  /* ── 4. omówienie analityczne ───────────────────────────────────────── */
  // Omówienie układa model w silniku analitycznym, na materiale ograniczonym
  // do zbioru wydanego wyżej. Dopóki silnik nie wystawia trasy `/rozmowa`,
  // most NIE PODSTAWIA nic w to miejsce — zamiast omówienia idzie powód
  // zakończenia. Zmyślone omówienie byłoby gorsze niż jego brak.
  let analiza_byla = false;
  if (ROZMOWA_URL) {
    const a = await pobierzAnalize(fraza_robocza, [...wydane_w_turze], BUDZET.czas_calkowity_s * 1000 - uplynelo());
    if (a) {
      // Walidator U2 po stronie mostu: przypis spoza zbioru wydanego z bazy
      // unieważnia całe omówienie. Sygnatura ani artykuł nie mogą powstać
      // z pamięci modelu — tylko ze zbioru, który realnie poszedł na stronę.
      const obce = przypisySpozaZbioru(a, wydane_w_turze);
      if (obce.length === 0) {
        n.wyslij("lex.analiza", {
          ...a,
          wariantowe,
          // Gdy narzędzie zgłosiło, że budżet nie objął całego materiału,
          // omówienie MUSI to nieść dalej — inaczej czytelnik weźmie wywód
          // z części zbioru za wywód z całości.
          budzet_niepelny: material_niepelny || Boolean((a as { budzet_niepelny?: boolean }).budzet_niepelny),
          zastrzezenie: "To nie jest porada prawna.",
          walidacja: { u2: "przeszla", poprawek: 0 },
        });
        analiza_byla = true;
      } else {
        n.wyslij("lex.blad", {
          kod: "walidacja_nieudana",
          komunikat:
            `Omówienie odrzucone: ${obce.length} przypis(ów) wskazuje materiał spoza zbioru ` +
            "zwróconego z bazy. Wyniki poniżej pochodzą wprost z bazy i są kompletne.",
          mozna_ponowic: true,
        });
      }
    }
  }
  if (!analiza_byla && !ROZMOWA_URL && powod !== "przerwane") {
    n.wyslij("lex.blad", {
      kod: "api_niedostepne",
      komunikat:
        "Omówienie analityczne nie zostało dołączone — silnik analityczny nie jest jeszcze " +
        "podłączony do tej instancji. Wyniki poniżej pochodzą wprost z bazy i nie są skracane.",
      mozna_ponowic: false,
    });
  }

  /* ── 5. zakończenie z powodem ───────────────────────────────────────── */
  const czas = uplynelo();
  n.wyslij("lex.zakonczono", {
    powod,
    powod_tekst: tekstPowodu(powod, {
      n: wykonane.length,
      m: rund_maks,
      s: Math.round(czas / 1000),
      l: BUDZET.czas_calkowity_s,
    }),
    rund_wykonanych: wykonane.length,
    czas_calkowity_ms: czas,
    trafien_lacznie: wydane_w_turze.size,
    zapytania_wykonane: wykonane,
    zuzycie: {
      tokeny_wej: 0,
      tokeny_wyj: 0,
      wywolan_modelu: analiza_byla ? 1 : 0,
      wywolan_szukaj: wywolan,
    },
  });

  s.poprzednie_tury.push({ fraza: fraza_robocza, trafien: wydane_w_turze.size, powod });
  return { powod, trafien: wydane_w_turze.size, czas_ms: czas };
}

/* ───────────────── łącze do silnika analitycznego (gdy istnieje) ──────── */

async function pobierzAnalize(
  fraza: string,
  dozwolone: string[],
  budzet_ms: number,
): Promise<Record<string, unknown> | null> {
  if (budzet_ms < 1000) return null;
  const stoper = new AbortController();
  const budzik = setTimeout(() => stoper.abort(), budzet_ms);
  try {
    const odp = await fetch(ROZMOWA_URL.replace(/\/$/, "") + "/analiza", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Lex-Sekret": process.env.LEX_ROZMOWA_SEKRET || "",
      },
      body: JSON.stringify({ fraza, dozwolone }),
      signal: stoper.signal,
      cache: "no-store",
    });
    if (!odp.ok) return null;
    return (await odp.json()) as Record<string, unknown>;
  } catch {
    return null;
  } finally {
    clearTimeout(budzik);
  }
}

/** Wykaz przypisów wskazujących materiał, którego baza w tej turze nie oddała. */
export function przypisySpozaZbioru(
  a: Record<string, unknown>,
  dozwolone: Set<string>,
): string[] {
  const obce: string[] = [];
  const chodz = (x: unknown): void => {
    if (Array.isArray(x)) { x.forEach(chodz); return; }
    if (!x || typeof x !== "object") return;
    const o = x as Record<string, unknown>;
    if (typeof o.trafienie === "string" && typeof o.nr === "number") {
      if (!dozwolone.has(o.trafienie)) obce.push(o.trafienie);
      return;
    }
    Object.values(o).forEach(chodz);
  };
  chodz(a.sekcje);
  return obce;
}
