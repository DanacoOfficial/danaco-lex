import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import FormularzLinku from "@/components/konto/FormularzLinku";
import { sesja } from "@/lib/sesja";
import { komunikat } from "@/lib/konta";

export const metadata: Metadata = {
  title: "Logowanie",
  description: "Logowanie do Danaco LEX jednorazowym linkiem wysyłanym na adres poczty. Bez hasła.",
  robots: { index: false, follow: true },
  alternates: { canonical: "https://danaco-lex.pl/zaloguj" },
  openGraph: {
    title: "Logowanie",
    description: "Logowanie do Danaco LEX jednorazowym linkiem wysyłanym na adres poczty. Bez hasła.",
    url: "https://danaco-lex.pl/zaloguj",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default async function Strona({ searchParams }: { searchParams: Promise<{ powrot?: string; blad?: string }> }) {
  const s = await sesja();
  const { powrot, blad } = await searchParams;
  const cel = powrot && powrot.startsWith("/") && !powrot.startsWith("//") ? powrot : undefined;
  if (s.ok && s.zalogowany) redirect(cel || "/panel");
  return (
    <section className="sekcja lx-pojemnik">
      <div className="bramka">
        <div className="bramka__tresc">
          <p className="sekcja__nad">Logowanie</p>
          <h1 className="sekcja__tytul">Wyślemy link, nie pytamy o hasło</h1>
          <p className="sekcja__lead">
            Podaj adres, na który założono konto. List z jednorazowym linkiem przychodzi
            w ciągu minuty; link działa 30 minut i tylko raz.
          </p>
          {blad && <p className="lx-pole__blad" role="alert">{komunikat(blad)}</p>}
          <p className="konto__drobne">
            Nie masz konta? <Link href="/rejestracja">Załóż je</Link> — pierwsze 7 dni bezpłatnie.
          </p>
        </div>
        <div className="lx-karta bramka__karta">
          <h2 className="karta__tytul">Zaloguj się</h2>
          <FormularzLinku cel="logowanie" powrot={cel} />
        </div>
      </div>
    </section>
  );
}
