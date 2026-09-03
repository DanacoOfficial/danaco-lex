import { ImageResponse } from "next/og";
import { STAN_BAZY, liczba } from "@/data/baza";

export const alt = "Danaco LEX — baza polskiego prawa z wyszukiwarką, która szuka za Ciebie";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/**
 * Obraz do udostępnień składany z tokenów marki. Pakiet identyfikacji nie
 * zawiera gotowego kadru 1200×630, a wstawienie tam logotypu przeskalowanego
 * z innego formatu złamałoby pole ochronne znaku.
 */
export default function Obraz() {
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: "#0C1F14",
          padding: "72px 80px",
          fontFamily: "sans-serif",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 20 }}>
          <div
            style={{
              width: 64,
              height: 64,
              borderRadius: 14,
              border: "3px solid #AE8A38",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: "#AE8A38",
              fontSize: 30,
              fontWeight: 700,
            }}
          >
            DL
          </div>
          <div style={{ display: "flex", fontSize: 34, color: "#F3F1EB", fontWeight: 700 }}>
            Danaco&nbsp;<span style={{ color: "#AE8A38" }}>LEX</span>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          <div style={{ display: "flex", fontSize: 78, color: "#F3F1EB", fontWeight: 700, lineHeight: 1.05 }}>
            Nie musisz umieć szukać
          </div>
          <div
            style={{
              display: "flex",
              fontSize: 30,
              color: "rgba(243,241,235,0.82)",
              maxWidth: 900,
              lineHeight: 1.4,
            }}
          >
            Opisujesz zwykłym zdaniem, czego szukasz. Wyszukiwarka układa zapytania
            i wykonuje je w bazie za Ciebie.
          </div>
        </div>

        <div
          style={{
            display: "flex",
            gap: 56,
            borderTop: "1px solid rgba(243,241,235,0.16)",
            paddingTop: 26,
          }}
        >
          {[
            [liczba(STAN_BAZY.orzeczenia), "orzeczeń"],
            [liczba(STAN_BAZY.artykuly), "przepisów"],
            [liczba(STAN_BAZY.akty), "aktów prawnych"],
          ].map(([n, opis]) => (
            <div key={opis} style={{ display: "flex", flexDirection: "column" }}>
              <div style={{ fontSize: 38, color: "#AE8A38", fontWeight: 700 }}>{n}</div>
              <div style={{ fontSize: 21, color: "rgba(243,241,235,0.55)" }}>{opis}</div>
            </div>
          ))}
        </div>
      </div>
    ),
    size,
  );
}
