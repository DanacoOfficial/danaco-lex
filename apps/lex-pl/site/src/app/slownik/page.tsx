import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { SLOWNIK } from "@/data/slownik";
import { slugPojecia } from "./[pojecie]/page";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Słownik pojęć",
  description:
    "Źródło przy zdaniu, lista sprawdzonych zapytań, autoteza, linia orzecznicza, metryka aktu — pojęcia potrzebne, " +
    "żeby zrozumieć wynik wyszukiwania w Danaco LEX.",
  alternates: { canonical: "https://danaco-lex.pl/slownik" },
  openGraph: {
    title: "Słownik pojęć",
    description: "Źródło przy zdaniu, lista sprawdzonych zapytań, autoteza, linia orzecznicza, metryka aktu — pojęcia potrzebne, " +
    "żeby zrozumieć wynik wyszukiwania w Danaco LEX.",
    url: "https://danaco-lex.pl/slownik",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  const grupy = Array.from(new Set(SLOWNIK.map((h) => h.grupa)));

  return (
    <Dokument
      nadtytul="Pomoc"
      tytul="Słownik pojęć"
      wprowadzenie="Pojęcia, którymi posługuje się ten serwis. Nie słownik prawniczy — słownik tego, co widzisz na ekranie."
      aktualizacja={STAN_BAZY.data}
      spis={grupy.map((g) => ({ id: g.toLowerCase().replace(/\s+/g, "-"), nazwa: g }))}
    >
      {grupy.map((g) => (
        <section key={g}>
          <h2 id={g.toLowerCase().replace(/\s+/g, "-")}>{g}</h2>
          <dl style={{ margin: "1.25rem 0 2rem", display: "grid", gap: "1rem" }}>
            {SLOWNIK.filter((h) => h.grupa === g).map((h) => (
              <div key={h.termin} className="lx-karta" style={{ padding: "1rem 1.25rem" }}>
                <dt
                  style={{
                    fontWeight: 600,
                    fontSize: "1rem",
                    color: "var(--color-text-primary)",
                    marginBottom: "0.3125rem",
                  }}
                >
                  {h.termin}
                </dt>
                <dd style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
                  {h.opis}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      ))}

      <p>
        Pojęć prawniczych jako takich tu nie tłumaczymy — od tego są komentarze w bazie.
        Zobacz też <Link href="/metodyka">Metodykę wyszukiwania</Link>.
      </p>
    </Dokument>
  );
}
