import type { Zapytanie } from "@/lib/silnik";

/**
 * Jawny ślad tego, czego wyszukiwarka szukała w imieniu użytkownika.
 * To jest sedno produktu: użytkownik nie układa zapytań, ale ma prawo
 * zobaczyć, jakie padły — inaczej nie wie, czego NIE sprawdzono.
 */
export default function SladZapytan({ zapytania }: { zapytania: Zapytanie[] }) {
  if (!zapytania?.length) return null;

  return (
    <details className="lx-karta" style={{ padding: "0.875rem 1rem" }}>
      <summary
        style={{
          cursor: "pointer",
          fontSize: "0.875rem",
          fontWeight: 600,
          color: "var(--color-text-primary)",
        }}
      >
        Wyszukiwarka wykonała {zapytania.length}{" "}
        {zapytania.length === 1 ? "zapytanie" : zapytania.length < 5 ? "zapytania" : "zapytań"}
      </summary>

      <ol style={{ margin: "0.875rem 0 0", paddingLeft: "1.25rem", display: "grid", gap: "0.5rem" }}>
        {zapytania.map((z, i) => (
          <li key={i} style={{ fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
            <code
              style={{
                fontFamily: "var(--font-legal)",
                color: "var(--color-brand-primary)",
              }}
            >
              {z.narzedzie}
            </code>{" "}
            — „{z.fraza}" · {z.trafien}{" "}
            {z.trafien === 1 ? "trafienie" : z.trafien < 5 ? "trafienia" : "trafień"}
          </li>
        ))}
      </ol>
    </details>
  );
}
