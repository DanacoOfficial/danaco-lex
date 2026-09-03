import { NextResponse } from "next/server";
import { szukaj, KOMUNIKAT_BLEDU } from "@/lib/silnik";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const LIMIT_ZNAKOW = 500;
// Kontekst poprzedniego kroku — na tyle duzy, zeby zmiescic wczesniejsze
// zapytanie i kotwice, na tyle maly, zeby nie wydluzal biegu modelu.
const LIMIT_KONTEKSTU = 1200;

// Prosty licznik na adres — wyszukiwanie kosztuje bieg modelu i zapytania
// do bazy, więc nie może być darmowe w nieskończoność dla jednego klienta.
const OKNO_MS = 60_000;
const NA_OKNO = 6;
const ruch = new Map<string, number[]>();

function zaSzybko(adres: string): boolean {
  const teraz = Date.now();
  const slady = (ruch.get(adres) || []).filter((t) => teraz - t < OKNO_MS);
  slady.push(teraz);
  ruch.set(adres, slady);
  if (ruch.size > 5000) ruch.clear();
  return slady.length > NA_OKNO;
}

export async function POST(zadanie: Request) {
  const zrodlo = zadanie.headers.get("origin") || "";
  const wlasny = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  if (zrodlo && !zrodlo.startsWith(wlasny)) {
    return NextResponse.json({ blad: "Niedozwolone żądanie." }, { status: 403 });
  }

  const adres =
    zadanie.headers.get("x-real-ip") ||
    (zadanie.headers.get("x-forwarded-for") || "").split(",")[0].trim() ||
    "nieznany";
  if (zaSzybko(adres)) {
    return NextResponse.json(
      { blad: "Za dużo zapytań w krótkim czasie. Odczekaj chwilę." },
      { status: 429 },
    );
  }

  let tresc: { pytanie?: string; zakres?: string; kontekst?: string };
  try {
    tresc = await zadanie.json();
  } catch {
    return NextResponse.json({ blad: "Nieprawidłowe żądanie." }, { status: 400 });
  }

  const pytanie = (tresc.pytanie || "").trim().slice(0, LIMIT_ZNAKOW);
  if (!pytanie) {
    return NextResponse.json({ blad: "Puste pytanie." }, { status: 400 });
  }

  const kontekst = (tresc.kontekst || "").trim().slice(0, LIMIT_KONTEKSTU);
  const odp = await szukaj(pytanie, tresc.zakres || "wszystko", kontekst || undefined);

  if (!odp.ok) {
    // Kod silnika zostaje po stronie serwera; użytkownik dostaje zdanie.
    return NextResponse.json(
      { blad: KOMUNIKAT_BLEDU[odp.kod] || KOMUNIKAT_BLEDU.blad_silnika, kod: odp.kod },
      { status: odp.kod === "limit_konta" ? 503 : 502 },
    );
  }

  return NextResponse.json({ wynik: odp.wynik, czas_ms: odp.czas_ms });
}
