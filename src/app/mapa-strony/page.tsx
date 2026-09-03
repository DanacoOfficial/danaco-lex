import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STOPKA } from "@/data/nawigacja";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Mapa strony",
  description: "Wszystkie strony serwisu danaco-lex.pl w jednym miejscu.",
  alternates: { canonical: "https://danaco-lex.pl/mapa-strony" },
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
