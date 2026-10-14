import { NextResponse } from "next/server";
import { CIASTECZKO_SESJI, konta } from "@/lib/konta";
import { tokenSesji } from "@/lib/sesja";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST() {
  const token = await tokenSesji();
  if (token) await konta("/wyloguj", { sesja: token });
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  const wynik = NextResponse.redirect(`${baza}/`, { status: 303 });
  wynik.cookies.set({ name: CIASTECZKO_SESJI, value: "", path: "/", maxAge: 0, httpOnly: true, secure: true, sameSite: "lax" });
  wynik.cookies.set({ name: "lex_z", value: "", path: "/", maxAge: 0, secure: true, sameSite: "lax" });
  return wynik;
}
