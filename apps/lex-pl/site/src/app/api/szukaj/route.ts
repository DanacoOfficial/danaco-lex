import { NextResponse } from "next/server";
import { szukaj, KOMUNIKAT_BLEDU } from "@/lib/silnik";
import { konta, komunikat, type Dostep } from "@/lib/konta";
import { tokenSesji } from "@/lib/sesja";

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

  // Bramka po stronie serwera: bez sesji nie ma biegu, po okresie bezpłatnym
  // bez pakietu nie ma biegu, bez kredytu nie ma biegu. Witryna niczego tu
  // nie rozstrzyga sama — pyta usługę kont.
  const token = await tokenSesji();
  if (!token) return NextResponse.json({ blad: komunikat("brak_sesji"), kod: "brak_sesji" }, { status: 401 });
  const bramka = await konta<{ dostep: Dostep }>("/bramka-szukaj", { sesja: token });
  if (!bramka.ok) {
    const status = bramka.kod === "brak_sesji" ? 401 : bramka.kod === "wygasly" || bramka.kod === "brak_kredytow" ? 402 : 503;
    return NextResponse.json({ blad: komunikat(bramka.kod), kod: bramka.kod }, { status });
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
  const zakres = tresc.zakres || "wszystko";
  const odp = await szukaj(pytanie, zakres, kontekst || undefined);

  // Zapis biegu i kredyt: kredyt odejmuje usługa kont i wyłącznie po udanym
  // biegu; błąd silnika i przekroczenie czasu nic nie kosztują.
  const bieg = await konta<{ bieg_id: string; kredyt_odjety: boolean; dostep: Dostep }>("/bieg", {
    sesja: token,
    bieg: odp.ok
      ? { ok: true, pytanie, zakres, kontekst, wynik: odp.wynik, czas_ms: odp.czas_ms, konto: odp.wynik._meta?.konto }
      : { ok: false, pytanie, zakres, kontekst, kod: odp.kod, czas_ms: odp.czas_ms },
  });

  if (!odp.ok) {
    // Kod silnika zostaje po stronie serwera; użytkownik dostaje zdanie.
    return NextResponse.json(
      { blad: KOMUNIKAT_BLEDU[odp.kod] || KOMUNIKAT_BLEDU.blad_silnika, kod: odp.kod },
      { status: odp.kod === "limit_konta" ? 503 : 502 },
    );
  }

  return NextResponse.json({
    wynik: odp.wynik,
    czas_ms: odp.czas_ms,
    bieg_id: bieg.ok ? bieg.bieg_id : undefined,
    kredyty: bieg.ok ? bieg.dostep.kredyty : undefined,
  });
}
