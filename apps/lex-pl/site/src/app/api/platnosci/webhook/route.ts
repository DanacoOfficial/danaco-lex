import { NextResponse } from "next/server";
import { konta } from "@/lib/konta";
import { podpisZgodny, stripe, isoZUnix } from "@/lib/stripe";
import { PRO } from "@/data/cennik";

export const runtime = "nodejs";
export const dynamic = "force-dynamic";

type Zdarzenie = { id: string; type: string; data: { object: Record<string, unknown> } };

/**
 * Webhook Stripe. Obcy podpis jest odrzucany zanim cokolwiek zostanie
 * odczytane. Kwota z faktury jest sprawdzana z cennikiem — pakiet za 299 zł
 * opłacony inną kwotą nie włącza dostępu, tylko trafia do dziennika.
 */
export async function POST(zadanie: Request) {
  const surowe = await zadanie.text();
  if (!podpisZgodny(surowe, zadanie.headers.get("stripe-signature"))) {
    return NextResponse.json({ blad: "Nieprawidłowy podpis." }, { status: 400 });
  }
  let z: Zdarzenie;
  try {
    z = JSON.parse(surowe) as Zdarzenie;
  } catch {
    return NextResponse.json({ blad: "Nieprawidłowe zdarzenie." }, { status: 400 });
  }
  const o = z.data.object;
  try {
    switch (z.type) {
      case "checkout.session.completed": {
        const subId = String(o.subscription || "");
        const sub = subId ? await stripe<Record<string, unknown>>(`/subscriptions/${subId}`, undefined, "GET") : null;
        const okres = sub?.ok ? sub.dane : null;
        await konta("/subskrypcja/ustaw", {
          uzytkownik_id: String(o.client_reference_id || ""),
          email: typeof o.customer_email === "string" ? o.customer_email : (o.customer_details as { email?: string } | undefined)?.email,
          subskrypcja: {
            stan: "aktywna",
            stripe_subskrypcja: subId,
            stripe_klient: String(o.customer || ""),
            okres_od: isoZUnix(okres?.current_period_start as number | undefined),
            okres_do: isoZUnix(okres?.current_period_end as number | undefined),
          },
          list: "subskrypcja_potwierdzona",
        });
        break;
      }
      case "invoice.paid": {
        const kwota = Number(o.amount_paid || 0);
        const subId = String(o.subscription || "");
        const okres = (o.lines as { data?: { period?: { start?: number; end?: number } }[] } | undefined)?.data?.[0]?.period;
        const zgodna = kwota === PRO.cenaGrosze;
        await konta("/subskrypcja/ustaw", {
          email: typeof o.customer_email === "string" ? o.customer_email : undefined,
          uzytkownik_id: (o.subscription_details as { metadata?: { uzytkownik_id?: string } } | undefined)?.metadata?.uzytkownik_id,
          subskrypcja: { stan: zgodna ? "aktywna" : "zalegla", stripe_subskrypcja: subId, stripe_klient: String(o.customer || ""), okres_od: isoZUnix(okres?.start), okres_do: isoZUnix(okres?.end) },
          platnosc: { stripe_id: String(o.id), rodzaj: "faktura", kwota_grosze: kwota, waluta: String(o.currency || "pln"), stan: zgodna ? "oplacona" : "niezgodna_kwota", faktura_url: typeof o.hosted_invoice_url === "string" ? o.hosted_invoice_url : null, surowe: { zdarzenie: z.id, numer: o.number } },
        });
        break;
      }
      case "invoice.payment_failed": {
        await konta("/subskrypcja/ustaw", {
          email: typeof o.customer_email === "string" ? o.customer_email : undefined,
          uzytkownik_id: (o.subscription_details as { metadata?: { uzytkownik_id?: string } } | undefined)?.metadata?.uzytkownik_id,
          subskrypcja: { stan: "zalegla", stripe_subskrypcja: String(o.subscription || ""), stripe_klient: String(o.customer || "") },
          list: "platnosc_nieudana",
        });
        break;
      }
      case "customer.subscription.updated": {
        const meta = o.metadata as { uzytkownik_id?: string } | undefined;
        await konta("/subskrypcja/ustaw", {
          uzytkownik_id: meta?.uzytkownik_id,
          subskrypcja: { stan: o.status === "active" || o.status === "trialing" ? "aktywna" : o.status === "past_due" ? "zalegla" : o.status === "canceled" ? "anulowana" : "aktywna", stripe_subskrypcja: String(o.id), stripe_klient: String(o.customer || ""), okres_od: isoZUnix(o.current_period_start as number), okres_do: isoZUnix(o.current_period_end as number), anulowana_na_koniec: Boolean(o.cancel_at_period_end) },
          list: o.cancel_at_period_end ? "rezygnacja" : undefined,
        });
        break;
      }
      case "customer.subscription.deleted": {
        const meta = o.metadata as { uzytkownik_id?: string } | undefined;
        await konta("/subskrypcja/ustaw", {
          uzytkownik_id: meta?.uzytkownik_id,
          subskrypcja: { stan: "anulowana", stripe_subskrypcja: String(o.id), stripe_klient: String(o.customer || ""), okres_do: isoZUnix(o.current_period_end as number) },
        });
        break;
      }
      default:
        break;
    }
  } catch {
    return NextResponse.json({ blad: "Nie udało się zapisać zdarzenia." }, { status: 500 });
  }
  return NextResponse.json({ ok: true });
}
