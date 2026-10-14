import { NextResponse } from "next/server";
import { CIASTECZKO_SESJI, konta } from "@/lib/konta";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * Cel linku z listu. Wymienia jednorazowy token na sesję, ustawia ciasteczko
 * i odsyła tam, skąd użytkownik przyszedł. Token nie zostaje w adresie —
 * po przekierowaniu nie ma go ani w historii, ani w dzienniku serwera.
 */
export async function GET(zadanie: Request) {
  const adres = new URL(zadanie.url);
  const token = (adres.searchParams.get("token") || "").slice(0, 200);
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  if (!token) return NextResponse.redirect(`${baza}/zaloguj?blad=link_nieznany`);

  const odp = await konta<{ sesja: string; sesja_dni: number; nowy: boolean; powrot?: string | null }>("/potwierdz", {
    token,
    _agent: zadanie.headers.get("user-agent") || "",
  });
  if (!odp.ok) return NextResponse.redirect(`${baza}/zaloguj?blad=${encodeURIComponent(odp.kod)}`);

  const powrot = odp.powrot && odp.powrot.startsWith("/") && !odp.powrot.startsWith("//") ? odp.powrot : "/panel";
  const cel = new URL(powrot, baza);
  if (odp.nowy) cel.searchParams.set("witaj", "1");
  const wynik = NextResponse.redirect(cel.toString());
  wynik.cookies.set({
    name: CIASTECZKO_SESJI,
    value: odp.sesja,
    httpOnly: true,
    secure: true,
    sameSite: "lax",
    path: "/",
    maxAge: odp.sesja_dni * 24 * 3600,
  });
  // Znacznik bez tokenu, czytelny dla skryptu nagłówka: anonimowe wejścia nie pytają usługi kont.
  wynik.cookies.set({ name: "lex_z", value: "1", secure: true, sameSite: "lax", path: "/", maxAge: odp.sesja_dni * 24 * 3600 });
  return wynik;
}
