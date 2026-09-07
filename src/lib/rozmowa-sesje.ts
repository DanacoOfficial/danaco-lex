/**
 * Sesje rozmowy trzymane w procesie witryny.
 *
 * Sesja żyje między żądaniami, bo strumień SSE jest jednokierunkowy: odpowiedź
 * na pytanie doprecyzowujące przychodzi osobnym POST-em i musi trafić do pętli,
 * która nadal nadaje. Bez wspólnego rejestru „szukaj mimo to" nie miałoby jak
 * odblokować biegu, a pole kontynuacji nie miałoby do czego wrócić.
 *
 * Rejestr jest świadomie w pamięci jednego procesu: sesja żyje `sesja_ttl_s`
 * (900 s), a witryna chodzi jako pojedyncza instancja `next start`. Przy
 * rozstawieniu na wiele procesów trzeba tu wstawić wspólny magazyn — to jest
 * jedyne miejsce, które by tego wymagało.
 */

import { BUDZET } from "./rozmowa-most";

export type OdpowiedzUzytkownika = {
  wybrana_opcja?: string;
  tekst?: string;
  pominieto?: boolean;
};

export type Sesja = {
  id: string;
  utworzona: number;
  dotknieta: number;
  fraza: string;
  tura: number;
  /** Ile pytań padło w całej sesji — kontrakt § 9: najwyżej 2. */
  pytan_w_sesji: number;
  /** Identyfikatory trafień oddanych użytkownikowi — zbiór dozwolony walidatora U2. */
  wydane: Set<string>;
  /** Fraza po uwzględnieniu odpowiedzi na pytania — kontekst dla kolejnej tury. */
  fraza_wzbogacona: string;
  /** Skrót poprzedniej tury dla doprecyzowania: co już pokazano. */
  poprzednie_tury: { fraza: string; trafien: number; powod: string | null }[];
  oczekuje: {
    id_pytania: string;
    rozwiaz: (o: OdpowiedzUzytkownika) => void;
  } | null;
};

const SESJE = new Map<string, Sesja>();

function sprzataj(): void {
  const teraz = Date.now();
  for (const [id, s] of SESJE) {
    if (teraz - s.dotknieta > BUDZET.sesja_ttl_s * 1000) SESJE.delete(id);
  }
}

export function zaloz(id: string, fraza: string): Sesja {
  sprzataj();
  const s: Sesja = {
    id,
    utworzona: Date.now(),
    dotknieta: Date.now(),
    fraza,
    tura: 1,
    pytan_w_sesji: 0,
    wydane: new Set(),
    fraza_wzbogacona: fraza,
    poprzednie_tury: [],
    oczekuje: null,
  };
  SESJE.set(id, s);
  return s;
}

export function znajdz(id: string): Sesja | null {
  sprzataj();
  const s = SESJE.get(id) || null;
  if (s) s.dotknieta = Date.now();
  return s;
}

export function zamknij(id: string): void {
  SESJE.delete(id);
}

/**
 * Czekanie na odpowiedź użytkownika z limitem `pytanie_ttl_s`.
 * Cisza po upływie limitu NIE blokuje biegu — kontrakt § 1.3 nakazuje wtedy
 * przejść do przeszukiwania z oznaczeniem `wariantowe`. Dopytanie nie jest bramką.
 */
export function czekajNaOdpowiedz(s: Sesja, id_pytania: string): Promise<OdpowiedzUzytkownika> {
  return new Promise((rozwiaz) => {
    const budzik = setTimeout(() => {
      if (s.oczekuje?.id_pytania === id_pytania) s.oczekuje = null;
      rozwiaz({ pominieto: true });
    }, BUDZET.pytanie_ttl_s * 1000);

    s.oczekuje = {
      id_pytania,
      rozwiaz: (o) => {
        clearTimeout(budzik);
        s.oczekuje = null;
        rozwiaz(o);
      },
    };
  });
}

/** Zwraca `true`, gdy odpowiedź trafiła do oczekującej pętli. */
export function podajOdpowiedz(id_sesji: string, id_pytania: string, o: OdpowiedzUzytkownika): boolean {
  const s = znajdz(id_sesji);
  if (!s || !s.oczekuje || s.oczekuje.id_pytania !== id_pytania) return false;
  s.oczekuje.rozwiaz(o);
  return true;
}
