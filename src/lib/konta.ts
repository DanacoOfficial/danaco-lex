/**
 * Łącze do usługi kont na danaco-system (tunel WireGuard, sekret w nagłówku).
 *
 * Witryna nie trzyma stanu kont — o dostępie rozstrzyga wyłącznie usługa,
 * jedną funkcją po stronie zaplecza. Ten moduł działa tylko na serwerze;
 * żaden sekret nie trafia do przeglądarki.
 */

export const CIASTECZKO_SESJI = "lex_sesja";

export type Kredyty = { przydzial: number; zuzyto: number; okres_do: string | null };
export type Dostep = {
  stan: "probny" | "pro" | "wygasly";
  repozytorium: boolean;
  wyszukiwarka: boolean;
  okres_do: string | null;
  dni_pozostale?: number;
  anulowana_na_koniec?: boolean;
  kredyty: Kredyty;
};
export type Uzytkownik = {
  id: string;
  email: string;
  utworzono: string;
  potwierdzono: string | null;
  probny_do: string | null;
  rola: "uzytkownik" | "administrator";
};
export type Sesja =
  | { ok: true; zalogowany: true; uzytkownik: Uzytkownik; dostep: Dostep }
  | { ok: true; zalogowany: false }
  | { ok: false; kod: string; opis?: string };

const ADRES = process.env.LEX_KONTA_URL || "http://10.66.0.1:8794";
const SEKRET = process.env.LEX_KONTA_SEKRET || "";
const LIMIT_MS = Number(process.env.LEX_KONTA_LIMIT_MS || 10_000);

export type OdpowiedzKont<T> = (T & { ok: true }) | { ok: false; kod: string; opis?: string; [k: string]: unknown };

export async function konta<T = Record<string, unknown>>(
  sciezka: string,
  dane: Record<string, unknown>,
): Promise<OdpowiedzKont<T>> {
  if (!SEKRET) return { ok: false, kod: "brak_sekretu" };
  const stoper = new AbortController();
  const budzik = setTimeout(() => stoper.abort(), LIMIT_MS);
  try {
    const odp = await fetch(`${ADRES}${sciezka}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Lex-Sekret": SEKRET },
      body: JSON.stringify(dane),
      signal: stoper.signal,
      cache: "no-store",
    });
    return (await odp.json()) as OdpowiedzKont<T>;
  } catch {
    return { ok: false, kod: "brak_polaczenia" };
  } finally {
    clearTimeout(budzik);
  }
}

/** Komunikaty dla użytkownika — kody usługi zostają po stronie serwera. */
export const KOMUNIKAT_KONT: Record<string, string> = {
  brak_polaczenia: "Usługa kont jest chwilowo niedostępna. Spróbuj za chwilę.",
  brak_sekretu: "Konta nie są skonfigurowane na tym serwerze.",
  zly_email: "Podaj poprawny adres poczty.",
  brak_zgody: "Rejestracja wymaga akceptacji regulaminu.",
  za_duzo: "Za dużo prób w krótkim czasie. Sprawdź skrzynkę albo odczekaj godzinę.",
  adres_niedostarczalny: "Na ten adres nie da się dostarczyć poczty. Użyj innego.",
  link_nieznany: "Ten link jest nieprawidłowy albo został już użyty.",
  link_uzyty: "Ten link został już użyty. Poproś o nowy.",
  link_wygasl: "Ten link wygasł. Poproś o nowy.",
  brak_sesji: "Sesja wygasła. Zaloguj się ponownie.",
  wygasly: "Okres bezpłatny dobiegł końca. Dalszy dostęp wymaga pakietu Pro.",
  brak_kredytow: "Wyczerpany limit wyszukiwań w tym okresie. Repozytorium działa bez ograniczeń.",
  aktywna_subskrypcja: "Najpierw wyłącz subskrypcję, potem usuń konto.",
  blad_uslugi: "Usługa kont napotkała błąd. Spróbuj ponownie.",
};

export function komunikat(kod: string | undefined): string {
  return (kod && KOMUNIKAT_KONT[kod]) || KOMUNIKAT_KONT.blad_uslugi;
}

export function dataPl(iso: string | null | undefined): string {
  if (!iso) return "";
  const d = new Date(iso);
  return d.toLocaleDateString("pl-PL", { day: "2-digit", month: "2-digit", year: "numeric" });
}
