import type { Metadata } from "next";
import { ogStrony } from "@/lib/meta";
import Link from "next/link";
import { notFound } from "next/navigation";
import Dokument from "@/components/layout/Dokument";
import { ZAGADNIENIA } from "@/data/zagadnienia";
import { STAN_BAZY } from "@/data/baza";

export function generateStaticParams() {
  return ZAGADNIENIA.map((z) => ({ slug: z.slug }));
}

export async function generateMetadata({
  params,
}: {
  params: Promise<{ slug: string }>;
}): Promise<Metadata> {
  const { slug } = await params;
  const z = ZAGADNIENIA.find((x) => x.slug === slug);
  if (!z) return { title: "Nie znaleziono" };
  const opis = `${z.skrot} Od czego zacząć, na co uważać i jakie pytania zadać bazie Danaco LEX.`;
  return { title: z.tytul, description: opis, ...ogStrony(z.tytul, opis, `/zagadnienia/${z.slug}`) };
}

export default async function Strona({ params }: { params: Promise<{ slug: string }> }) {
  const { slug } = await params;
  const z = ZAGADNIENIA.find((x) => x.slug === slug);
  if (!z) notFound();

  const powiazane = z.powiazane
    .map((s) => ZAGADNIENIA.find((x) => x.slug === s))
    .filter((x): x is NonNullable<typeof x> => Boolean(x));

  return (
    <Dokument
      nadtytul={`Zagadnienie · ${z.galaz}`}
      tytul={z.tytul}
      wprowadzenie={z.wstep}
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Od czego zacząć</h2>
      <ol>
        {z.odCzegoZaczac.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ol>

      <h2>Na co uważać</h2>
      <ul>
        {z.naCoUwazac.map((p) => (
          <li key={p}>{p}</li>
        ))}
      </ul>

      <div
        className="lx-karta"
        style={{
          padding: "1rem 1.25rem",
          borderLeft: "3px solid var(--color-warning)",
          background: "var(--color-warning-bg)",
          margin: "1.75rem 0 2.5rem",
        }}
      >
        <p style={{ margin: 0, fontSize: "0.9375rem" }}>
          Powyższe jest ogólnym opisem zagadnienia, nie oceną Twojej sprawy i nie źródłem
          prawa. Brzmienie przepisów i orzecznictwo pobierz z bazy — pytania poniżej robią
          to jednym kliknięciem.
        </p>
      </div>

      <h2>Zadaj to bazie</h2>
      <ul style={{ listStyle: "none", margin: "1.25rem 0 2.5rem", padding: 0, display: "grid", gap: "0.5rem" }}>
        {z.pytania.map((p) => (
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

      {powiazane.length > 0 && (
        <>
          <h2>Zagadnienia powiązane</h2>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginTop: "1rem" }}>
            {powiazane.map((p) => (
              <Link
                key={p.slug}
                href={`/zagadnienia/${p.slug}`}
                style={{
                  fontSize: "0.875rem",
                  border: "1px solid var(--color-border-default)",
                  borderRadius: "999px",
                  padding: "0.375rem 0.875rem",
                  textDecoration: "none",
                  color: "var(--color-text-secondary)",
                }}
              >
                {p.tytul}
              </Link>
            ))}
          </div>
        </>
      )}

      <p style={{ marginTop: "2.5rem" }}>
        <Link href="/zagadnienia">← Wszystkie zagadnienia</Link>
      </p>
    </Dokument>
  );
}
