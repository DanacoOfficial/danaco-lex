/**
 * `POST /api/rozmowa` — otwarcie strumienia nowej rozmowy (SSE).
 *
 * Transport wg rozstrzygnięcia koordynatora: strumień zdarzeń, nie WebSocket —
 * ruch jest jednokierunkowy, a SSE przechodzi przez nginx bez zmiany protokołu.
 */

import { randomUUID } from "crypto";
import { zaloz } from "@/lib/rozmowa-sesje";
import { strumienTury } from "@/lib/rozmowa-strumien";
import { bramka, LIMIT_FRAZY } from "@/lib/rozmowa-bramka";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(zadanie: Request) {
  const wynik = await bramka(zadanie);
  if (wynik.odmowa) return wynik.odmowa;

  let tresc: { fraza?: string };
  try {
    tresc = await zadanie.json();
  } catch {
    return Response.json({ blad: "Nieprawidłowe żądanie." }, { status: 400 });
  }

  const fraza = (tresc.fraza || "").trim().slice(0, LIMIT_FRAZY);
  if (!fraza) return Response.json({ blad: "Puste pytanie." }, { status: 400 });

  const sesja = zaloz(randomUUID(), fraza);
  return strumienTury(sesja, fraza);
}
