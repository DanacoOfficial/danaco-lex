import type { Metadata } from "next";
import { ogStrony } from "@/lib/meta";
import Link from "next/link";
import { notFound } from "next/navigation";
import Dokument from "@/components/layout/Dokument";
import { KODEKSY_STRONY } from "@/data/kodeksy-strony";
import { STAN_BAZY } from "@/data/baza";

export function generateStaticParams() {
  return KODEKSY_STRONY.map((k) => ({ kodeks: k.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ kodeks: string }>;
}): Promise<Metadata> {
  const { kodeks } = await params;
  const k = KODEKSY_STRONY.find((x) => x.slug === kodeks);
  if (!k) return { title: "Nie znaleziono" };
  const tytul = `${k.nazwa} (${k.skrot})`;
  const opis =
    `${k.nazwa} w bazie Danaco LEX: struktura, kluczowe przepisy i orzecznictwo. ` +
    `Opisz zagadnienie zwykłym zdaniem — wyszukiwarka ułoży zapytania za Ciebie.`;
  return { title: tytul, description: opis, ...ogStrony(tytul, opis, `/przepisy/${k.slug}`) };
}

export default async function Strona({ params }: { params: Promise<{ kodeks: string }> }) {
  const { kodeks } = await params;
  const k = KODEKSY_STRONY.find((x) => x.slug === kodeks);
  if (!k) notFound();

  const inne = KODEKSY_STRONY.filter((x) => x.slug !== k.slug);

  return (
    <Dokument
      nadtytul={`Przepisy · ${k.skrot}`}
      tytul={k.nazwa}
      wprowadzenie={k.wstep}
      aktualizacja={STAN_BAZY.data}
    >
      <div
        className="lx-karta"
        style={{ padding: "0.875rem 1.125rem", marginBottom: "2rem", display: "inline-block" }}
      >
        <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>Publikator: </span>
        <span style={{ fontFamily: "var(--font-legal)", fontSize: "0.875rem" }}>{k.publikator}</span>
      </div>

      <h2>Układ kodeksu</h2>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Dział</th>
              <th>Co obejmuje</th>
            </tr>
          </thead>
          <tbody>
            {k.dzialy.map((d) => (
              <tr key={d.nazwa}>
                <td>
                  <strong>{d.nazwa}</strong>
                </td>
                <td>{d.opis}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2>Przepisy, po które sięga się najczęściej</h2>
      <div style={{ display: "grid", gap: "0.75rem", margin: "1.5rem 0 2.5rem" }}>
        {k.kluczowe.map((p) => (
          <Link
            key={p.jednostka}
            href={`/szukaj?q=${encodeURIComponent(`${p.jednostka} ${k.skrot}`)}`}
            className="lx-karta"
            style={{ padding: "1rem 1.25rem", textDecoration: "none", color: "inherit", display: "block" }}
          >
            <div style={{ display: "flex", alignItems: "baseline", gap: "0.625rem", flexWrap: "wrap" }}>
              <span
                style={{
                  fontFamily: "var(--font-legal)",
                  fontSize: "0.875rem",
                  fontWeight: 600,
                  color: "var(--color-brand-primary)",
                }}
              >
                {p.jednostka} {k.skrot}
              </span>
              <strong style={{ fontSize: "0.9375rem" }}>{p.tytul}</strong>
            </div>
            <p style={{ margin: "0.375rem 0 0", fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
              {p.o_czym}
            </p>
          </Link>
        ))}
      </div>
      <p style={{ fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
        Opisy powyżej są skrótem redakcyjnym, nie brzmieniem przepisu. Kliknięcie otwiera
        wyszukiwarkę, która pobierze treść jednostki z bazy wraz z metryką aktu.
      </p>

      <h2>Zacznij od pytania</h2>
      <ul style={{ listStyle: "none", margin: "1.25rem 0 2.5rem", padding: 0, display: "grid", gap: "0.5rem" }}>
        {k.pytania.map((p) => (
          <li key={p}>
            <Link
              href={`/szukaj?q=${encodeURIComponent(p)}`}
              className="lx-karta"
              style={{
                display: "block",
                padding: "0.75rem 1rem",
                fontSize: "0.9375rem",
                textDecoration: "none",
                color: "var(--color-text-primary)",
              }}
            >
              {p}
            </Link>
          </li>
        ))}
      </ul>

      <h2>Pozostałe kodeksy</h2>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "1rem" }}>
        {inne.map((x) => (
          <Link
            key={x.slug}
            href={`/przepisy/${x.slug}`}
            style={{
              fontSize: "0.875rem",
              border: "1px solid var(--color-border-default)",
              borderRadius: "999px",
              padding: "0.375rem 0.875rem",
              textDecoration: "none",
              color: "var(--color-text-secondary)",
            }}
          >
            {x.nazwa}
          </Link>
        ))}
      </div>
    </Dokument>
  );
}
