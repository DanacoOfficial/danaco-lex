"use client";

import { NAZWA_ROLI, kotwicaKarty, type OpisRoli, type Rekord } from "./rozmowa";

/**
 * Karta trafienia — poziom 1.
 *
 * Zasada specyfikacji § 5: karta zawiera KOMPLETNĄ jednostkę swojego typu.
 * Bez limitu znaków, bez zwijania, bez kliknięcia. W tym pliku nie ma progu
 * 1400, nie ma warunku 6000 i nie ma etykiety z liczbą znaków — te trzy rzeczy
 * kazano usunąć wprost i nie wolno ich tu wprowadzić z powrotem.
 *
 * Nad kartą stoi jej rola w wywodzie i jedno zdanie, dlaczego została wybrana.
 * Zdanie NIE jest pisane przez widok — to zdanie omówienia, które kartę cytuje.
 */

function Metka({ tekst, ton = "zwykly" }: { tekst: string; ton?: "zwykly" | "sprzeczny" }) {
  return (
    <span
      style={{
        fontFamily: "var(--font-legal)",
        fontSize: "0.6875rem",
        textTransform: "uppercase",
        letterSpacing: "0.06em",
        padding: "0.125rem 0.5rem",
        borderRadius: "999px",
        border: "1px solid",
        borderColor: ton === "sprzeczny" ? "var(--color-error)" : "var(--color-border)",
        color: ton === "sprzeczny" ? "var(--color-error)" : "var(--color-text-muted)",
        whiteSpace: "nowrap",
      }}
    >
      {tekst}
    </span>
  );
}

export type Fragment = { nr: number; od: number; do: number; tekst: string; dobrany?: string };

/** Fragmenty dobrane pod kątem zapytania — § 8 specyfikacji, nie początek pliku. */
function fragmentyKarty(r: Rekord): Fragment[] {
  const f = r.fragmenty;
  return Array.isArray(f) ? (f as Fragment[]).filter((x) => x && typeof x.tekst === "string") : [];
}

function tekstKarty(r: Rekord): { tresc: string; oznaczenie: string | null } {
  const tresc = typeof r.tresc_pelna === "string" ? r.tresc_pelna : "";
  if (!tresc.trim()) {
    // Długie orzeczenia przychodzą nie jako całość, tylko jako fragmenty
    // dobrane pod zapytanie. Wtedy treść karty jest w `fragmenty[]`
    // i renderuje ją osobny blok — tutaj zostaje samo oznaczenie.
    if (fragmentyKarty(r).length) return { tresc: "", oznaczenie: null };
    // `brak_tresci_w_bazie` bywa ustawione mimo niezerowego `tekst_znakow`
    // (pomiar 05.09.2026). Rozstrzyga liczba znaków dokumentu, bo ona mówi,
    // czy baza treść ma — inaczej okno zgłaszałoby brak danych tam,
    // gdzie w bazie stoi trzydzieści tysięcy znaków uzasadnienia.
    const wBazie = Number(r.tekst_znakow ?? r.znakow_calosci ?? 0);
    return {
      tresc: "",
      oznaczenie:
        wBazie > 0
          ? `usługa nie przekazała treści; w bazie jest ${wBazie.toLocaleString("pl-PL")} znaków tego dokumentu`
          : "baza nie ma treści tego rekordu — to brak danych, nie skrót",
    };
  }

  // Narzędzie mówi wprost, czy oddało całość. Karta nie zgaduje i nie milczy:
  // niepełna treść jest OZNACZONA liczbowo, żeby czytelnik wiedział, ile
  // dokumentu widzi. Milczące ucięcie to wada, którą pomiar E8 wykrył
  // w silniku (58 % treści na stronie, zero wielokropków).
  const calosc = r.calosc !== false;
  const wszystkich = Number(r.znakow_calosci ?? 0);
  const oddanych = Number(r.znakow_przekazanych ?? tresc.length);

  // Sentencja MUSI być oznaczona jako sentencja (specyfikacja § 5) —
  // czytelnik nie może wziąć opisu sprawy za tezę, którą sąd postawił.
  const zrodlo = typeof r.teza_zrodlo === "string" ? r.teza_zrodlo : null;
  const opisZrodla =
    zrodlo === "sentencja" || zrodlo === "tekst"
      ? "sentencja — orzeczenie nie ma wyodrębnionej tezy"
      : zrodlo === "autoteza"
        ? "teza opracowana automatycznie, oznaczona w bazie"
        : null;

  if (!calosc && wszystkich > oddanych) {
    const brak = `pokazano ${oddanych.toLocaleString("pl-PL")} z ${wszystkich.toLocaleString("pl-PL")} znaków dokumentu`;
    return { tresc, oznaczenie: opisZrodla ? `${opisZrodla} · ${brak}` : brak };
  }
  return { tresc, oznaczenie: opisZrodla };
}

function naglowekKarty(r: Rekord): { etykieta: string; tytul: string; podtytul: string } {
  switch (r.repozytorium) {
    case "przepisy":
      return {
        etykieta: "Przepis",
        tytul: String(r.cytat || `${r.oznaczenie || r.numer} ${r.akt || r.akt_skrot}`),
        podtytul: String(r.tytul || r.akt || ""),
      };
    case "orzecznictwo":
      return {
        etykieta: String(r.rodzaj || "Orzeczenie"),
        tytul: String(r.sygnatura || ""),
        podtytul: [r.sad, r.data_wyroku].filter(Boolean).join(" · "),
      };
    case "komentarze":
      return {
        etykieta: "Komentarz",
        tytul: String(r.cytat || `${r.kodeks} art. ${r.numer_artykulu}`),
        podtytul: [r.autor, r.wydawnictwo, r.rok].filter(Boolean).join(" · ") || "metryka wydawnicza niepełna",
      };
    default:
      return {
        etykieta: "Linia orzecznicza",
        tytul: String(r.tytul || ""),
        podtytul: String(r.autor || ""),
      };
  }
}

export default function KartaTrafienia({
  rekord,
  opis,
  podswietlona,
  naOdsylacz,
}: {
  rekord: Rekord;
  opis: OpisRoli | undefined;
  podswietlona: boolean;
  naOdsylacz: (identyfikator: string) => void;
}) {
  const { tresc, oznaczenie } = tekstKarty(rekord);
  const { etykieta, tytul, podtytul } = naglowekKarty(rekord);
  const sprzeczna = opis?.rola === "stanowisko_odmienne";

  return (
    <article
      id={kotwicaKarty(rekord.identyfikator_stabilny)}
      tabIndex={-1}
      className="lx-karta"
      data-rola={opis?.rola || "bez_roli"}
      style={{
        padding: "1.125rem 1.25rem",
        // Sprzeczność musi być widoczna z odległości metra, nie po przeczytaniu
        // dwóch akapitów — stąd inna ramka, nie inny odcień tekstu.
        borderStyle: sprzeczna ? "dashed" : "solid",
        borderWidth: sprzeczna ? "2px" : undefined,
        borderColor: sprzeczna
          ? "var(--color-error)"
          : podswietlona
            ? "var(--color-brand-gold)"
            : undefined,
        boxShadow: podswietlona ? "0 0 0 3px var(--color-brand-gold-slaby, rgba(180,140,60,.28))" : undefined,
        transition: "box-shadow .2s ease, border-color .2s ease",
        scrollMarginTop: "5rem",
      }}
    >
      {opis && (
        <div style={{ display: "grid", gap: "0.375rem", marginBottom: "0.75rem" }}>
          <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap", alignItems: "center" }}>
            <Metka tekst={NAZWA_ROLI[opis.rola]} ton={sprzeczna ? "sprzeczny" : "zwykly"} />
            {opis.numery.map((nr) => (
              <span
                key={nr}
                style={{ fontSize: "0.75rem", color: "var(--color-text-muted)" }}
              >
                przypis [{nr}]
              </span>
            ))}
          </div>
          <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
            {opis.dlaczego}
          </p>
          {opis.przeciwna && (
            <p style={{ margin: 0, fontSize: "0.8125rem" }}>
              <button
                type="button"
                onClick={() => naOdsylacz(opis.przeciwna as string)}
                style={{
                  background: "none",
                  border: "none",
                  padding: 0,
                  cursor: "pointer",
                  color: "var(--color-error)",
                  textDecoration: "underline",
                  font: "inherit",
                }}
              >
                {sprzeczna ? "przejdź do stanowiska przeciwnego" : "przejdź do stanowiska odmiennego"}
              </button>
            </p>
          )}
        </div>
      )}

      <div style={{ display: "flex", alignItems: "baseline", gap: "0.625rem", flexWrap: "wrap" }}>
        <Metka tekst={etykieta} />
        <h3
          style={{
            fontFamily: "var(--font-legal)",
            fontSize: "0.9375rem",
            fontWeight: 600,
            color: "var(--color-brand-primary)",
            margin: 0,
          }}
        >
          {tytul}
        </h3>
      </div>

      {podtytul && (
        <p style={{ margin: "0.375rem 0 0", fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
          {podtytul}
        </p>
      )}

      {oznaczenie && (
        <p
          style={{
            margin: "0.5rem 0 0",
            fontSize: "0.8125rem",
            fontStyle: "italic",
            color: "var(--color-text-muted)",
          }}
        >
          {oznaczenie}
        </p>
      )}

      {tresc && (
        <blockquote
          className={rekord.repozytorium === "przepisy" ? "tekst-aktu miara-akt" : "miara-akt"}
          style={{
            margin: "0.875rem 0 0",
            paddingLeft: "0.875rem",
            borderLeft: "2px solid var(--color-brand-gold)",
            fontSize: "0.9375rem",
            lineHeight: 1.65,
            color: "var(--color-text-secondary)",
            whiteSpace: "pre-line",
          }}
        >
          {tresc}
        </blockquote>
      )}

      {/* Fragmenty dobrane pod zapytanie. Każdy z pozycją w dokumencie, bo bez
          niej czytelnik nie wie, czy czyta sentencję, czy koniec uzasadnienia.
          Fragmenty NIE są sklejane w jeden akapit — sklejenie sugerowałoby
          ciągłość tekstu, której między nimi nie ma. */}
      {fragmentyKarty(rekord).length > 0 && (
        <div style={{ marginTop: "0.875rem", display: "grid", gap: "0.75rem" }}>
          <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
            Dokument ma{" "}
            {Number(rekord.tekst_znakow ?? 0).toLocaleString("pl-PL")} znaków. Poniżej fragmenty
            dobrane pod Twoje pytanie, z miejscem w dokumencie — pełny tekst otwiera się
            w dokumencie orzeczenia.
          </p>
          {fragmentyKarty(rekord).map((f) => (
            <div key={`${f.nr}-${f.od}`}>
              <p style={{ margin: "0 0 0.25rem", fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
                fragment {f.nr} · znaki {f.od.toLocaleString("pl-PL")}–{f.do.toLocaleString("pl-PL")}
              </p>
              <blockquote
                className="miara-akt"
                style={{
                  margin: 0,
                  paddingLeft: "0.875rem",
                  borderLeft: "2px solid var(--color-border)",
                  fontSize: "0.9375rem",
                  lineHeight: 1.65,
                  color: "var(--color-text-secondary)",
                  whiteSpace: "pre-line",
                }}
              >
                {f.tekst}
              </blockquote>
            </div>
          ))}
        </div>
      )}

      {typeof rekord.przypis === "string" && rekord.przypis && (
        <p style={{ margin: "0.75rem 0 0", fontSize: "0.75rem", color: "var(--color-text-muted)" }}>
          {rekord.przypis}
        </p>
      )}
    </article>
  );
}
