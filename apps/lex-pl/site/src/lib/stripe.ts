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

/** Dane wystawcy na każdej fakturze. Stripe nie pozwala ustawić ich na własnym koncie przez API,
 *  ale faktury dziedziczą stopkę i pola z klienta — dlatego klient jest tworzony przed kasą. */
export const WYSTAWCA = {
  stopka: "Wystawca: Danaco Holding Group sp. z o.o., ul. gen. J. Hallera 81, 43-400 Cieszyn · KRS 0000882447 · NIP 5482734802 · REGON 388115432",
  pola: [
    { name: "NIP wystawcy", value: "PL 5482734802" },
    { name: "Usługa", value: "Danaco LEX — pakiet Pro" },
  ],
} as const;

function daneKlienta(email: string, uzytkownikId: string): Record<string, string | number | boolean | undefined> {
  const d: Record<string, string | number | boolean | undefined> = {
    email,
    "metadata[uzytkownik_id]": uzytkownikId,
    "metadata[witryna]": "danaco-lex.pl",
    "invoice_settings[footer]": WYSTAWCA.stopka,
    "preferred_locales[0]": "pl",
  };
  WYSTAWCA.pola.forEach((p, i) => {
    d[`invoice_settings[custom_fields][${i}][name]`] = p.name;
    d[`invoice_settings[custom_fields][${i}][value]`] = p.value;
  });
  return d;
}

/** Klient Stripe dla adresu: istniejący (po e-mailu) z odświeżonymi danymi wystawcy albo nowy. */
export async function zapewnijKlienta(email: string, uzytkownikId: string): Promise<{ ok: true; id: string } | { ok: false; kod: string; opis?: string }> {
  const szukaj = await stripe<{ data: { id: string }[] }>(`/customers?email=${encodeURIComponent(email)}&limit=1`, undefined, "GET");
  if (!szukaj.ok) return szukaj;
  const istniejacy = szukaj.dane.data?.[0]?.id;
  const odp = istniejacy
    ? await stripe<{ id: string }>(`/customers/${istniejacy}`, daneKlienta(email, uzytkownikId))
    : await stripe<{ id: string }>("/customers", daneKlienta(email, uzytkownikId));
  return odp.ok ? { ok: true, id: odp.dane.id } : odp;
}

/** Sesja Checkout na subskrypcję Pro. Cena z cennika (grosze) — nie z żądania. */
export async function utworzSesjeZamowienia(email: string, uzytkownikId: string, powrotOk: string, powrotAnuluj: string) {
  const klient = await zapewnijKlienta(email, uzytkownikId);
  if (!klient.ok) return klient as { ok: false; kod: string; opis?: string };
  const wspolne = {
    mode: "subscription",
    customer: klient.id,
    "customer_update[address]": "auto",
    "customer_update[name]": "auto",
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
