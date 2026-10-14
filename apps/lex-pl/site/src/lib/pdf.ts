/** Łącze do generatora PDF na danaco-server (127.0.0.1). Zwraca plik albo stan przygotowania. */
const ADRES = process.env.LEX_PDF_URL || "http://127.0.0.1:8796";
const SEKRET = process.env.LEX_PDF_SEKRET || "";
const LIMIT_MS = Number(process.env.LEX_PDF_LIMIT_MS || 90_000);

export type OdpPdf =
  | { ok: true; gotowy: true; dane: ArrayBuffer; nazwa: string }
  | { ok: true; gotowy: false; stan: string; znakow?: number }
  | { ok: false; kod: string };

export async function pobierzPdf(sciezka: string, znakWodny: boolean, czekaj = false): Promise<OdpPdf> {
  if (!SEKRET) return { ok: false, kod: "brak_sekretu" };
  const stoper = new AbortController();
  const budzik = setTimeout(() => stoper.abort(), LIMIT_MS);
  try {
    const odp = await fetch(`${ADRES}${sciezka}?znak_wodny=${znakWodny ? 1 : 0}&czekaj=${czekaj ? 1 : 0}`, {
      headers: { "X-Lex-Sekret": SEKRET }, signal: stoper.signal, cache: "no-store",
    });
    if (odp.status === 200 && (odp.headers.get("content-type") || "").includes("pdf")) {
      return { ok: true, gotowy: true, dane: await odp.arrayBuffer(), nazwa: odp.headers.get("x-nazwa-pliku") || "danaco-lex.pdf" };
    }
    const tresc = (await odp.json()) as { ok?: boolean; kod?: string; stan?: string; znakow?: number };
    if (odp.status === 202 && tresc.ok) return { ok: true, gotowy: false, stan: tresc.stan || "w_przygotowaniu", znakow: tresc.znakow };
    return { ok: false, kod: tresc.kod || "blad_uslugi" };
  } catch {
    return { ok: false, kod: "brak_polaczenia" };
  } finally {
    clearTimeout(budzik);
  }
}
