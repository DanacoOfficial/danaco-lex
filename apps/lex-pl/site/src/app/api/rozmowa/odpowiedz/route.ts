/**
 * `POST /api/rozmowa/odpowiedz` — odpowiedź na pytanie doprecyzowujące.
 *
 * Trasa jest krótka celowo: odpowiedź trafia do pętli, która NADAL nadaje
 * na otwartym strumieniu tury. Nowego strumienia się tu nie otwiera — inaczej
 * użytkownik zobaczyłby drugą, równoległą rozmowę o tym samym.
 *
 * Kontrakt § 3.1: dokładnie jedno z `wybrana_opcja` / `tekst` / `pominieto`.
 * `pominieto: true` to przycisk „szukaj mimo to" — dopytanie nie jest bramką.
 */

import { podajOdpowiedz, znajdz } from "@/lib/rozmowa-sesje";
import { bramka } from "@/lib/rozmowa-bramka";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

const LIMIT_TEKSTU = 500;

export async function POST(zadanie: Request) {
  const wynik = await bramka(zadanie);
  if (wynik.odmowa) return wynik.odmowa;

  let tresc: {
    id_sesji?: string;
    id_pytania?: string;
    wybrana_opcja?: string | null;
    tekst?: string | null;
    pominieto?: boolean;
  };
  try {
    tresc = await zadanie.json();
  } catch {
    return Response.json({ blad: "Nieprawidłowe żądanie." }, { status: 400 });
  }

  const id_sesji = String(tresc.id_sesji || "");
  const id_pytania = String(tresc.id_pytania || "");
  if (!id_sesji || !id_pytania) {
    return Response.json({ blad: "Brak identyfikatora sesji albo pytania." }, { status: 400 });
  }

  const opcja = (tresc.wybrana_opcja || "").trim();
  const tekst = (tresc.tekst || "").trim().slice(0, LIMIT_TEKSTU);
  const pominieto = Boolean(tresc.pominieto);
  const ile = [opcja.length > 0, tekst.length > 0, pominieto].filter(Boolean).length;
  if (ile !== 1) {
    return Response.json(
      { blad: "Podaj dokładnie jedno: wybraną opcję, własną odpowiedź albo pominięcie.", kod: "zla_odpowiedz" },
      { status: 400 },
    );
  }

  if (!znajdz(id_sesji)) {
    return Response.json({ blad: "Sesja wygasła.", kod: "sesja_wygasla" }, { status: 410 });
  }
  if (!podajOdpowiedz(id_sesji, id_pytania, {
    wybrana_opcja: opcja || undefined,
    tekst: tekst || undefined,
    pominieto: pominieto || undefined,
  })) {
    // Bieg poszedł dalej sam (upłynął `pytanie_ttl_s`) — to nie jest błąd
    // użytkownika, tylko wyścig. Okno pokaże wynik wariantowy.
    return Response.json({ przyjeto: false, kod: "pytanie_nieaktualne" }, { status: 409 });
  }

  return Response.json({ przyjeto: true });
}
