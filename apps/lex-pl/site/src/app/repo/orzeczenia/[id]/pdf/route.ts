import { NextResponse } from "next/server";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta } from "@/lib/konta";
import { pobierzPdf } from "@/lib/pdf";
import { tokeny } from "@/data/tokeny";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/**
 * Orzeczenie do pliku PDF. Bramka po stronie serwera, licznik pobrań w usłudze
 * kont (jedyny punkt, którym treść bazy wychodzi w skali), znak wodny w okresie
 * bezpłatnym. Dokument ponad próg objętości składa się w tle — strona mówi
 * wtedy, że trwa przygotowanie, zamiast trzymać żądanie do przekroczenia czasu.
 */
export async function GET(zadanie: Request, { params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const baza = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  const s = await sesja();
  if (!s.ok || !s.zalogowany) return NextResponse.redirect(`${baza}/zaloguj?powrot=${encodeURIComponent(`/repo/orzeczenia/${id}`)}`);
  if (!s.dostep.repozytorium) return NextResponse.redirect(`${baza}/repo/orzeczenia/${id}`);
  if (!/^\d+$/.test(id)) return NextResponse.json({ blad: "Nieprawidłowy identyfikator." }, { status: 400 });

  const url = new URL(zadanie.url);
  const ponowne = url.searchParams.get("sprawdz") === "1";
  // Sprawdzenie stanu dokumentu w tle nie zużywa limitu; zużywa go pierwsze zlecenie.
  const licznik = await konta<{ znak_wodny: boolean; limit: number; zuzyto: number }>("/pdf", {
    sesja: await tokenSesji(), klucz: `orzeczenie:${id}`, rodzaj: "orzeczenie", zapisz: !ponowne,
  });
  if (!licznik.ok) {
    const opis = licznik.kod === "limit_pdf" ? `Wyczerpany dobowy limit pobrań PDF (${String(licznik.limit)}). Spróbuj jutro.` : "Pobranie chwilowo niedostępne.";
    return new NextResponse(strona("Limit pobrań", opis, `/repo/orzeczenia/${id}`), { status: 429, headers: { "Content-Type": "text/html; charset=utf-8" } });
  }
  const pdf = await pobierzPdf(`/orzeczenie/${id}`, s.dostep.stan !== "pro");
  if (pdf.ok && pdf.gotowy) {
    return new NextResponse(pdf.dane, {
      headers: { "Content-Type": "application/pdf", "Content-Disposition": `attachment; filename="${pdf.nazwa}"`, "Cache-Control": "private, no-store" },
    });
  }
  if (pdf.ok && !pdf.gotowy) {
    return new NextResponse(
      strona("Dokument w przygotowaniu", `Orzeczenie jest obszerne${pdf.znakow ? ` (${pdf.znakow.toLocaleString("pl-PL")} znaków)` : ""}; skład trwa zwykle od kilkunastu sekund do kilku minut. Ta strona odświeży się sama.`, `/repo/orzeczenia/${id}`, `/repo/orzeczenia/${id}/pdf?sprawdz=1`),
      { status: 202, headers: { "Content-Type": "text/html; charset=utf-8", "Cache-Control": "no-store" } },
    );
  }
  const opis = pdf.kod === "brak_orzeczenia" ? "Nie ma takiego orzeczenia w bazie." : "Generator dokumentów jest chwilowo niedostępny. Spróbuj za chwilę.";
  return new NextResponse(strona("Nie udało się przygotować dokumentu", opis, `/repo/orzeczenia/${id}`), { status: 503, headers: { "Content-Type": "text/html; charset=utf-8" } });
}

function strona(tytul: string, tresc: string, powrot: string, odswiez?: string): string {
  // Strona komunikatu poza React: barwy z wygenerowanego tokeny.ts, jak obraz OG i manifest.
  const k = tokeny.kolor;
  const meta = odswiez ? `<meta http-equiv="refresh" content="8;url=${odswiez}">` : "";
  return `<!DOCTYPE html><html lang="pl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${tytul} — Danaco LEX</title>${meta}<style>body{margin:0;background:${k.bgPage};font-family:system-ui,sans-serif;color:${k.textPrimary}}main{max-width:36rem;margin:12vh auto;padding:2rem;background:${k.bgSurface};border:1px solid ${k.borderSubtle};border-radius:16px}h1{font-size:1.5rem;margin:0 0 .75rem}p{line-height:1.6;color:${k.textSecondary}}a{color:${k.textLink}}</style></head><body><main><h1>${tytul}</h1><p>${tresc}</p><p><a href="${powrot}">Wróć do orzeczenia</a>${odswiez ? ` · <a href="${odswiez}">Sprawdź teraz</a>` : ""}</p></main></body></html>`;
}
