/**
 * Stripe Subscriptions bez zależności npm: wywołania REST i weryfikacja podpisu
 * webhooka HMAC-SHA256. Kwota nigdy nie przychodzi z przeglądarki — cena jest
 * liczona po stronie serwera z cennika i sprawdzana w webhooku.
 */
import { createHmac, timingSafeEqual } from "node:crypto";
import { PRO } from "@/data/cennik";

const KLUCZ = process.env.STRIPE_SECRET_KEY || "";
const SEKRET_WEBHOOKA = process.env.STRIPE_WEBHOOK_SECRET || "";
const CENA_ID = process.env.STRIPE_PRICE_ID || "";
const API = "https://api.stripe.com/v1";

export const platnosciWlaczone = () => Boolean(KLUCZ && SEKRET_WEBHOOKA);

function koduj(obiekt: Record<string, string | number | boolean | undefined>, przedrostek = ""): string {
  return Object.entries(obiekt)
    .filter(([, v]) => v !== undefined)
    .map(([k, v]) => `${encodeURIComponent(przedrostek ? `${przedrostek}[${k}]` : k)}=${encodeURIComponent(String(v))}`)
    .join("&");
}

export async function stripe<T = Record<string, unknown>>(sciezka: string, dane?: Record<string, string | number | boolean | undefined>, metoda = "POST"): Promise<{ ok: true; dane: T } | { ok: false; kod: string; opis?: string }> {
  if (!KLUCZ) return { ok: false, kod: "brak_klucza" };
  try {
    const odp = await fetch(`${API}${sciezka}`, {
      method: metoda,
      headers: { Authorization: `Bearer ${KLUCZ}`, "Content-Type": "application/x-www-form-urlencoded" },
      body: metoda === "POST" && dane ? koduj(dane) : undefined,
      cache: "no-store",
    });
    const tresc = (await odp.json()) as T & { error?: { message?: string; code?: string } };
    if (!odp.ok) return { ok: false, kod: tresc.error?.code || "blad_stripe", opis: tresc.error?.message };
    return { ok: true, dane: tresc };
  } catch {
    return { ok: false, kod: "brak_polaczenia" };
  }
}

/** Sesja Checkout na subskrypcję Pro. Cena z cennika (grosze) — nie z żądania. */
export async function utworzSesjeZamowienia(email: string, uzytkownikId: string, powrotOk: string, powrotAnuluj: string) {
  const wspolne = {
    mode: "subscription",
    customer_email: email,
    client_reference_id: uzytkownikId,
    success_url: powrotOk,
    cancel_url: powrotAnuluj,
    locale: "pl",
    // Metod platnosci nie wskazujemy: BLIK i Przelewy24 nie dzialaja w trybie subskrypcji,
    // Stripe dobiera metody zgodne z abonamentem wg ustawien konta.
    "subscription_data[metadata][uzytkownik_id]": uzytkownikId,
    "metadata[uzytkownik_id]": uzytkownikId,
    "metadata[kwota_grosze]": PRO.cenaGrosze,
    allow_promotion_codes: "false",
    billing_address_collection: "required",
    "tax_id_collection[enabled]": "true",
    "invoice_creation[enabled]": undefined,
  };
  const linia = CENA_ID
    ? { "line_items[0][price]": CENA_ID, "line_items[0][quantity]": 1 }
    : {
        "line_items[0][quantity]": 1,
        "line_items[0][price_data][currency]": "pln",
        "line_items[0][price_data][unit_amount]": PRO.cenaGrosze,
        "line_items[0][price_data][recurring][interval]": "month",
        "line_items[0][price_data][product_data][name]": `Danaco LEX — pakiet ${PRO.nazwa}`,
        "line_items[0][price_data][product_data][description]": PRO.opis,
      };
  return stripe<{ id: string; url: string }>("/checkout/sessions", { ...wspolne, ...linia });
}

/** Weryfikacja nagłówka Stripe-Signature (schemat v1, tolerancja 5 minut). */
export function podpisZgodny(surowe: string, naglowek: string | null): boolean {
  if (!SEKRET_WEBHOOKA || !naglowek) return false;
  const czesci = Object.fromEntries(naglowek.split(",").map((x) => x.split("=") as [string, string]));
  const t = czesci.t;
  const v1 = naglowek.split(",").filter((x) => x.startsWith("v1=")).map((x) => x.slice(3));
  if (!t || v1.length === 0) return false;
  if (Math.abs(Date.now() / 1000 - Number(t)) > 300) return false;
  const oczekiwany = createHmac("sha256", SEKRET_WEBHOOKA).update(`${t}.${surowe}`).digest("hex");
  return v1.some((p) => p.length === oczekiwany.length && timingSafeEqual(Buffer.from(p), Buffer.from(oczekiwany)));
}

export function isoZUnix(s?: number | null): string | undefined {
  return s ? new Date(s * 1000).toISOString() : undefined;
}
