/**
 * Odmiana rzeczownika po liczebniku: 1 orzeczenie, 2 orzeczenia, 5 orzeczeń.
 * Jedna funkcja na cały serwis — e-kancelaria ma „22 artykułów" dlatego, że
 * każda strona odmieniała po swojemu.
 */
export type Formy = readonly [string, string, string];

export function odmien(n: number, formy: Formy): string {
  const a = Math.abs(Math.trunc(n));
  if (a === 1) return formy[0];
  const r10 = a % 10;
  const r100 = a % 100;
  if (r10 >= 2 && r10 <= 4 && (r100 < 12 || r100 > 14)) return formy[1];
  return formy[2];
}

export function liczbaZ(n: number, formy: Formy): string {
  return `${n.toLocaleString("pl-PL")} ${odmien(n, formy)}`;
}

export const ORZECZENIA: Formy = ["orzeczenie", "orzeczenia", "orzeczeń"];
export const PRZEPISY: Formy = ["przepis", "przepisy", "przepisów"];
export const AKTY: Formy = ["akt prawny", "akty prawne", "aktów prawnych"];
export const ZAPYTANIA: Formy = ["zapytanie", "zapytania", "zapytań"];
export const DNI: Formy = ["dzień", "dni", "dni"];
export const KREDYTY: Formy = ["kredyt", "kredyty", "kredytów"];
