import Link from "next/link";
import PoleNaStronieGlownej from "@/components/ui/PoleNaStronieGlownej";
import { ZBIORY, STAN_BAZY, liczba } from "@/data/baza";
import { ZAGADNIENIA } from "@/data/zagadnienia";

const KROKI = [
  {
    nr: "1",
    tytul: "Piszesz zwykłym zdaniem",
    tresc:
      "Bez operatorów, bez cudzysłowów, bez znajomości nazw aktów. \u201eCzy pracodawca " +
      "może wypowiedzieć umowę bez podania przyczyny\u201d — to wystarczy za całe zapytanie.",
  },
  {
    nr: "2",
    tytul: "Wyszukiwarka układa zapytania",
    tresc:
      "Model rozpoznaje zagadnienie i sam dobiera frazy — zwykle od czterech do siedmiu. " +
      "Pierwsze nietrafione przeformułowuje i szuka jeszcze raz, innym słownictwem.",
  },
  {
    nr: "3",
    tytul: "Wykonuje je w bazie",
    tresc:
      "Przepisy, orzecznictwo, komentarze i linie orzecznicze — pełnotekstowo i znaczeniowo. " +
      "Widzisz jawną listę tego, czego w Twoim imieniu szukano.",
  },
  {
    nr: "4",
    tytul: "Dostajesz materiał ze wskazaniem źródła",
    tresc:
      "Każde zdanie odpowiedzi ma kotwicę do jednostki redakcyjnej albo sygnatury. " +
      "Zdanie bez źródła nie trafia na ekran.",
  },
];

export default function Strona() {
  return (
    <>
      <section
        style={{
          background: "var(--color-bg-hero)",
          color: "var(--color-text-light)",
          paddingBlock: "5rem 5.5rem",
        }}
      >
        <div
          className="kontener"
          style={{ display: "grid", justifyItems: "center", textAlign: "center", gap: "1.5rem" }}
        >
          <p
            style={{
              margin: 0,
              fontSize: "0.75rem",
              fontWeight: 700,
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: "var(--color-brand-gold)",
            }}
          >
            Baza polskiego prawa · dostęp bezpłatny
          </p>

          <h1
            style={{
              margin: 0,
              fontSize: "clamp(2.25rem, 5.5vw, 3.75rem)",
              color: "var(--color-text-light)",
              maxWidth: "18ch",
            }}
          >
            Nie musisz umieć szukać
          </h1>

          <p
            style={{
              margin: 0,
              maxWidth: "62ch",
              fontSize: "1.125rem",
              lineHeight: 1.65,
              color: "var(--color-text-light-secondary)",
            }}
          >
            Napisz zwykłym zdaniem, czego potrzebujesz. Wyszukiwarka Danaco LEX ułoży
            zapytania, wykona je w bazie i wróci z przepisami i orzecznictwem — każde zdanie
            odpowiedzi ze wskazaniem źródła.
          </p>

          <div style={{ display: "flex", justifyContent: "center", width: "100%", marginTop: "0.5rem" }}>
            <PoleNaStronieGlownej />
          </div>

          <dl
            style={{
              display: "flex",
              flexWrap: "wrap",
              gap: "2.5rem",
              justifyContent: "center",
              margin: "1.5rem 0 0",
            }}
          >
            {[
              ["orzeczeń", STAN_BAZY.orzeczenia],
              ["przepisów", STAN_BAZY.artykuly],
              ["aktów prawnych", STAN_BAZY.akty],
            ].map(([nazwa, n]) => (
              <div key={nazwa as string}>
                <dt
                  style={{
                    fontFamily: "var(--font-display)",
                    fontSize: "2rem",
                    fontWeight: 700,
                    color: "var(--color-brand-gold)",
                  }}
                >
                  {liczba(n as number)}
                </dt>
                <dd
                  style={{
                    margin: 0,
                    fontSize: "0.8125rem",
                    color: "var(--color-text-light-muted)",
                  }}
                >
                  {nazwa as string}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      <section className="kontener" style={{ paddingBlock: "var(--space-section-y)" }}>
        <h2 style={{ fontSize: "2rem", marginBottom: "0.75rem" }}>Jak to działa</h2>
        <p style={{ maxWidth: "62ch", color: "var(--color-text-secondary)", marginBottom: "2.5rem" }}>
          Różnica wobec zwykłej wyszukiwarki jest jedna: pracę wyszukiwawczą wykonuje system,
          nie Ty.
        </p>

        <ol
          style={{
            listStyle: "none",
            margin: 0,
            padding: 0,
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(240px, 1fr))",
            gap: "1.5rem",
          }}
        >
          {KROKI.map((k) => (
            <li key={k.nr} className="karta" style={{ padding: "1.5rem" }}>
              <span
                style={{
                  display: "inline-flex",
                  alignItems: "center",
                  justifyContent: "center",
                  width: "2rem",
                  height: "2rem",
                  borderRadius: "999px",
                  background: "var(--color-bg-brand-subtle)",
                  color: "var(--color-brand-primary)",
                  fontFamily: "var(--font-legal)",
                  fontWeight: 600,
                  marginBottom: "0.875rem",
                }}
              >
                {k.nr}
              </span>
              <h3 style={{ fontSize: "1.125rem", marginBottom: "0.5rem" }}>{k.tytul}</h3>
              <p style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
                {k.tresc}
              </p>
            </li>
          ))}
        </ol>
      </section>

      <section
        style={{
          background: "var(--color-bg-surface-2)",
          paddingBlock: "var(--space-section-y)",
        }}
      >
        <div className="kontener">
          <h2 style={{ fontSize: "2rem", marginBottom: "0.75rem" }}>Co jest w bazie</h2>
          <p style={{ maxWidth: "62ch", color: "var(--color-text-secondary)", marginBottom: "2.5rem" }}>
            Stan na {STAN_BAZY.data}. Liczby pochodzą z pomiaru bazy, nie z materiałów
            marketingowych.
          </p>

          <div
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(260px, 1fr))",
              gap: "1.25rem",
            }}
          >
            {ZBIORY.map((z) => (
              <Link
                key={z.nazwa}
                href={z.href}
                className="karta"
                style={{ padding: "1.375rem", color: "inherit", textDecoration: "none" }}
              >
                <p
                  style={{
                    margin: "0 0 0.25rem",
                    fontFamily: "var(--font-display)",
                    fontSize: "1.75rem",
                    fontWeight: 700,
                    color: "var(--color-brand-primary)",
                  }}
                >
                  {liczba(z.liczba)}
                </p>
                <h3 style={{ fontSize: "1.0625rem", marginBottom: "0.5rem" }}>{z.nazwa}</h3>
                <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
                  {z.opis}
                </p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="kontener" style={{ paddingBlock: "var(--space-section-y)" }}>
        <h2 style={{ fontSize: "2rem", marginBottom: "0.75rem" }}>Nie wiesz, jak to nazwać</h2>
        <p style={{ maxWidth: "62ch", color: "var(--color-text-secondary)", marginBottom: "2.5rem" }}>
          Zacznij od zagadnienia. Każde prowadzi do wyszukiwarki z gotowym pytaniem.
        </p>
        <div
          style={{
            display: "grid",
            gridTemplateColumns: "repeat(auto-fit, minmax(250px, 1fr))",
            gap: "1rem",
          }}
        >
          {ZAGADNIENIA.slice(0, 8).map((z) => (
            <Link
              key={z.slug}
              href={`/zagadnienia/${z.slug}`}
              className="karta"
              style={{ padding: "1.125rem", textDecoration: "none", color: "inherit" }}
            >
              <p
                style={{
                  margin: "0 0 0.25rem",
                  fontSize: "0.6875rem",
                  fontWeight: 700,
                  letterSpacing: "0.07em",
                  textTransform: "uppercase",
                  color: "var(--color-brand-gold-dark)",
                }}
              >
                {z.galaz}
              </p>
              <h3 style={{ fontSize: "1.0625rem", marginBottom: "0.375rem" }}>{z.tytul}</h3>
              <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
                {z.skrot}
              </p>
            </Link>
          ))}
        </div>
        <p style={{ marginTop: "1.5rem" }}>
          <Link href="/zagadnienia" style={{ fontWeight: 600 }}>
            Wszystkie zagadnienia →
          </Link>
        </p>
      </section>

      <section className="kontener" style={{ paddingBlock: "var(--space-section-y)" }}>
        <div
          className="karta"
          style={{
            padding: "2.5rem",
            display: "grid",
            gap: "1rem",
            justifyItems: "start",
            borderLeft: "3px solid var(--color-brand-gold)",
          }}
        >
          <h2 style={{ fontSize: "1.75rem" }}>Czego ten serwis nie robi</h2>
          <p style={{ margin: 0, maxWidth: "68ch", color: "var(--color-text-secondary)" }}>
            Danaco LEX podaje materiał źródłowy i wskazuje, co z niego wynika dla zadanego
            pytania. Nie rozstrzyga sprawy, nie udziela porady prawnej i nie zastępuje
            adwokata ani radcy prawnego. Nie twierdzi też niczego o prawie bez wskazania
            jednostki redakcyjnej albo sygnatury — jeśli baza czegoś nie potwierdza, serwis
            mówi wprost, że nie znalazł.
          </p>
          <Link
            href="/granice"
            style={{ fontWeight: 600, color: "var(--color-brand-primary)" }}
          >
            Granice systemu →
          </Link>
        </div>
      </section>
    </>
  );
}
