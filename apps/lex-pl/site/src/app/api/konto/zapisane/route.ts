import { NextResponse } from "next/server";
import { konta, komunikat } from "@/lib/konta";
import { tokenSesji } from "@/lib/sesja";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(zadanie: Request) {
  const token = await tokenSesji();
  if (!token) return NextResponse.json({ blad: komunikat("brak_sesji") }, { status: 401 });
  let tresc: Record<string, unknown>;
  try {
    tresc = await zadanie.json();
  } catch {
    return NextResponse.json({ blad: "Nieprawidłowe żądanie." }, { status: 400 });
  }
  const odp = await konta("/zapisane", { ...tresc, sesja: token });
  if (!odp.ok) return NextResponse.json({ blad: komunikat(odp.kod) }, { status: odp.kod === "brak_sesji" ? 401 : 400 });
  return NextResponse.json(odp);
}
