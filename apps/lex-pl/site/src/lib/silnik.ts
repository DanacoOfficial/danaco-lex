/**
 * Łącze do silnika wyszukiwarki na danaco-system (tunel WireGuard).
 *
 * Witryna nie sięga do bazy prawa bezpośrednio. Pyta silnik, a silnik —
 * model Haiku przez Code CLI — układa i wykonuje zapytania w bazie LEX
 * na danaco-data. Podział serwerów jest tu regułą, nie szczegółem: witryna
 * jest tym, co otwarte na sieć, silnik zapleczem, baza sejfem.
 */

export type Kotwica = { zdanie: string; kotwica: string };

export type Przepis = {
  akt: string;
  jednostka: string;
  /** Pełna forma cytowania z bazy („art. 118 Kodeksu cywilnego”) — bez skrótu aktu. */
  cytat?: string;
  publikator?: string;
  tytul: string;
  fragment: string;
  dlaczego?: string;
};

export type Orzeczenie = {
  sygnatura: string;
  sad: string;
  data?: string;
  teza: string;
  dlaczego?: string;
};

export type Zapytanie = { narzedzie: string; fraza: string; trafien: number };

export type WynikSzukania = {
  odpowiedz: Kotwica[];
  zapytania: Zapytanie[];
  przepisy: Przepis[];
  orzeczenia: Orzeczenie[];
  dalej: string[];
  _meta?: {
    konto?: string;
    model?: string;
    wykonano?: string;
    czas_ms?: number;
  };
};

export type OdpowiedzSilnika =
  | { ok: true; wynik: WynikSzukania; czas_ms: number }
  | { ok: false; kod: string; opis?: string; czas_ms?: number };

const ADRES = process.env.LEX_SILNIK_URL || "http://127.0.0.1:8793";
const SEKRET = process.env.LEX_SILNIK_SEKRET || "";
const LIMIT_MS = Number(process.env.LEX_SILNIK_LIMIT_MS || 240_000);

/** Komunikaty dla użytkownika — bez surowych kodów i bez treści od silnika. */
export const KOMUNIKAT_BLEDU: Record<string, string> = {
  limit_konta:
    "Wyszukiwarka jest chwilowo przeciążona. Spróbuj później — " +
    "przeglądanie przepisów i orzecznictwa działa normalnie.",
  przekroczony_czas:
    "Wyszukiwanie trwało zbyt długo i zostało przerwane. Zawęź pytanie albo spróbuj ponownie.",
  brak_json: "Wyszukiwarka zwróciła odpowiedź w nieoczekiwanej postaci. Spróbuj ponownie.",
  zla_koperta: "Wyszukiwarka zwróciła odpowiedź w nieoczekiwanej postaci. Spróbuj ponownie.",
  brak_autoryzacji: "Wyszukiwarka jest chwilowo niedostępna. Trwa odnowienie dostępu.",
  blad_cli: "Wyszukiwarka napotkała błąd. Spróbuj ponownie za chwilę.",
  blad_silnika: "Wyszukiwarka napotkała błąd. Spróbuj ponownie za chwilę.",
  brak_polaczenia: "Nie udało się połączyć z wyszukiwarką. Spróbuj ponownie za chwilę.",
  brak_sekretu: "Wyszukiwarka nie jest skonfigurowana na tym serwerze.",
};

/** Odczekanie przed powtórką — restart usługi silnika trwa kilka sekund. */
const PRZERWA_MS = 4000;

export async function szukaj(
  pytanie: string,
  zakres = "wszystko",
  kontekst?: string,
): Promise<OdpowiedzSilnika> {
  if (!SEKRET) return { ok: false, kod: "brak_sekretu" };

  const pierwsza = await jedenBieg(pytanie, zakres, kontekst);
  // Zerwane połączenie to zwykle restart usługi silnika, nie awaria. Jedna
  // powtórka po krótkiej przerwie przykrywa całe okno restartu; użytkownik
  // czeka wtedy cztery sekundy dłużej zamiast dostać komunikat o błędzie.
  // Przekroczenia czasu nie powtarzamy — bieg trwa i tak do trzech minut.
  if (pierwsza.ok || pierwsza.kod !== "brak_polaczenia") return pierwsza;
  await new Promise((r) => setTimeout(r, PRZERWA_MS));
  return jedenBieg(pytanie, zakres, kontekst);
}

async function jedenBieg(
  pytanie: string,
  zakres: string,
  kontekst?: string,
): Promise<OdpowiedzSilnika> {
  const stoper = new AbortController();
  const budzik = setTimeout(() => stoper.abort(), LIMIT_MS);
  try {
    const odp = await fetch(`${ADRES}/szukaj`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Lex-Sekret": SEKRET,
      },
      body: JSON.stringify({ pytanie, zakres, kontekst }),
      signal: stoper.signal,
      cache: "no-store",
    });
    const tresc = (await odp.json()) as OdpowiedzSilnika;
    return tresc;
  } catch (blad) {
    const przerwane = blad instanceof Error && blad.name === "AbortError";
    return { ok: false, kod: przerwane ? "przekroczony_czas" : "brak_polaczenia" };
  } finally {
    clearTimeout(budzik);
  }
}

export async function stanSilnika(): Promise<Record<string, unknown> | null> {
  try {
    const odp = await fetch(`${ADRES}/stan`, { cache: "no-store" });
    if (!odp.ok) return null;
    return (await odp.json()) as Record<string, unknown>;
  } catch {
    return null;
  }
}
