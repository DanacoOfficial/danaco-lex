"use client";

import type { Przypis, RamkaAnaliza, SekcjaOrzecznictwo, SekcjaWarunkowa, SekcjaZPrzypisem } from "./rozmowa";

/**
 * Omówienie analityczne z przypisami.
 *
 * Specyfikacja § 3: omówienie NIE MOŻE być jednym akapitem. Każde zdanie ma
 * funkcję i własny przypis, a kliknięcie przypisu przewija do karty i ją
 * podświetla. Funkcja zdania jest widoczna jako etykieta — czytelnik ma wiedzieć,
 * czy czyta ustalenie, czy warunek, bo to zupełnie inna waga.
 *
 * Zastrzeżenie „to nie jest porada prawna" renderuje się TYM SAMYM stopniem
 * pisma co treść omówienia — zmniejszone byłoby chowaniem zastrzeżenia.
 */

const FUNKCJE: Record<string, string> = {
  ustalenie: "ustalenie",
  podstawa: "podstawa prawna",
  warunek: "warunek i wyjątek",
  orzecznictwo: "orzecznictwo",
  luka: "czego nie ma w bazie",
  kierunek: "co zawęzi wynik",
};

function Odsylacze({ przypisy, naPrzypis }: { przypisy: Przypis[]; naPrzypis: (p: Przypis) => void }) {
  return (
    <>
      {przypisy.map((p) => (
        <button
          key={`${p.nr}-${p.trafienie}`}
          type="button"
          className="kotwica"
          onClick={() => naPrzypis(p)}
          title={`Przejdź do źródła: ${p.trafienie}`}
          aria-label={`Przypis ${p.nr} — przejdź do karty źródła ${p.trafienie}`}
          style={{
            font: "inherit",
            fontSize: "0.75em",
            verticalAlign: "super",
            lineHeight: 1,
            marginLeft: "0.15em",
            background: "none",
            border: "none",
            padding: "0 .15em",
            cursor: "pointer",
            color: "var(--color-brand-primary)",
            textDecoration: "underline",
          }}
        >
          [{p.nr}]
        </button>
      ))}
    </>
  );
}

function Zdanie({
  klucz,
  zdanie,
  przypisy,
  liczby,
  naPrzypis,
}: {
  klucz: string;
  zdanie: string;
  przypisy: Przypis[];
  liczby?: { rodzaj: string; wartosc: string; jednostka?: string | null }[];
  naPrzypis: (p: Przypis) => void;
}) {
  return (
    <li style={{ display: "grid", gap: "0.25rem" }}>
      <span
        style={{
          fontSize: "0.6875rem",
          fontWeight: 700,
          letterSpacing: "0.07em",
          textTransform: "uppercase",
          color: "var(--color-text-muted)",
        }}
      >
        {FUNKCJE[klucz] || klucz}
      </span>
      <span style={{ fontSize: "1.0625rem", lineHeight: 1.6, color: "var(--color-text-primary)" }}>
        {zdanie}
        <Odsylacze przypisy={przypisy} naPrzypis={naPrzypis} />
      </span>
      {liczby && liczby.length > 0 && (
        <span style={{ fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
          {liczby
            .map((l) => `${l.rodzaj}: ${l.wartosc}${l.jednostka ? " " + l.jednostka : ""}`)
            .join(" · ")}
        </span>
      )}
    </li>
  );
}

export default function Omowienie({
  analiza,
  naPrzypis,
}: {
  analiza: RamkaAnaliza;
  naPrzypis: (p: Przypis) => void;
}) {
  const s = analiza.sekcje;
  const obowiazkowe: [string, SekcjaZPrzypisem][] = [
    ["ustalenie", s.ustalenie],
    ["podstawa", s.podstawa],
    ["warunek", s.warunek],
  ];
  const o = s.orzecznictwo as SekcjaOrzecznictwo;
  const warunkowe: [string, SekcjaWarunkowa][] = [
    ["luka", s.luka],
    ["kierunek", s.kierunek],
  ];

  return (
    <section aria-label="Omówienie" style={{ display: "grid", gap: "1rem" }}>
      {analiza.wariantowe && (
        <p
          className="lx-karta"
          style={{
            margin: 0,
            padding: "0.625rem 0.875rem",
            fontSize: "0.875rem",
            color: "var(--color-text-secondary)",
            borderColor: "var(--color-brand-gold)",
          }}
        >
          <strong>Wyszukiwanie wariantowe.</strong> Pytanie doprecyzowujące zostało pominięte,
          więc wyniki obejmują wszystkie warianty naraz i nie są zawężone do jednego.
        </p>
      )}

      {analiza.budzet_niepelny && (
        <p
          className="lx-karta"
          style={{
            margin: 0,
            padding: "0.625rem 0.875rem",
            fontSize: "0.875rem",
            color: "var(--color-text-secondary)",
          }}
        >
          Budżet nie objął całego materiału — omówienie powstało na części zbioru.
          Karty poniżej są kompletne.
        </p>
      )}

      <ol className="lista-czysta" style={{ display: "grid", gap: "0.875rem" }}>
        {obowiazkowe.map(([k, z]) => (
          <Zdanie
            key={k}
            klucz={k}
            zdanie={z.zdanie}
            przypisy={z.przypisy}
            liczby={z.wartosci_liczbowe}
            naPrzypis={naPrzypis}
          />
        ))}

        <Zdanie
          klucz="orzecznictwo"
          zdanie={o.zdanie}
          przypisy={o.przypisy}
          liczby={o.wartosci_liczbowe}
          naPrzypis={naPrzypis}
        />

        {/* Rozbieżność nazwana wprost, nigdy uśredniona. Stanowiska stoją
            obok siebie, każde z własnymi przypisami — czytelnik widzi spór,
            a nie wypadkową, której żaden sąd nie orzekł. */}
        {o.stanowisko === "rozbiezne" && (o.stanowiska?.length || 0) >= 2 && (
          <li style={{ display: "grid", gap: "0.5rem" }}>
            <span
              style={{
                fontSize: "0.6875rem",
                fontWeight: 700,
                letterSpacing: "0.07em",
                textTransform: "uppercase",
                color: "var(--color-error)",
              }}
            >
              orzecznictwo rozbieżne — {o.stanowiska?.length} stanowiska
            </span>
            <ul className="lista-czysta" style={{ display: "grid", gap: "0.5rem" }}>
              {(o.stanowiska || []).map((st, i) => (
                <li
                  key={i}
                  style={{
                    padding: "0.625rem 0.875rem",
                    border: "1px solid var(--color-border)",
                    borderLeftWidth: "3px",
                    borderLeftColor: i === 0 ? "var(--color-brand-gold)" : "var(--color-error)",
                    borderRadius: "4px",
                    fontSize: "0.9375rem",
                    color: "var(--color-text-secondary)",
                  }}
                >
                  <strong style={{ color: "var(--color-text-primary)" }}>
                    {i === 0 ? "Stanowisko dominujące: " : "Stanowisko odmienne: "}
                  </strong>
                  {st.opis}
                  <Odsylacze przypisy={st.przypisy} naPrzypis={naPrzypis} />
                </li>
              ))}
            </ul>
          </li>
        )}

        {warunkowe
          .filter(([, z]) => z.obecna && z.zdanie !== "brak")
          .map(([k, z]) => (
            <Zdanie key={k} klucz={k} zdanie={z.zdanie} przypisy={z.przypisy || []} naPrzypis={naPrzypis} />
          ))}
      </ol>

      {/* Ten sam stopień pisma co treść — wymaganie specyfikacji § 3. */}
      <p style={{ margin: 0, fontSize: "1.0625rem", lineHeight: 1.6, color: "var(--color-text-secondary)" }}>
        {analiza.zastrzezenie}
      </p>

      {analiza.walidacja.u2 === "nieudana" && (
        <p role="alert" style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-error)" }}>
          Omówienie nie przeszło kontroli źródeł i nie jest wiążące. Czytaj karty poniżej.
        </p>
      )}
    </section>
  );
}
