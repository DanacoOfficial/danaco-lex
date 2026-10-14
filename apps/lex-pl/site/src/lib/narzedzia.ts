/** Nazwy narzędzi silnika są wewnętrzne — czytelnik widzi, gdzie szukano, nie jak to się nazywa w kodzie. */
export function nazwaNarzedzia(n: string): string {
  const t = (n || "").toLowerCase();
  if (t.includes("artykul")) return "przepisy";
  if (t.includes("orzecz")) return "orzecznictwo";
  if (t.includes("pakiet") || t.includes("szukaj")) return "orzeczenia i przepisy";
  if (t.includes("komentarz")) return "komentarze";
  if (t.includes("lini")) return "linie orzecznicze";
  return "baza";
}
