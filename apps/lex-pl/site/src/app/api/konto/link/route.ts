import { NextResponse } from "next/server";
import { konta, komunikat } from "@/lib/konta";
import { adresKlienta } from "@/lib/sesja";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(zadanie: Request) {
  const zrodlo = zadanie.headers.get("origin") || "";
  const wlasny = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  if (zrodlo && !zrodlo.startsWith(wlasny)) {
    return NextResponse.json({ blad: "Niedozwolone żądanie." }, { status: 403 });
  }
  let tresc: { email?: string; cel?: string; zgoda_regulamin?: boolean; powrot?: string };
  try {
    tresc = await zadanie.json();
  } catch {
    return NextResponse.json({ blad: "Nieprawidłowe żądanie." }, { status: 400 });
  }
  const odp = await konta<{ cel: string }>("/link", {
    email: (tresc.email || "").trim().slice(0, 254),
    cel: tresc.cel,
    zgoda_regulamin: !!tresc.zgoda_regulamin,
    powrot: typeof tresc.powrot === "string" ? tresc.powrot.slice(0, 200) : undefined,
    zrodlo: "witryna",
    _ip: await adresKlienta(),
  });
  if (!odp.ok) {
    return NextResponse.json({ blad: komunikat(odp.kod), kod: odp.kod }, { status: odp.kod === "za_duzo" ? 429 : 400 });
  }
  return NextResponse.json({ ok: true, cel: odp.cel });
}
