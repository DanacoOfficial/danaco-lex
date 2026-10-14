import { NextResponse } from "next/server";
import { sesja } from "@/lib/sesja";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

/** Stan zalogowania dla nagłówka — bez danych osobowych, bez tokenu. */
export async function GET() {
  const s = await sesja();
  const tresc = s.ok && s.zalogowany ? { zalogowany: true, stan: s.dostep.stan } : { zalogowany: false };
  return NextResponse.json(tresc, { headers: { "Cache-Control": "no-store" } });
}
