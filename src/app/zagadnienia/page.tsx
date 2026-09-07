import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { ZAGADNIENIA } from "@/data/zagadnienia";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Zagadnienia",
  description:
    "Punkty wejścia dla osób, które znają swój problem, ale nie znają jego nazwy prawnej. " +
    "Przedawnienie, nakaz zapłaty, wypowiedzenie, alimenty, rozwód, egzekucja i inne.",
  alternates: { canonical: "https://danaco-lex.pl/zagadnienia" },
  openGraph: {
    title: "Zagadnienia",
    description: "Punkty wejścia dla osób, które znają swój problem, ale nie znają jego nazwy prawnej. " +
    "Przedawnienie, nakaz zapłaty, wypowiedzenie, alimenty, rozwód, egzekucja i inne.",
    url: "https://danaco-lex.pl/zagadnienia",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  const galezie = Array.from(new Set(ZAGADNIENIA.map((z) => z.galaz)));

  return (
    <Dokument
      nadtytul="Baza"
      tytul="Zagadnienia"
      wprowadzenie="Nie wiesz, jak nazwać swój problem po prawniczemu? Zacznij stąd. Każde zagadnienie prowadzi do wyszukiwarki z gotowym pytaniem."
      aktualizacja={STAN_BAZY.data}
    >
      {galezie.map((g) => (
        <section key={g}>
          <h2>{g}</h2>
          <div style={{ display: "grid", gap: "0.75rem", margin: "1.25rem 0 2rem" }}>
            {ZAGADNIENIA.filter((z) => z.galaz === g).map((z) => (
              <Link
                key={z.slug}
                href={`/zagadnienia/${z.slug}`}
                className="lx-karta"
                style={{ padding: "1rem 1.25rem", textDecoration: "none", color: "inherit", display: "block" }}
              >
                <h3
                  style={{
                    fontSize: "1.0625rem",
                    marginTop: 0,
                    marginBottom: "0.25rem",
                    color: "var(--color-brand-primary)",
                  }}
                >
                  {z.tytul}
                </h3>
                <p style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
                  {z.skrot}
                </p>
              </Link>
            ))}
          </div>
        </section>
      ))}

      <h2>Czego tu nie znajdziesz</h2>
      <p>
        Te strony są punktem wejścia, nie opracowaniem zagadnienia. Nie zastępują wyniku
        z bazy i niczego o prawie nie przesądzają — treść jest ogólna, a Twoja sprawa nie
        jest. Rozstrzygnięcie zawsze zależy od materiału źródłowego, który znajdzie
        wyszukiwarka, i od okoliczności, których ta strona nie zna.
      </p>
    </Dokument>
  );
}
