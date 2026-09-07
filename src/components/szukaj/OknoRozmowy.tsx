"use client";

import { useCallback, useEffect, useMemo, useReducer, useRef, useState } from "react";
import Dopytanie from "./Dopytanie";
import KartaTrafienia from "./KartaTrafienia";
import Omowienie from "./Omowienie";
import PostepRund from "./PostepRund";
import PrzebiegPrzeszukania from "./PrzebiegPrzeszukania";
import {
  NAZWA_REPOZYTORIUM,
  REPOZYTORIA,
  STAN_POCZATKOWY,
  adresRozmowy,
  kotwicaKarty,
  licznikZbioru,
  reduktor,
  roleKart,
  type Przypis,
  type Ramka,
  type Repozytorium,
  type Tura,
} from "./rozmowa";

/**
 * Okno rozmowy wyszukiwarki analitycznej.
 *
 * Różnica wobec poprzedniego widoku jest jedna, ale zmienia wszystko: wynik
 * nie zastępuje poprzedniego, tylko DOPISUJE się jako kolejna tura. Dzięki temu
 * dopytywanie ma dokąd wrócić, pole kontynuacji ma co kontynuować, a przycisk
 * wstecz przeglądarki ma między czym się cofać.
 */

/* ─────────────────── odbiór strumienia zdarzeń (SSE) ─────────────────── */

/**
 * Rozbiór strumienia. `EventSource` nie obsługuje POST-a ani nagłówków sesji,
 * więc strumień idzie przez `fetch` i jest rozbierany ręcznie. Bufor trzyma
 * niedomkniętą ramkę między porcjami — ramka z pełną treścią orzeczenia bywa
 * większa niż jedna porcja sieciowa i cięcie w połowie zgubiłoby całe trafienie.
 */
async function czytajStrumien(
  odp: Response,
  naRamke: (r: Ramka) => void,
  przerwane: () => boolean,
): Promise<void> {
  const czytnik = odp.body?.getReader();
  if (!czytnik) return;
  const dekoder = new TextDecoder();
  let bufor = "";

  while (!przerwane()) {
    const { done, value } = await czytnik.read();
    if (done) break;
    bufor += dekoder.decode(value, { stream: true });

    let granica = bufor.indexOf("\n\n");
    while (granica !== -1) {
      const blok = bufor.slice(0, granica);
      bufor = bufor.slice(granica + 2);
      granica = bufor.indexOf("\n\n");

      // Puls (`: …`) i pole `retry` nie niosą danych.
      const linie = blok.split("\n").filter((l) => l.startsWith("data:"));
      if (!linie.length) continue;
      const surowe = linie.map((l) => l.slice(5).trim()).join("\n");
      try {
        naRamke(JSON.parse(surowe) as Ramka);
      } catch {
        // Uszkodzona ramka nie może zerwać całego biegu — reszta strumienia
        // niesie prawdziwe trafienia i ma prawo dojść do użytkownika.
      }
    }
  }
}

/* ──────────────────────────────── okno ──────────────────────────────── */

export default function OknoRozmowy({ frazaStartowa = "" }: { frazaStartowa?: string }) {
  const [stan, wyslij] = useReducer(reduktor, STAN_POCZATKOWY);
  const [wpis, ustawWpis] = useState("");
  const [blad, ustawBlad] = useState("");
  const [podswietlona, ustawPodswietlona] = useState<string | null>(null);
  const [otwarte, ustawOtwarte] = useState<Repozytorium | null>(null);
  const zerwij = useRef<(() => void) | null>(null);
  const koniec = useRef<HTMLDivElement | null>(null);

  const tura: Tura | undefined = stan.tury.at(-1);

  /* ── przypis → karta ─────────────────────────────────────────────────
     Kliknięcie „art. 512 Kodeksu cywilnego" przewija do karty przepisu
     i ją podświetla. Kotwica jest liczona z identyfikatora stabilnego,
     więc działa niezależnie od kolejności repozytoriów ustalonej przez model. */
  const przejdzDoKarty = useCallback((identyfikator: string) => {
    const el = document.getElementById(kotwicaKarty(identyfikator));
    if (!el) return false;
    ustawPodswietlona(identyfikator);
    el.scrollIntoView({ behavior: "smooth", block: "center" });
    // Ustawienie ogniska przenosi też czytnik ekranu — bez tego osoba
    // korzystająca z klawiatury zostałaby przy przypisie, a nie przy źródle.
    el.focus({ preventScroll: true });
    return true;
  }, []);

  const naPrzypis = useCallback(
    (p: Przypis) => {
      if (!przejdzDoKarty(p.trafienie)) {
        ustawBlad(`Źródło przypisu [${p.nr}] nie jest widoczne na tej stronie.`);
      }
    },
    [przejdzDoKarty],
  );

  /* ── prowadzenie strumienia ──────────────────────────────────────────── */

  const prowadz = useCallback(async (adres: string, cialo: Record<string, unknown>) => {
    ustawBlad("");
    const stoper = new AbortController();
    zerwij.current = () => stoper.abort();
    try {
      const odp = await fetch(adres, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(cialo),
        signal: stoper.signal,
      });
      if (!odp.ok) {
        const t = await odp.json().catch(() => ({}));
        ustawBlad((t as { blad?: string }).blad || "Wyszukiwarka nie odpowiedziała.");
        wyslij({ rodzaj: "rozlaczono" });
        return;
      }
      await czytajStrumien(odp, (r) => wyslij({ rodzaj: "ramka", ramka: r, teraz_ms: Date.now() }), () => stoper.signal.aborted);
    } catch (e) {
      if (!(e instanceof Error && e.name === "AbortError")) {
        ustawBlad("Połączenie z wyszukiwarką zostało przerwane.");
      }
    } finally {
      wyslij({ rodzaj: "rozlaczono" });
      zerwij.current = null;
    }
  }, []);

  const zacznij = useCallback(
    (fraza: string) => {
      const f = fraza.trim();
      if (!f) return;
      zerwij.current?.();
      wyslij({ rodzaj: "nowa_tura", fraza: f, teraz_ms: Date.now() });
      void prowadz("/api/rozmowa", { fraza: f });
    },
    [prowadz],
  );

  const doprecyzuj = useCallback(
    (fraza: string) => {
      const f = fraza.trim();
      if (!f || !stan.id_sesji) return;
      wyslij({ rodzaj: "nowa_tura", fraza: f, teraz_ms: Date.now() });
      void prowadz("/api/rozmowa/doprecyzuj", { id_sesji: stan.id_sesji, fraza: f });
    },
    [prowadz, stan.id_sesji],
  );

  const odpowiedzNaPytanie = useCallback(
    async (id_pytania: string, o: { wybrana_opcja?: string; tekst?: string; pominieto?: boolean }) => {
      if (!stan.id_sesji) return;
      wyslij({ rodzaj: "odpowiedz_na_pytanie", id_pytania, ...o });
      // Odpowiedź idzie osobnym żądaniem; strumień tury nadal nadaje,
      // więc niczego tu nie otwieramy ani nie zamykamy.
      await fetch("/api/rozmowa/odpowiedz", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id_sesji: stan.id_sesji,
          id_pytania,
          wybrana_opcja: o.wybrana_opcja ?? null,
          tekst: o.tekst ?? null,
          pominieto: o.pominieto ?? false,
        }),
      }).catch(() => {});
    },
    [stan.id_sesji],
  );

  /* ── adres i przycisk wstecz ─────────────────────────────────────────
     pushState, nie replaceState — wada wymieniona wprost w specyfikacji.
     Każda tura i każde otwarte repozytorium to osobny wpis w historii. */
  useEffect(() => {
    if (!tura) return;
    try {
      const adres = adresRozmowy(window.location.href, tura.fraza, otwarte, tura.numer);
      if (adres !== window.location.href) window.history.pushState({ tura: tura.numer }, "", adres);
    } catch {
      // Adres bez parametrów jest niedogodnością, nie awarią.
    }
  }, [tura?.numer, tura?.fraza, otwarte, tura]);

  useEffect(() => {
    const wstecz = () => {
      try {
        const rep = new URL(window.location.href).searchParams.get("rep");
        ustawOtwarte(REPOZYTORIA.includes(rep as Repozytorium) ? (rep as Repozytorium) : null);
      } catch {
        ustawOtwarte(null);
      }
    };
    window.addEventListener("popstate", wstecz);
    return () => window.removeEventListener("popstate", wstecz);
  }, []);

  useEffect(() => {
    if (frazaStartowa.trim()) zacznij(frazaStartowa);
    // Bieg wyłącznie na wejściu z parametru adresu.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => () => zerwij.current?.(), []);

  /* ── komunikat dla czytnika ekranu ──────────────────────────────────── */

  const komunikat = useMemo(() => {
    if (!tura) return "";
    if (tura.blad) return tura.blad.komunikat;
    const pytanie = tura.pytania.find((p) => p.odpowiedz === null);
    if (pytanie) return `Pytanie doprecyzowujące: ${pytanie.ramka.tresc}`;
    if (tura.zakonczono) {
      return `${tura.zakonczono.powod_tekst} Trafień: ${tura.zakonczono.trafien_lacznie}.`;
    }
    const r = tura.rundy.at(-1);
    if (r) return r.opis;
    if (tura.rozbior) return `Rozpoznano ${tura.rozbior.wymiary.length} wątków pytania.`;
    return "Rozpoczynam przeszukanie.";
  }, [tura]);

  return (
    <div style={{ display: "grid", gap: "1.5rem" }}>
      {/* Obszar żywy MUSI być w drzewie od początku — region wstawiony razem
          z treścią bywa przez czytniki ekranu pomijany. */}
      <p className="przeskocz-etykieta" role="status" aria-live="polite" aria-atomic="true">
        {komunikat}
      </p>

      <FormaWejscia
        wartosc={wpis}
        naZmiane={ustawWpis}
        naWyslanie={(f) => {
          ustawWpis("");
          zacznij(f);
        }}
        pracuje={stan.pracuje}
        pierwsza={stan.tury.length === 0}
      />

      {blad && (
        <p role="alert" className="lx-karta" style={{ margin: 0, padding: "0.875rem 1rem", borderColor: "var(--color-error)" }}>
          {blad}
        </p>
      )}

      <div aria-live="polite" style={{ display: "grid", gap: "2.5rem" }}>
        {stan.tury.map((t) => (
          <TuraRozmowy
            key={t.numer}
            tura={t}
            pracuje={stan.pracuje && t.numer === stan.tury.length}
            podswietlona={podswietlona}
            otwarte={otwarte}
            naOtwarte={ustawOtwarte}
            naPrzypis={naPrzypis}
            naOdsylacz={przejdzDoKarty}
            naOdpowiedz={odpowiedzNaPytanie}
          />
        ))}
      </div>

      {tura && !stan.pracuje && (
        <PoleKontynuacji naWyslanie={doprecyzuj} numerNastepnej={stan.tury.length + 1} />
      )}
      <div ref={koniec} />
    </div>
  );
}

/* ───────────────────────────── jedna tura ───────────────────────────── */

function TuraRozmowy({
  tura,
  pracuje,
  podswietlona,
  otwarte,
  naOtwarte,
  naPrzypis,
  naOdsylacz,
  naOdpowiedz,
}: {
  tura: Tura;
  pracuje: boolean;
  podswietlona: string | null;
  otwarte: Repozytorium | null;
  naOtwarte: (r: Repozytorium | null) => void;
  naPrzypis: (p: Przypis) => void;
  naOdsylacz: (identyfikator: string) => void;
  naOdpowiedz: (id_pytania: string, o: { wybrana_opcja?: string; tekst?: string; pominieto?: boolean }) => void;
}) {
  const role = useMemo(() => roleKart(tura.analiza), [tura.analiza]);

  // Kolejność repozytoriów ustala MODEL, nie kod. Dopóki omówienia nie ma,
  // trzymamy kolejność zapowiedzianą w rozbiorze — też decyzję modelu.
  const kolejnosc: Repozytorium[] = tura.analiza?.kolejnosc_repozytoriow?.length
    ? tura.analiza.kolejnosc_repozytoriow
    : tura.rozbior?.zbiory_planowane?.length
      ? ([...tura.rozbior.zbiory_planowane, ...REPOZYTORIA].filter(
          (r, i, a) => a.indexOf(r) === i,
        ) as Repozytorium[])
      : REPOZYTORIA;

  return (
    <section aria-label={`Tura ${tura.numer}: ${tura.fraza}`} style={{ display: "grid", gap: "1.25rem" }}>
      <header style={{ display: "grid", gap: "0.25rem" }}>
        <p
          style={{
            margin: 0,
            fontSize: "0.6875rem",
            fontWeight: 700,
            letterSpacing: "0.07em",
            textTransform: "uppercase",
            color: "var(--color-text-muted)",
          }}
        >
          {tura.numer === 1 ? "Pytanie" : `Doprecyzowanie ${tura.numer - 1}`}
        </p>
        <h2 style={{ margin: 0, fontSize: "1.25rem" }}>{tura.fraza}</h2>
      </header>

      <PostepRund tura={tura} pracuje={pracuje} />

      {tura.pytania.map((p) => (
        <Dopytanie
          key={p.ramka.id_pytania}
          stan={p}
          zablokowane={false}
          naOdpowiedz={(o) => naOdpowiedz(p.ramka.id_pytania, o)}
        />
      ))}

      {tura.analiza && <Omowienie analiza={tura.analiza} naPrzypis={naPrzypis} />}

      {tura.blad && (
        <p
          className="lx-karta"
          style={{
            margin: 0,
            padding: "0.875rem 1rem",
            fontSize: "0.875rem",
            color: "var(--color-text-secondary)",
          }}
        >
          {tura.blad.komunikat}
        </p>
      )}

      <PrzebiegPrzeszukania tura={tura} />

      {/* Cztery rozłączne repozytoria. Puste JEST WIDOCZNE z komunikatem —
          znikające repozytorium czyta się jak brak takiego materiału w bazie. */}
      {kolejnosc.map((rep) => {
        const z = tura.zbiory[rep];
        const otwarty = otwarte === null || otwarte === rep;
        return (
          <section key={rep} aria-labelledby={`rep-${tura.numer}-${rep}`} style={{ display: "grid", gap: "0.75rem" }}>
            <div style={{ display: "flex", alignItems: "baseline", gap: "0.75rem", flexWrap: "wrap" }}>
              <h3 id={`rep-${tura.numer}-${rep}`} style={{ margin: 0, fontSize: "1.125rem" }}>
                {NAZWA_REPOZYTORIUM[rep]}
              </h3>
              <span style={{ fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
                {z.rekordy.length ? licznikZbioru(z) : "brak trafień"}
              </span>
              {z.rekordy.length > 0 && (
                <button
                  type="button"
                  onClick={() => naOtwarte(otwarte === rep ? null : rep)}
                  style={{
                    background: "none",
                    border: "none",
                    padding: 0,
                    font: "inherit",
                    fontSize: "0.8125rem",
                    cursor: "pointer",
                    color: "var(--color-brand-primary)",
                    textDecoration: "underline",
                  }}
                >
                  {otwarte === rep ? "pokaż wszystkie repozytoria" : "tylko to repozytorium"}
                </button>
              )}
            </div>

            {!otwarty ? null : z.rekordy.length === 0 ? (
              <p
                className="lx-karta"
                style={{ margin: 0, padding: "0.875rem 1rem", fontSize: "0.875rem", color: "var(--color-text-muted)" }}
              >
                Brak trafień w tym repozytorium dla wykonanych zapytań. Repozytorium zostaje widoczne,
                żeby było wiadomo, że zostało przeszukane.
              </p>
            ) : (
              <ul className="lista-czysta" style={{ display: "grid", gap: "1rem" }}>
                {z.rekordy.map((r) => (
                  <li key={r.identyfikator_stabilny}>
                    <KartaTrafienia
                      rekord={r}
                      opis={role.get(r.identyfikator_stabilny)}
                      podswietlona={podswietlona === r.identyfikator_stabilny}
                      naOdsylacz={naOdsylacz}
                    />
                  </li>
                ))}
              </ul>
            )}
          </section>
        );
      })}

      {tura.zakonczono && (
        <p
          className="lx-karta"
          style={{
            margin: 0,
            padding: "0.875rem 1rem",
            fontSize: "0.875rem",
            color: "var(--color-text-secondary)",
          }}
        >
          <strong>{tura.zakonczono.powod_tekst}</strong>{" "}
          {tura.zakonczono.rund_wykonanych}{" "}
          {tura.zakonczono.rund_wykonanych === 1 ? "runda" : "rund"}, łącznie{" "}
          {tura.zakonczono.trafien_lacznie.toLocaleString("pl-PL")} trafień w{" "}
          {(tura.zakonczono.czas_calkowity_ms / 1000).toFixed(1).replace(".", ",")} s.
          {tura.pierwsze_trafienie_ms !== null && (
            <> Pierwszy widoczny wynik po {(tura.pierwsze_trafienie_ms / 1000).toFixed(1).replace(".", ",")} s.</>
          )}
        </p>
      )}
    </section>
  );
}

/* ─────────────────────────── pola tekstowe ─────────────────────────── */

function FormaWejscia({
  wartosc,
  naZmiane,
  naWyslanie,
  pracuje,
  pierwsza,
}: {
  wartosc: string;
  naZmiane: (s: string) => void;
  naWyslanie: (s: string) => void;
  pracuje: boolean;
  pierwsza: boolean;
}) {
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (!pracuje) naWyslanie(wartosc);
      }}
      style={{ display: "grid", gap: "0.5rem" }}
    >
      <label htmlFor="rozmowa-wpis" style={{ fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
        {pierwsza ? "Napisz zwykłym zdaniem, czego szukasz" : "Nowe pytanie (zaczyna rozmowę od nowa)"}
      </label>
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
        <textarea
          id="rozmowa-wpis"
          value={wartosc}
          onChange={(e) => naZmiane(e.target.value)}
          onKeyDown={(e) => {
            // Enter wysyła, Shift+Enter łamie wiersz — układ przyjęty w polach
            // rozmowy; bez tego pytanie wielozdaniowe byłoby nie do napisania.
            if (e.key === "Enter" && !e.shiftKey) {
              e.preventDefault();
              if (!pracuje) naWyslanie(wartosc);
            }
          }}
          rows={2}
          maxLength={2000}
          disabled={pracuje}
          placeholder="np. sąsiad zalał mi mieszkanie, kto odpowiada za szkodę"
          style={{
            flex: "1 1 22rem",
            minWidth: 0,
            padding: "0.75rem",
            fontSize: "1rem",
            fontFamily: "var(--font-ui)",
            lineHeight: 1.5,
            resize: "vertical",
            border: "1px solid var(--color-border)",
            borderRadius: "6px",
            background: "var(--color-surface)",
            color: "var(--color-text-primary)",
          }}
        />
        <button
          type="submit"
          disabled={pracuje || !wartosc.trim()}
          className="lx-przycisk"
          style={{ padding: "0.75rem 1.25rem", cursor: pracuje || !wartosc.trim() ? "default" : "pointer" }}
        >
          {pracuje ? "Szukam…" : "Szukaj"}
        </button>
      </div>
    </form>
  );
}

/**
 * Pole kontynuacji.
 *
 * Bez niego cała reszta jest bezużyteczna: dopytywanie nie ma dokąd wrócić,
 * a użytkownik po przeczytaniu wyników nie ma jak zawęzić pytania inaczej niż
 * zaczynając od zera. Kolejna tura ZACHOWUJE kontekst sesji.
 */
function PoleKontynuacji({
  naWyslanie,
  numerNastepnej,
}: {
  naWyslanie: (s: string) => void;
  numerNastepnej: number;
}) {
  const [tekst, ustawTekst] = useState("");
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const t = tekst.trim();
        if (!t) return;
        ustawTekst("");
        naWyslanie(t);
      }}
      className="lx-karta"
      style={{ padding: "1rem 1.25rem", display: "grid", gap: "0.5rem" }}
    >
      <label htmlFor="pole-kontynuacji" style={{ fontSize: "0.9375rem", fontWeight: 600 }}>
        Doprecyzuj — wyszukiwarka pamięta poprzednie pytanie
      </label>
      <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-muted)" }}>
        Tura {numerNastepnej}. Poprzednie wyniki zostają na stronie; nowe dopiszą się poniżej.
      </p>
      <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
        <input
          id="pole-kontynuacji"
          value={tekst}
          onChange={(e) => ustawTekst(e.target.value)}
          maxLength={2000}
          placeholder="np. a co, jeśli od oddania dzieła minęły trzy lata"
          style={{
            flex: "1 1 20rem",
            minWidth: 0,
            padding: "0.625rem 0.75rem",
            fontSize: "0.9375rem",
            fontFamily: "var(--font-ui)",
            border: "1px solid var(--color-border)",
            borderRadius: "6px",
            background: "var(--color-surface)",
            color: "var(--color-text-primary)",
          }}
        />
        <button
          type="submit"
          disabled={!tekst.trim()}
          className="lx-przycisk"
          style={{ padding: "0.625rem 1rem", cursor: tekst.trim() ? "pointer" : "default" }}
        >
          Doprecyzuj
        </button>
      </div>
    </form>
  );
}
