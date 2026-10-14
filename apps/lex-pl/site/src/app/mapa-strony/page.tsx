import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STOPKA } from "@/data/nawigacja";
import { STAN_BAZY } from "@/data/baza";
import { KODEKSY_STRONY } from "@/data/kodeksy-strony";
import { ZAGADNIENIA } from "@/data/zagadnienia";

export const metadata: Metadata = {
  title: "Mapa strony",
  description: "Wszystkie strony serwisu danaco-lex.pl w jednym miejscu.",
  alternates: { canonical: "https://danaco-lex.pl/mapa-strony" },
  openGraph: {
    title: "Mapa strony",
    description: "Wszystkie strony serwisu danaco-lex.pl w jednym miejscu.",
    url: "https://danaco-lex.pl/mapa-strony",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Nawigacja"
      tytul="Mapa strony"
      wprowadzenie="Wszystkie strony serwisu, pogrupowane."
      aktualizacja={STAN_BAZY.data}
    >
      <div style={{ display: "grid", gap: "2rem", marginTop: "1.5rem" }}>
        <section>
          <h2 style={{ marginTop: 0 }}>Start</h2>
          <ul>
            <li>
              <Link href="/">Strona główna</Link>
            </li>
            <li>
              <Link href="/szukaj">Wyszukiwarka</Link>
            </li>
            <li>
              <Link href="/o-nas">O projekcie</Link>
            </li>
          </ul>
        </section>

        <section>
          <h2 style={{ marginTop: 0 }}>Kodeksy</h2>
          <ul>
            {KODEKSY_STRONY.map((k) => (
              <li key={k.slug}>
                <Link href={`/przepisy/${k.slug}`}>
                  {k.nazwa} ({k.skrot})
                </Link>
              </li>
            ))}
          </ul>
        </section>

        <section>
          <h2 style={{ marginTop: 0 }}>Zagadnienia</h2>
          <ul>
            {ZAGADNIENIA.map((z) => (
              <li key={z.slug}>
                <Link href={`/zagadnienia/${z.slug}`}>{z.tytul}</Link>
              </li>
            ))}
          </ul>
        </section>

        {STOPKA.map((grupa) => (
          <section key={grupa.tytul}>
            <h2 style={{ marginTop: 0 }}>{grupa.tytul}</h2>
            <ul>
              {grupa.pozycje.map((p) => (
                <li key={p.href}>
                  <Link href={p.href}>{p.nazwa}</Link>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>
    </Dokument>
  );
}
