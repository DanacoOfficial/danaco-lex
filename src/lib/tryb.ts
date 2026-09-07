/**
 * Rozpoznanie trybu wpisu w polu zapytania.
 *
 * DESIGN-VIEW rozdz. 4: jedno pole obsługuje cztery tryby, a użytkownik ma
 * widzieć, jak system zrozumiał wpis, ZANIM naciśnie Enter. Rozpoznanie musi
 * więc działać w przeglądarce, bez zapytania do serwera.
 */

export type Tryb = "pytanie" | "sygnatura" | "jednostka" | "dziennik";

export const OPIS_TRYBU: Record<Tryb, string> = {
  pytanie: "pytanie",
  sygnatura: "sygnatura",
  jednostka: "przepis",
  dziennik: "dziennik ustaw",
};

export const WYJASNIENIE_TRYBU: Record<Tryb, string> = {
  pytanie: "Szukam w całej bazie i układam zapytania za Ciebie.",
  sygnatura: "Rozpoznana sygnatura orzeczenia — pokażę je wprost.",
  jednostka: "Rozpoznane oznaczenie przepisu — pokażę brzmienie i orzecznictwo.",
  dziennik: "Rozpoznana pozycja dziennika — pokażę akt.",
};

// Sygnatura: rzymski numer wydziału, litery izby, numer/rok — np. "III CZP 29/16",
// "I ACa 1016/22", "II Ca 1583/17" (przykłady sprawdzone w bazie 05.09.2026).
const SYGNATURA = /^[IVX]{1,4}\s+[A-ZŁŚŻĆŃÓĘĄa-z]{1,6}\s*\d+\/\d{2,4}$/;

// Jednostka redakcyjna: "art. 118 KC", "art 385(1) k.c.", "§ 2 KPC".
const JEDNOSTKA = /^(art\.?|artykul|artykuł|§|par\.?)\s*\d+[a-z]?(\(\d+\))?\s*[a-zA-ZŁŚŻĆŃÓĘĄ.\s]{2,12}$/i;

// Pozycja dziennika: "Dz.U. 1964/16/93", "Dz. U. z 1964 r. nr 16 poz. 93".
const DZIENNIK = /^dz\.?\s*u\.?/i;

export function rozpoznajTryb(wpis: string): Tryb {
  const t = (wpis || "").trim();
  if (!t) return "pytanie";
  if (DZIENNIK.test(t)) return "dziennik";
  if (SYGNATURA.test(t)) return "sygnatura";
  if (JEDNOSTKA.test(t)) return "jednostka";
  return "pytanie";
}
