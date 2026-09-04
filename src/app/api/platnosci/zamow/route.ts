import { NextResponse } from "next/server";
import { sesja } from "@/lib/sesja";
import { platnosciWlaczone, utworzSesjeZamowienia } from "@/lib/stripe";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Start zakupu pakietu Pro: przekierowanie do Stripe Checkout (subskrypcja). */
export async function POST() {
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  const s = await sesja();
  if (!s.ok || !s.zalogowany) return NextResponse.redirect(`${baza}/zaloguj?powrot=/panel/subskrypcja`, { status: 303 });
  if (!platnosciWlaczone()) return NextResponse.redirect(`${baza}/panel/subskrypcja?blad=platnosci_wylaczone`, { status: 303 });
  if (s.dostep.stan === "pro") return NextResponse.redirect(`${baza}/panel/subskrypcja`, { status: 303 });
  const odp = await utworzSesjeZamowienia(s.uzytkownik.email, s.uzytkownik.id, `${baza}/panel/subskrypcja?zamowienie=przyjete`, `${baza}/panel/subskrypcja?zamowienie=przerwane`);
  if (!odp.ok) {
    console.error("platnosci zamow: Stripe odmowil", odp.kod, odp.opis || "");
    return NextResponse.redirect(`${baza}/panel/subskrypcja?blad=${encodeURIComponent(odp.kod)}`, { status: 303 });
  }
  return NextResponse.redirect(odp.dane.url, { status: 303 });
}
