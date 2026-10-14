import { NextResponse } from "next/server";
import { stanSilnika } from "@/lib/silnik";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET() {
  const silnik = await stanSilnika();
  return NextResponse.json({
    witryna: "sprawna",
    // Silnik bez mostu do bazy nie wykona biegu — wtedy tez "niedostepny".
    silnik: silnik && silnik.most !== "niedostepny" ? "sprawny" : "niedostepny",
    szczegoly: silnik
      ? {
          profile: silnik.profile,
          na_karencji: silnik.na_karencji,
          w_toku: silnik.w_toku,
          most: silnik.most ?? "nieznany",
        }
      : null,
    czas: new Date().toISOString(),
  });
}
