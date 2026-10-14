import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { FAQ } from "@/data/faq";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Pytania i odpowiedzi",
  description:
    "Ile to kosztuje, skąd wiadomo, że odpowiedź nie jest zmyślona, jak aktualne są dane " +
    "i czy wyniku można użyć w piśmie procesowym.",
  alternates: { canonical: "https://danaco-lex.pl/faq" },
  openGraph: {
    title: "Pytania i odpowiedzi",
    description: "Ile to kosztuje, skąd wiadomo, że odpowiedź nie jest zmyślona, jak aktualne są dane " +
    "i czy wyniku można użyć w piśmie procesowym.",
    url: "https://danaco-lex.pl/faq",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  const dane = {
    "@context": "https://schema.org",
    "@type": "FAQPage",
    mainEntity: FAQ.flatMap((g) =>
      g.pytania.map((q) => ({
        "@type": "Question",
        name: q.p,
        acceptedAnswer: { "@type": "Answer", text: q.o },
      })),
    ),
  };

  return (
    <>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(dane) }}
      />
      <Dokument
        nadtytul="Pomoc"
        tytul="Pytania i odpowiedzi"
        wprowadzenie="Zebrane pytania o zakres bazy, wiarygodność wyników i dopuszczalne zastosowania."
        aktualizacja={STAN_BAZY.data}
        spis={FAQ.map((g) => ({ id: g.grupa.toLowerCase().replace(/\s+/g, "-"), nazwa: g.grupa }))}
      >
        {FAQ.map((g) => (
          <section key={g.grupa}>
            <h2 id={g.grupa.toLowerCase().replace(/\s+/g, "-")}>{g.grupa}</h2>
            <div style={{ display: "grid", gap: "0.75rem", marginBottom: "1rem" }}>
              {g.pytania.map((q) => (
                <details key={q.p} className="lx-karta" style={{ padding: "1rem 1.25rem" }}>
                  <summary
                    style={{
                      cursor: "pointer",
                      fontWeight: 600,
                      color: "var(--color-text-primary)",
                      fontSize: "1rem",
                    }}
                  >
                    {q.p}
                  </summary>
                  <p
                    style={{
                      margin: "0.75rem 0 0",
                      fontSize: "0.9375rem",
                      color: "var(--color-text-secondary)",
                    }}
                  >
                    {q.o}
                  </p>
                </details>
              ))}
            </div>
          </section>
        ))}

        <h2>Nie ma tu Twojego pytania</h2>
        <p>
          Napisz na <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>.
          Zobacz też <Link href="/granice">Czego nie robimy</Link> — tam jest pełne
          wyliczenie tego, czego serwis nie robi.
        </p>
      </Dokument>
    </>
  );
}
