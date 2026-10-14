/**
 * `POST /api/rozmowa/doprecyzuj` — kolejna tura w tej samej sesji.
 *
 * To jest odbiór pola kontynuacji. Sesja zostaje ta sama, więc kolejna tura
 * zna frazę poprzedniej, jej wynik i to, co już pokazano; okno DOPISUJE turę
 * pod poprzednią zamiast kasować wyniki. Bez tej trasy dopytywanie nie miałoby
 * dokąd wrócić, a cała pętla wielorundowa byłaby jednorazowa.
 */

import { znajdz } from "@/lib/rozmowa-sesje";
import { strumienTury } from "@/lib/rozmowa-strumien";
import { bramka, LIMIT_FRAZY } from "@/lib/rozmowa-bramka";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export async function POST(zadanie: Request) {
  const wynik = await bramka(zadanie);
  if (wynik.odmowa) return wynik.odmowa;

  let tresc: { id_sesji?: string; fraza?: string; zachowaj_trafienia?: boolean };
  try {
    tresc = await zadanie.json();
  } catch {
    return Response.json({ blad: "Nieprawidłowe żądanie." }, { status: 400 });
  }

  const id_sesji = String(tresc.id_sesji || "");
  const fraza = (tresc.fraza || "").trim().slice(0, LIMIT_FRAZY);
  if (!fraza) return Response.json({ blad: "Puste doprecyzowanie." }, { status: 400 });

  const sesja = znajdz(id_sesji);
  if (!sesja) {
    return Response.json(
      { blad: "Sesja wygasła — zacznij nowe wyszukiwanie.", kod: "sesja_wygasla" },
      { status: 410 },
    );
  }

  sesja.tura += 1;
  // Kontekst poprzedniej tury: fraza wzbogacona odpowiedzią na pytanie
  // doprecyzowujące. Doklejamy ją, żeby druga tura nie zaczynała od zera —
  // to jest różnica między polem kontynuacji a nowym wyszukiwaniem.
  const poprzednia = sesja.poprzednie_tury.at(-1);
  const pelna = poprzednia ? `${poprzednia.fraza} — doprecyzowanie: ${fraza}` : fraza;

  // `zachowaj_trafienia: false` czyści zbiór wydany, więc kolejna tura może
  // pokazać ten sam materiał; domyślnie zbiór rośnie i powtórki są odsiewane.
  if (tresc.zachowaj_trafienia === false) sesja.wydane.clear();

  return strumienTury(sesja, pelna);
}
