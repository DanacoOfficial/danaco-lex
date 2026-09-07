/**
 * Powłoka strumienia SSE dla trzech tras rozmowy.
 *
 * Trasy `/rozmowa`, `/rozmowa/odpowiedz` i `/rozmowa/doprecyzuj` różnią się
 * wyłącznie tym, którą turę uruchamiają. Nagłówki, puls, numeracja ramek
 * i zamknięcie są wspólne i mieszkają tutaj, żeby nie rozjechały się między
 * trasami — rozjazd numeracji zerwałby wznowienie po `Last-Event-ID`.
 */

import { BUDZET, nadajnik, type Nadajnik } from "./rozmowa-most";
import { biegTury } from "./rozmowa-bieg";
import type { Sesja } from "./rozmowa-sesje";

/** Nagłówki obowiązkowe wg kontraktu § 2. `no-transform` i `X-Accel-Buffering`
 *  są tu warunkiem działania: bez nich pośrednik buforuje strumień i pasek
 *  postępu dociera na końcu biegu, czyli wtedy, gdy już nikomu nie służy. */
export const NAGLOWKI_SSE: Record<string, string> = {
  "Content-Type": "text/event-stream; charset=utf-8",
  "Cache-Control": "no-cache, no-transform",
  Connection: "keep-alive",
  "X-Accel-Buffering": "no",
};

export function strumienTury(sesja: Sesja, fraza: string, od_nr = 0): Response {
  const koder = new TextEncoder();
  let zerwane = false;

  const cialo = new ReadableStream<Uint8Array>({
    async start(sterowanie) {
      const zapisz = (tekst: string) => {
        if (zerwane) return;
        try {
          sterowanie.enqueue(koder.encode(tekst));
        } catch {
          zerwane = true;
        }
      };

      zapisz(`retry: ${BUDZET.sse_retry_ms}\n\n`);
      const n: Nadajnik = nadajnik(zapisz, sesja.id);
      n.nr = od_nr;

      // Puls trzyma połączenie przy życiu przez ciszę między rundami; rundy
      // trwają kilka sekund, a pośrednicy zrywają bezczynne strumienie.
      const serce = setInterval(() => n.puls(), BUDZET.sse_puls_s * 1000);

      try {
        await biegTury(n, sesja, fraza, { przerwane: () => zerwane });
      } catch (blad) {
        n.wyslij("lex.blad", {
          kod: "przeciazenie",
          komunikat:
            "Bieg został przerwany po stronie serwera. Wyniki, które zdążyły dojść, są prawdziwe " +
            "i pochodzą z bazy; brakuje dalszych rund.",
          mozna_ponowic: true,
        });
        console.error("rozmowa:", blad instanceof Error ? blad.message : String(blad));
      } finally {
        clearInterval(serce);
        try {
          sterowanie.close();
        } catch {
          // Zamknięcie zamkniętego strumienia nie jest zdarzeniem.
        }
      }
    },
    cancel() {
      // Użytkownik zamknął kartę. Pętla sprawdza `przerwane()` przed każdą
      // rundą i kończy bieg, zamiast dalej obciążać bramkę API LEX.
      zerwane = true;
    },
  });

  return new Response(cialo, { status: 200, headers: NAGLOWKI_SSE });
}
