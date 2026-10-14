import { NextResponse } from "next/server";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta } from "@/lib/konta";
import { stripe, platnosciWlaczone } from "@/lib/stripe";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Wyłączenie subskrypcji z końcem opłaconego okresu — bez okresu wypowiedzenia. */
export async function POST() {
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  const s = await sesja();
  if (!s.ok || !s.zalogowany) return NextResponse.redirect(`${baza}/zaloguj`, { status: 303 });
  const p = await konta<{ subskrypcja: { stripe_subskrypcja: string | null; stan: string } | null }>("/panel", { sesja: await tokenSesji() });
  if (!p.ok || !p.subskrypcja) return NextResponse.redirect(`${baza}/panel/subskrypcja`, { status: 303 });
  if (platnosciWlaczone() && p.subskrypcja.stripe_subskrypcja) {
    const odp = await stripe(`/subscriptions/${p.subskrypcja.stripe_subskrypcja}`, { cancel_at_period_end: true });
    if (!odp.ok) return NextResponse.redirect(`${baza}/panel/subskrypcja?blad=${encodeURIComponent(odp.kod)}`, { status: 303 });
  } else {
    await konta("/subskrypcja/ustaw", { uzytkownik_id: s.uzytkownik.id, subskrypcja: { stan: "aktywna", stripe_subskrypcja: p.subskrypcja.stripe_subskrypcja, anulowana_na_koniec: true }, list: "rezygnacja" });
  }
  return NextResponse.redirect(`${baza}/panel/subskrypcja?zamowienie=wylaczone`, { status: 303 });
}
