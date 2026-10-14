import { NextResponse } from "next/server";
import { CIASTECZKO_SESJI, konta, komunikat } from "@/lib/konta";
import { tokenSesji } from "@/lib/sesja";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(zadanie: Request) {
  const token = await tokenSesji();
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  if (!token) return NextResponse.redirect(`${baza}/zaloguj`, { status: 303 });
  const dane = await zadanie.formData();
  if (dane.get("potwierdzam") !== "USUWAM") {
    return NextResponse.redirect(`${baza}/wypisz?blad=potwierdzenie`, { status: 303 });
  }
  const odp = await konta("/wypisz", { sesja: token });
  if (!odp.ok) return NextResponse.redirect(`${baza}/wypisz?blad=${encodeURIComponent(odp.kod)}&opis=${encodeURIComponent(komunikat(odp.kod))}`, { status: 303 });
  const wynik = NextResponse.redirect(`${baza}/?konto=usuniete`, { status: 303 });
  wynik.cookies.set({ name: CIASTECZKO_SESJI, value: "", path: "/", maxAge: 0, httpOnly: true, secure: true, sameSite: "lax" });
  wynik.cookies.set({ name: "lex_z", value: "", path: "/", maxAge: 0, secure: true, sameSite: "lax" });
  return wynik;
}
