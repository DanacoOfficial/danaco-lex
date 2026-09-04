/**
 * Łącze do usługi odczytu repozytorium na danaco-data (tunel WireGuard,
 * sekret w nagłówku). Wyłącznie odczyt; o tym, kto może czytać, rozstrzyga
 * usługa kont — ten moduł niczego nie sprawdza, tylko pobiera.
 */

const ADRES = process.env.LEX_REPO_URL || "http://10.66.0.2:8015";
const SEKRET = process.env.LEX_REPO_SEKRET || "";
const LIMIT_MS = Number(process.env.LEX_REPO_LIMIT_MS || 20_000);

export type Akt = {
  skrot: string; nazwa: string; publikator: string | null; data_aktu: string | null; wejscie_w_zycie: string | null;
  wersja_od: string | null; wersja_do: string | null; status: string | null; status_grupa: string; dziedzina?: string | null; jednostek?: number;
};
export type Jednostka = { numer: string; oznaczenie: string; tytul: string | null; pozycja: number; uchylony: boolean };
export type OrzeczenieSkrot = {
  id: number; sygnatura: string; sad: string; sad_typ: string; rodzaj: string | null; data_wyroku: string | null; teza: string | null; teza_pochodna: number;
};
export type Komentarz = {
  id: number; kodeks: string; numer_artykulu: string; tytul_artykulu: string | null; autor: string | null; publikacja: string | null;
  rok_wydania: string | null; wydawnictwo: string | null; stan_prawny?: string | null; liczba_znakow: number | null; tresc?: string;
};
export type Linia = {
  id: number; tytul: string; autor: string | null; publikator: string | null; rok: string | null; dziedzina: string | null;
  zagadnienie: string | null; liczba_pogladow: number | null; liczba_cytowanych: number | null; tresc?: string; status?: string | null;
};
export type Klauzula = {
  id: number; numer: string; tresc: string; data_wpisu: string | null; sygn_sokik: string | null; data_wyroku: string | null;
  branza: string | null; status_rejestr: string | null; sad?: string | null;
};

export type OdpRepo<T> = (T & { ok: true; czas_ms: number }) | { ok: false; kod: string };

export async function repo<T>(sciezka: string, parametry: Record<string, string | number | undefined> = {}): Promise<OdpRepo<T>> {
  if (!SEKRET) return { ok: false, kod: "brak_sekretu" };
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(parametry)) if (v !== undefined && v !== "") q.set(k, String(v));
  const stoper = new AbortController();
  const budzik = setTimeout(() => stoper.abort(), LIMIT_MS);
  try {
    const odp = await fetch(`${ADRES}${sciezka}${q.size ? "?" + q.toString() : ""}`, {
      headers: { "X-Lex-Sekret": SEKRET },
      signal: stoper.signal,
      cache: "no-store",
    });
    const tresc = (await odp.json()) as Record<string, unknown>;
    if (!odp.ok || tresc.ok === false) return { ok: false, kod: String(tresc.kod || "blad_uslugi") };
    return { ...(tresc as T), ok: true, czas_ms: Number(tresc.czas_ms || 0) };
  } catch {
    return { ok: false, kod: "brak_polaczenia" };
  } finally {
    clearTimeout(budzik);
  }
}

export const SADY_NAZWY: Record<string, string> = {
  SN: "Sąd Najwyższy", SA: "Sąd Apelacyjny", SO: "Sąd Okręgowy", SR: "Sąd Rejonowy", powszechny: "Sąd powszechny",
  NSA: "Naczelny Sąd Administracyjny", WSA: "Wojewódzki Sąd Administracyjny", TK: "Trybunał Konstytucyjny",
  KIO: "Krajowa Izba Odwoławcza", interpretacja: "Interpretacja podatkowa", inny: "Inny organ",
};

export const STATUS_KLASA: Record<string, string> = {
  obowiazujacy: "lx-stan", uchylony: "lx-stan lx-stan--uchylony", tekst_jednolity: "lx-stan lx-stan--archiwalny",
  wygasly: "lx-stan lx-stan--archiwalny", jednorazowy: "lx-stan lx-stan--archiwalny", bez_statusu: "lx-stan lx-stan--archiwalny",
};

export function nazwaStatusu(grupa: string, surowy?: string | null): string {
  return ({ obowiazujacy: "obowiązujący", uchylony: "uchylony", tekst_jednolity: "objęty tekstem jednolitym", wygasly: "wygaśnięcie aktu",
    jednorazowy: "akt jednorazowy", bez_statusu: surowy || "bez statusu" } as Record<string, string>)[grupa] || surowy || "";
}

export function dataPl(iso: string | null | undefined): string {
  if (!iso) return "";
  const [r, m, d] = iso.slice(0, 10).split("-");
  return d && m && r ? `${d}.${m}.${r}` : iso;
}

/** Skrót aktu w adresie: kropki i ukośniki znikają, żeby nie łamać trasy. */
export function adresAktu(skrot: string): string {
  return encodeURIComponent(skrot);
}
