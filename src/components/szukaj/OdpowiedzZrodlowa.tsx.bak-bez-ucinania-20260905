"use client";

import type { WynikSzukania } from "@/lib/silnik";

/**
 * Zasada nadrzędna produktu: zdanie niosące twierdzenie o prawie nie pojawia
 * się bez kotwicy do jednostki redakcyjnej. Filtrowanie jest tu, a nie tylko
 * w promptcie — model może się pomylić, widok nie ma prawa tego przepuścić.
 */
export default function OdpowiedzZrodlowa({
  wynik,
  naKotwice,
}: {
  wynik: WynikSzukania;
  naKotwice: (kotwica: string) => void;
}) {
  const zdania = wynik.odpowiedz || [];
  const zKotwica = zdania.filter((z) => (z.kotwica || "").trim().length > 0);
  const odrzucone = zdania.length - zKotwica.length;

  if (zKotwica.length === 0) {
    return (
      <p style={{ color: "var(--color-text-secondary)" }}>
        Wyszukiwarka nie zwróciła ani jednego zdania powiązanego ze źródłem. Poniżej
        surowy materiał z bazy.
      </p>
    );
  }

  return (
    <div>
      <p
        className="miara-odpowiedz"
        style={{
          fontFamily: "var(--font-display)",
          fontSize: "1.5rem",
          lineHeight: 1.45,
          color: "var(--color-text-primary)",
          margin: 0,
        }}
      >
        {zKotwica.map((z, i) => (
          <span key={i}>
            {z.zdanie}
            <button
              type="button"
              className="kotwica"
              onClick={() => naKotwice(z.kotwica)}
              title={`Źródło: ${z.kotwica}`}
            >
              {z.kotwica}
            </button>{" "}
          </span>
        ))}
      </p>

      {odrzucone > 0 && (
        <p
          style={{
            marginTop: "0.875rem",
            fontSize: "0.8125rem",
            color: "var(--color-text-muted)",
          }}
        >
          Pominięto {odrzucone}{" "}
          {odrzucone === 1 ? "zdanie" : odrzucone < 5 ? "zdania" : "zdań"} bez wskazania
          źródła — serwis nie pokazuje twierdzeń o prawie, których nie da się przypiąć do
          konkretnej jednostki.
        </p>
      )}
    </div>
  );
}
