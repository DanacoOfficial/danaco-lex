import { NextResponse } from "next/server";
import { stanSilnika } from "@/lib/silnik";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function GET() {
  const silnik = await stanSilnika();
  return NextResponse.json({
    witryna: "sprawna",
    silnik: silnik ? "sprawny" : "niedostepny",
    szczegoly: silnik
      ? {
          model: silnik.model,
          profile: silnik.profile,
          na_karencji: silnik.na_karencji,
          w_toku: silnik.w_toku,
        }
      : null,
    czas: new Date().toISOString(),
  });
}
