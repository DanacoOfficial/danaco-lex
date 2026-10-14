/**
 * Bramka dostępu wspólna dla trzech tras rozmowy.
 *
 * Strumień nie może być obejściem opłaty: rozmowa przechodzi przez tę samą
 * kontrolę sesji i kredytu co zwykłe `/api/szukaj`. Sprawdzenie jest w jednym
 * miejscu, bo trzy kopie tego samego warunku rozjeżdżają się przy pierwszej zmianie.
 */

import { konta, komunikat, type Dostep } from "./konta";
import { tokenSesji } from "./sesja";

export const LIMIT_FRAZY = 2000;

export async function bramka(zadanie: Request): Promise<{ odmowa: Response | null; token: string }> {
  const zrodlo = zadanie.headers.get("origin") || "";
  const wlasny = process.env.NEXT_PUBLIC_SITE_URL || "https://danaco-lex.pl";
  if (zrodlo && !zrodlo.startsWith(wlasny)) {
    return { odmowa: Response.json({ blad: "Niedozwolone żądanie." }, { status: 403 }), token: "" };
  }

  const token = await tokenSesji();
  if (!token) {
    return {
      odmowa: Response.json({ blad: komunikat("brak_sesji"), kod: "brak_sesji" }, { status: 401 }),
      token: "",
    };
  }

  const dostep = await konta<{ dostep: Dostep }>("/bramka-szukaj", { sesja: token });
  if (!dostep.ok) {
    const status =
      dostep.kod === "brak_sesji"
        ? 401
        : dostep.kod === "wygasly" || dostep.kod === "brak_kredytow"
          ? 402
          : 503;
    return {
      odmowa: Response.json({ blad: komunikat(dostep.kod), kod: dostep.kod }, { status }),
      token,
    };
  }

  return { odmowa: null, token };
}
