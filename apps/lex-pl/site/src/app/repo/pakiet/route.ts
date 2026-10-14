import { NextResponse } from "next/server";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta } from "@/lib/konta";
import { pobierzPdf } from "@/lib/pdf";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Pakiet wielu orzeczeń jako jeden dokument ze spisem treści — osobny, niższy limit dobowy. */
export async function GET(zadanie: Request) {
  const url = new URL(zadanie.url);
  const ids = (url.searchParams.get("ids") || "").split(",").map((x) => x.trim()).filter((x) => /^\d+$/.test(x)).slice(0, 10);
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  const s = await sesja();
  if (!s.ok || !s.zalogowany) return NextResponse.redirect(`${baza}/zaloguj?powrot=/repo/orzeczenia`);
  if (!s.dostep.repozytorium || ids.length === 0) return NextResponse.redirect(`${baza}/repo/orzeczenia`);
  const ponowne = url.searchParams.get("sprawdz") === "1";
  const licznik = await konta<{ znak_wodny: boolean; limit: number }>("/pdf", { sesja: await tokenSesji(), klucz: `pakiet:${ids.join(",")}`, rodzaj: "pakiet", zapisz: !ponowne });
  if (!licznik.ok) return NextResponse.json({ blad: licznik.kod === "limit_pdf" ? "Wyczerpany dobowy limit pakietów PDF." : "Pobranie chwilowo niedostępne." }, { status: 429 });
  const pdf = await pobierzPdf(`/pakiet/${ids.join(",")}`, s.dostep.stan !== "pro");
  if (pdf.ok && pdf.gotowy) {
    return new NextResponse(pdf.dane, { headers: { "Content-Type": "application/pdf", "Content-Disposition": `attachment; filename="${pdf.nazwa}"`, "Cache-Control": "private, no-store" } });
  }
  if (pdf.ok && !pdf.gotowy) {
    return NextResponse.redirect(`${baza}/repo/orzeczenia?pakiet=w_przygotowaniu&ids=${ids.join(",")}`, { status: 303 });
  }
  return NextResponse.json({ blad: "Generator dokumentów jest chwilowo niedostępny." }, { status: 503 });
}
