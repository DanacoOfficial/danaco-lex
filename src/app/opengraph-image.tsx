import { ImageResponse } from "next/og";
import { STAN_BAZY, liczba } from "@/data/baza";
import { tokeny } from "@/data/tokeny";

export const alt = "Danaco LEX — baza polskiego prawa z wyszukiwarką, która szuka za Ciebie";
export const size = { width: 1200, height: 630 };
export const contentType = "image/png";

/**
 * Obraz do udostępnień składany z tokenów marki. Pakiet identyfikacji nie
 * zawiera gotowego kadru 1200×630, a wstawienie tam logotypu przeskalowanego
 * z innego formatu złamałoby pole ochronne znaku.
 */
export default function Obraz() {
  // Satori sklada obraz poza przegladarka i nie rozwiazuje zmiennych CSS,
  // wiec wartosci biora sie tu wprost z wygenerowanego zrodla tokenow.
  const k = tokeny.kolor;
  return new ImageResponse(
    (
      <div
        style={{
          width: "100%",
          height: "100%",
          display: "flex",
          flexDirection: "column",
          justifyContent: "space-between",
          background: k.bgHero,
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
              border: `3px solid ${k.brandGold}`,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              color: k.brandGold,
              fontSize: 30,
              fontWeight: 700,
            }}
          >
            DL
          </div>
          <div style={{ display: "flex", fontSize: 34, color: k.textLight, fontWeight: 700 }}>
            Danaco&nbsp;<span style={{ color: k.brandGold }}>LEX</span>
          </div>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 22 }}>
          <div style={{ display: "flex", fontSize: 78, color: k.textLight, fontWeight: 700, lineHeight: 1.05 }}>
            Nie musisz umieć szukać
          </div>
          <div
            style={{
              display: "flex",
              fontSize: 30,
              color: k.textLightSecondary,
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
            borderTop: `1px solid ${k.borderLight}`,
            paddingTop: 26,
          }}
        >
          {[
            [liczba(STAN_BAZY.orzeczenia), "orzeczeń"],
            [liczba(STAN_BAZY.artykuly), "przepisów"],
            [liczba(STAN_BAZY.akty), "aktów prawnych"],
          ].map(([n, opis]) => (
            <div key={opis} style={{ display: "flex", flexDirection: "column" }}>
              <div style={{ fontSize: 38, color: k.brandGold, fontWeight: 700 }}>{n}</div>
              <div style={{ fontSize: 21, color: k.textLightMuted }}>{opis}</div>
            </div>
          ))}
        </div>
      </div>
    ),
    size,
  );
}
