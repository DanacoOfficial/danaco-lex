import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Check } from "lucide-react";
import FormularzLinku from "@/components/konto/FormularzLinku";
import { sesja } from "@/lib/sesja";
import { DOSTEP, OKRES_PROBNY_DNI, PRO } from "@/data/cennik";

export const metadata: Metadata = {
  title: "Rejestracja",
  description: `Załóż konto w Danaco LEX: ${OKRES_PROBNY_DNI} dni bezpłatnego dostępu do repozytorium prawa i inteligentnej wyszukiwarki. Bez hasła, bez karty.`,
  robots: { index: true, follow: true },
  alternates: { canonical: "https://danaco-lex.pl/rejestracja" },
  openGraph: {
    title: "Rejestracja",
    description: `Załóż konto w Danaco LEX: ${OKRES_PROBNY_DNI} dni bezpłatnego dostępu do repozytorium prawa i inteligentnej wyszukiwarki. Bez hasła, bez karty.`,
    url: "https://danaco-lex.pl/rejestracja",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default async function Strona({ searchParams }: { searchParams: Promise<{ powrot?: string }> }) {
  const s = await sesja();
  if (s.ok && s.zalogowany) redirect("/panel");
  const { powrot } = await searchParams;
  const cel = powrot && powrot.startsWith("/") && !powrot.startsWith("//") ? powrot : undefined;
  return (
    <section className="sekcja lx-pojemnik">
      <div className="bramka">
        <div className="bramka__tresc">
          <p className="sekcja__nad">Rejestracja</p>
          <h1 className="sekcja__tytul">{OKRES_PROBNY_DNI} dni bezpłatnie. Bez hasła, bez karty</h1>
          <p className="sekcja__lead">{DOSTEP.probny}</p>
          <ul className="produkt__lista">
            {PRO.zawiera.slice(0, 4).map((p) => (
              <li key={p} className="produkt__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{p}</span></li>
            ))}
          </ul>
          <p className="konto__drobne">
            Masz już konto? <Link href="/zaloguj">Zaloguj się</Link>. Zasady: <Link href="/cennik">cennik</Link>, <Link href="/regulamin">regulamin</Link>.
          </p>
        </div>
        <div className="lx-karta bramka__karta">
          <h2 className="karta__tytul">Załóż konto</h2>
          <FormularzLinku cel="rejestracja" powrot={cel} />
        </div>
      </div>
    </section>
  );
}
