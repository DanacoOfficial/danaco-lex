import Link from "next/link";
import Dokument from "./Dokument";

export type BlokKorzysci = { tytul: string; tresc: string };

export default function StronaDlaKogos({
  nadtytul,
  tytul,
  wprowadzenie,
  problem,
  korzysci,
  zastosowania,
  aktualizacja,
}: {
  nadtytul: string;
  tytul: string;
  wprowadzenie: string;
  problem: string[];
  korzysci: BlokKorzysci[];
  zastosowania: { pytanie: string }[];
  aktualizacja: string;
}) {
  return (
    <Dokument
      nadtytul={nadtytul}
      tytul={tytul}
      wprowadzenie={wprowadzenie}
      aktualizacja={aktualizacja}
    >
      <h2>Problem</h2>
      {problem.map((p, i) => (
        <p key={i}>{p}</p>
      ))}

      <h2>Co daje Danaco LEX</h2>
      <div style={{ display: "grid", gap: "1rem", margin: "1.5rem 0 2.5rem" }}>
        {korzysci.map((k) => (
          <div key={k.tytul} className="lx-karta" style={{ padding: "1.125rem 1.375rem" }}>
            <h3 style={{ fontSize: "1.0625rem", marginTop: 0, marginBottom: "0.375rem" }}>
              {k.tytul}
            </h3>
            <p style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
              {k.tresc}
            </p>
          </div>
        ))}
      </div>

      <h2>Zacznij od tych pytań</h2>
      <ul style={{ listStyle: "none", margin: "1.25rem 0 2rem", padding: 0, display: "grid", gap: "0.5rem" }}>
        {zastosowania.map((z) => (
          <li key={z.pytanie}>
            <Link
              href={`/szukaj?q=${encodeURIComponent(z.pytanie)}`}
              className="lx-karta"
              style={{
                display: "block",
                padding: "0.75rem 1rem",
                fontSize: "0.9375rem",
                textDecoration: "none",
                color: "var(--color-text-primary)",
              }}
            >
              {z.pytanie}
            </Link>
          </li>
        ))}
      </ul>

      <h2>Dostęp i koszt</h2>
      <p>
        Korzystanie z wyszukiwarki jest bezpłatne i nie wymaga konta. Dla zastosowań
        maszynowych — integracji z systemem wewnętrznym, przetwarzania wsadowego — służy{" "}
        <Link href="/dokumentacja/api">API dla instytucji</Link>, również bezpłatne, z limitem
        ustalanym indywidualnie.
      </p>
      <p>
        Przed wdrożeniem w pracy zawodowej przeczytaj{" "}
        <Link href="/granice">Granice systemu</Link>. Serwis jest narzędziem wyszukiwawczym
        i nie zastępuje weryfikacji w publikatorze urzędowym.
      </p>
    </Dokument>
  );
}
