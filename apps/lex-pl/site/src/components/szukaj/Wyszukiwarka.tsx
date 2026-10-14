"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import type { WynikSzukania } from "@/lib/silnik";
import PoleZapytania from "./PoleZapytania";
import BanerModelu from "./BanerModelu";
import DopytanieZakresu, { zbytOgolne } from "./DopytanieZakresu";
import PokrycieZrodlami from "./PokrycieZrodlami";
import SladZapytan from "./SladZapytan";
import { KartaPrzepisu, KartaOrzeczenia } from "./KartaZrodla";

// Bieg trwa od minuty do trzech. Etapy muszą pokryć całe oczekiwanie, bo
// komunikat, który przestaje się zmieniać, czyta się jak zawieszenie usługi.
const ETAPY = [
  "Czytam pytanie i dobieram frazy…",
  "Przeszukuję przepisy…",
  "Przeszukuję orzecznictwo…",
  "Pobieram brzmienie przepisów…",
  "Sprawdzam komentarze i linie orzecznicze…",
  "Przeglądam znalezione uzasadnienia…",
  "Odrzucam trafienia, które nie pasują do pytania…",
  "Składam odpowiedź ze wskazaniem źródeł…",
  "Domykam wynik — to już ostatni krok…",
];

function dzisiaj(): string {
  return new Date().toISOString().slice(0, 10);
}

export default function Wyszukiwarka({
  pytanieStartowe = "",
  wynikStartowy = null,
}: {
  pytanieStartowe?: string;
  /** Wynik zapisany w historii — powrót do wątku bez nowego biegu i bez kredytu. */
  wynikStartowy?: WynikSzukania | null;
}) {
  const [wpis, ustawWpis] = useState(pytanieStartowe);
  const [zakres, ustawZakres] = useState("wszystko");
  const [pracuje, ustawPracuje] = useState(false);
  const [wynik, ustawWynik] = useState<WynikSzukania | null>(wynikStartowy);
  const [pytanieWyniku, ustawPytanieWyniku] = useState(wynikStartowy ? pytanieStartowe : "");
  // Prawda o czekaniu: liczba biegów w toku z /api/stan, odświeżana w trakcie pracy.
  const [wToku, ustawWToku] = useState<number | null>(null);
  const [kredyty, ustawKredyty] = useState<{ przydzial: number; zuzyto: number } | null>(null);
  const [blad, ustawBlad] = useState("");
  const [etap, ustawEtap] = useState(0);
  const [wskazana, ustawWskazana] = useState("");
  // Opis zbyt ogólny zatrzymuje się tutaj, zanim pójdzie do bazy (§ 5.4.2).
  // Stan startowy obejmuje też wejście z adresu, żeby pytanie z odsyłacza
  // nie omijało dopytania; dzięki temu karta stoi już w pierwszym renderze.
  const [doPrecyzowania, ustawDoPrecyzowania] = useState(
    pytanieStartowe.trim() && !wynikStartowy && zbytOgolne(pytanieStartowe.trim()) ? pytanieStartowe.trim() : "",
  );
  // Ścieżka wyszukiwania w tej sesji. Kolejny krok dostaje streszczenie
  // poprzedniego, żeby model nie zaczynał od zera — bez tego „Co dalej"
  // gubi wątek i potrafi wrócić do punktu wyjścia.
  const [sciezka, ustawSciezke] = useState<{ pytanie: string; kotwice: string[] }[]>(
    wynikStartowy
      ? [{ pytanie: pytanieStartowe, kotwice: (wynikStartowy.odpowiedz || []).map((z) => z.kotwica).filter((k) => (k || "").trim().length > 0).slice(0, 6) }]
      : [],
  );
  const dataOdniesienia = useRef(dzisiaj());

  // Widok stanu pracy: wyszukiwanie trwa kilkadziesiąt sekund, bo model
  // realnie wykonuje kilka zapytań w bazie. Milczący spinner przez minutę
  // czyta się jak awaria — dlatego etapy lecą po kolei.
  useEffect(() => {
    if (!pracuje) return;
    ustawEtap(0);
    const zegar = setInterval(() => {
      ustawEtap((e) => (e + 1 < ETAPY.length ? e + 1 : e));
    }, 20_000);
    return () => clearInterval(zegar);
  }, [pracuje]);

  useEffect(() => {
    if (!pracuje) { ustawWToku(null); return; }
    let zywy = true;
    const odczyt = () =>
      fetch("/api/stan", { cache: "no-store" })
        .then((o) => (o.ok ? o.json() : null))
        .then((d) => { if (zywy && d?.szczegoly) ustawWToku(Number(d.szczegoly.w_toku) || 0); })
        .catch(() => {});
    odczyt();
    const zegar = setInterval(odczyt, 10_000);
    return () => { zywy = false; clearInterval(zegar); };
  }, [pracuje]);

  const wykonaj = useCallback(
    async (pytanie: string, wybranyZakres: string, kontekst?: string) => {
      ustawPracuje(true);
      ustawBlad("");
      ustawWynik(null);
      ustawPytanieWyniku(pytanie);
      try {
        const odp = await fetch("/api/szukaj", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ pytanie, zakres: wybranyZakres, kontekst }),
        });
        const tresc = await odp.json();
        if (!odp.ok) {
          ustawBlad(tresc.blad || "Wyszukiwanie się nie powiodło.");
        } else {
          const nowy = tresc.wynik as WynikSzukania;
          ustawWynik(nowy);
          if (tresc.kredyty) ustawKredyty(tresc.kredyty);
          // Zapytanie trafia do adresu, żeby wynik dało się odesłać i wrócić
          // do niego z historii przeglądarki. Bez tego każde odświeżenie
          // kasowało kilkuminutową pracę.
          try {
            const adres = new URL(window.location.href);
            adres.searchParams.set("q", pytanie);
            window.history.replaceState(null, "", adres.toString());
          } catch {
            // Adres bez parametru jest niedogodnością, nie awarią.
          }
          ustawSciezke((s) => [
            ...s,
            {
              pytanie,
              kotwice: (nowy.odpowiedz || [])
                .map((z) => z.kotwica)
                .filter((k) => (k || "").trim().length > 0)
                .slice(0, 6),
            },
          ]);
        }
      } catch {
        ustawBlad("Nie udało się połączyć z wyszukiwarką. Spróbuj ponownie.");
      } finally {
        ustawPracuje(false);
      }
    },
    [],
  );

  useEffect(() => {
    const start = pytanieStartowe.trim();
    if (start && !wynikStartowy && !zbytOgolne(start)) void wykonaj(start, "wszystko");
    // Bieg wyłącznie na wejściu z parametru adresu.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const akty = Array.from(
    new Set((wynik?.przepisy || []).map((p) => p.akt).filter(Boolean)),
  );

  // Komunikat dla czytnika ekranu. Obszar żywy MUSI istnieć w drzewie od
  // początku — region wstawiony dopiero razem z wynikami bywa pomijany.
  const komunikat = pracuje
    ? ETAPY[etap]
    : blad
      ? blad
      : wynik
        ? `Gotowe. Przepisów: ${(wynik.przepisy || []).length}, orzeczeń: ${(wynik.orzeczenia || []).length}.`
        : "";

  return (
    <div className="lx-pojemnik" style={{ paddingBlock: "2rem 4rem" }}>
      <p className="przeskocz-etykieta" role="status" aria-live="polite" aria-atomic="true">
        {komunikat}
      </p>
      {/* Każda strona musi mieć nagłówek pierwszego stopnia — czytnik ekranu
          zaczyna od niego, a bez niego widok wyszukiwarki był bezimienny. */}
      <p className="sekcja__nad" style={{ marginBottom: ".5rem" }}>Wyszukiwarka</p>
      <h1 className="lx-naglowek" style={{ marginBottom: ".625rem" }}>
        Napisz, czego szukasz — resztę zrobi baza
      </h1>
      <p className="lx-tresc" style={{ margin: "0 0 1.75rem", maxWidth: "62ch" }}>
        Zwykłe zdanie wystarczy. Wyszukiwarka ułoży zapytania, wykona je w bazie
        i pokaże jakie — każda odpowiedź ze wskazaniem źródła.
      </p>

      <div style={{ marginBottom: "2rem" }}>
        <PoleZapytania
          wartosc={wpis}
          naZmiane={ustawWpis}
          naWyslanie={(pytanie, wybranyZakres) => {
            // Wpis z klawiatury zaczyna nowy wątek; ścieżka poprzedniego
            // wyszukiwania nie ma wtedy związku z pytaniem.
            ustawSciezke([]);
            if (zbytOgolne(pytanie)) {
              ustawZakres(wybranyZakres);
              ustawDoPrecyzowania(pytanie);
              return;
            }
            void wykonaj(pytanie, wybranyZakres);
          }}
          zakres={zakres}
          naZmianeZakresu={ustawZakres}
          pracuje={pracuje}
          dataOdniesienia={dataOdniesienia.current}
          autoFocus
        />
      </div>

      {doPrecyzowania && !pracuje && (
        <DopytanieZakresu
          pytanie={doPrecyzowania}
          naOdpowiedz={(doprecyzowanie) => {
            const pelne = `${doPrecyzowania} — ${doprecyzowanie}`;
            ustawWpis(pelne);
            ustawDoPrecyzowania("");
            void wykonaj(pelne, zakres);
          }}
          naPominiecie={() => {
            const pytanie = doPrecyzowania;
            ustawDoPrecyzowania("");
            void wykonaj(pytanie, zakres);
          }}
        />
      )}

      {pracuje && (
        <div className="lx-karta" style={{ padding: "2rem", textAlign: "center" }}>
          <p
            aria-live="polite"
            style={{ margin: 0, fontSize: "1rem", color: "var(--color-text-primary)" }}
          >
            {ETAPY[etap]}
          </p>
          <p
            style={{
              margin: "0.625rem 0 0",
              fontSize: "0.875rem",
              color: "var(--color-text-muted)",
            }}
          >
            Wyszukiwarka układa i wykonuje zapytania za Ciebie. Zwykle trwa to od
            minuty do trzech minut — baza liczy ponad trzy miliony orzeczeń.
            {wToku !== null && wToku > 1
              ? ` W tej chwili wyszukiwarka prowadzi ${wToku} wyszukiwania naraz, więc może potrwać dłużej.`
              : ""}
          </p>
        </div>
      )}

      {blad && !pracuje && (
        <div
          role="alert"
          className="lx-karta"
          style={{
            padding: "1.25rem 1.5rem",
            borderColor: "var(--color-error)",
            background: "var(--color-error-bg)",
          }}
        >
          <p style={{ margin: 0, color: "var(--color-text-primary)" }}>{blad}</p>
        </div>
      )}

      {wynik && !pracuje && (
        <div className="lx-powloka" style={{ marginBottom: "1rem" }}>
          <div className="lx-pasek">
            <span className="lx-pasek__znak">
              <span className="lx-pasek__znak-a">Danaco</span>{" "}
              <span className="lx-pasek__znak-b">LEX</span>
            </span>
            <span className="lx-omniboks">{pytanieWyniku}</span>
            <span className="lx-zeton-daty">stan na {dataOdniesienia.current}</span>
            {kredyty && (
              <span className="lx-zeton-daty">
                pytania {Math.max(0, kredyty.przydzial - kredyty.zuzyto)} z {kredyty.przydzial}
              </span>
            )}
          </div>
          <div className="uklad-szukania" style={{ padding: "1.5rem" }}>
          <aside className="kolumna-lewa" style={{ display: "grid", gap: "1rem" }}>
            {sciezka.length > 1 && (
              <div className="lx-karta" style={{ padding: "1rem", display: "grid", gap: "0.625rem" }}>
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
                  Ścieżka wyszukiwania
                </p>
                <ol style={{ margin: 0, paddingLeft: "1.125rem", display: "grid", gap: "0.4375rem" }}>
                  {sciezka.map((k, i) => (
                    <li
                      key={i}
                      style={{
                        fontSize: "0.8125rem",
                        color:
                          i === sciezka.length - 1
                            ? "var(--color-text-primary)"
                            : "var(--color-text-muted)",
                      }}
                    >
                      {k.pytanie.length > 58 ? k.pytanie.slice(0, 58) + "…" : k.pytanie}
                    </li>
                  ))}
                </ol>
              </div>
            )}

            <div className="lx-karta" style={{ padding: "1rem", display: "grid", gap: "0.75rem" }}>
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
                Akty w odpowiedzi
              </p>
              {akty.length ? (
                <ul style={{ listStyle: "none", margin: 0, padding: 0, display: "grid", gap: "0.5rem" }}>
                  {akty.map((a) => (
                    <li key={a} style={{ fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
                      {a}
                    </li>
                  ))}
                </ul>
              ) : (
                <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-text-muted)" }}>
                  Brak przepisów w tej odpowiedzi.
                </p>
              )}
            </div>
          </aside>

          <div style={{ display: "grid", gap: "1.5rem", minWidth: 0 }}>
            <p
              style={{
                margin: 0,
                fontSize: "0.875rem",
                color: "var(--color-text-muted)",
              }}
            >
              Zapytanie: <span style={{ color: "var(--color-text-primary)" }}>{pytanieWyniku}</span>
            </p>

            <BanerModelu
              wynik={wynik}
              naKotwice={ustawWskazana}
              naPytanie={(pytanie) => {
                ustawWpis(pytanie);
                void wykonaj(
                  pytanie,
                  zakres,
                  `Poprzednie pytanie: ${pytanieWyniku}\nŹródła, które już podano: ${
                    (wynik.odpowiedz || []).map((z) => z.kotwica).filter(Boolean).join(", ") || "brak"
                  }\nNie powtarzaj tego samego materiału — pogłęb wątek.`,
                );
                window.scrollTo({ top: 0, behavior: "smooth" });
              }}
            />

            <SladZapytan zapytania={wynik.zapytania || []} />

            {(wynik.przepisy || []).length > 0 && (
              <section style={{ display: "grid", gap: "1rem" }}>
                <h2 style={{ fontSize: "1.25rem" }}>Przepisy</h2>
                <ul className="lista-czysta" style={{ display: "grid", gap: "1rem" }}>
                  {wynik.przepisy.map((p, i) => (
                    <li key={i}>
                      <KartaPrzepisu przepis={p} id={`zrodlo-${i}`} />
                    </li>
                  ))}
                </ul>
              </section>
            )}

            {(wynik.orzeczenia || []).length > 0 && (
              <section style={{ display: "grid", gap: "1rem" }}>
                <h2 style={{ fontSize: "1.25rem" }}>Orzecznictwo</h2>
                <ul className="lista-czysta" style={{ display: "grid", gap: "1rem" }}>
                  {wynik.orzeczenia.map((o, i) => (
                    <li key={i}>
                      <KartaOrzeczenia orzeczenie={o} id={`orzeczenie-${i}`} />
                    </li>
                  ))}
                </ul>
              </section>
            )}

          </div>

          <aside className="kolumna-prawa" style={{ display: "grid", gap: "1rem" }}>
            <PokrycieZrodlami wynik={wynik} />

            {wskazana && (
              <div className="lx-karta" style={{ padding: "0.875rem 1rem" }}>
                <p
                  style={{
                    margin: "0 0 0.375rem",
                    fontSize: "0.6875rem",
                    fontWeight: 700,
                    letterSpacing: "0.07em",
                    textTransform: "uppercase",
                    color: "var(--color-text-muted)",
                  }}
                >
                  Cytowana jednostka
                </p>
                <p
                  style={{
                    margin: 0,
                    fontFamily: "var(--font-legal)",
                    fontSize: "0.875rem",
                    color: "var(--color-brand-primary)",
                  }}
                >
                  {wskazana}
                </p>
              </div>
            )}

            <div className="lx-karta" style={{ padding: "0.875rem 1rem" }}>
              <p
                style={{
                  margin: "0 0 0.5rem",
                  fontSize: "0.6875rem",
                  fontWeight: 700,
                  letterSpacing: "0.07em",
                  textTransform: "uppercase",
                  color: "var(--color-text-muted)",
                }}
              >
                Stan prawny
              </p>
              <span className="stan stan-obowiazujacy">
                stan na {dataOdniesienia.current}
              </span>
              <p
                style={{
                  margin: "0.625rem 0 0",
                  fontSize: "0.8125rem",
                  color: "var(--color-text-secondary)",
                }}
              >
                Wyniki czytaj względem tej daty. Brzmienie archiwalne jest oznaczane osobno
                przy każdej jednostce.
              </p>
            </div>

            {wynik._meta && (
              <div className="lx-karta" style={{ padding: "0.875rem 1rem" }}>
                <p
                  style={{
                    margin: "0 0 0.5rem",
                    fontSize: "0.6875rem",
                    fontWeight: 700,
                    letterSpacing: "0.07em",
                    textTransform: "uppercase",
                    color: "var(--color-text-muted)",
                  }}
                >
                  Ten wyszukiwanie
                </p>
                <p style={{ margin: 0, fontSize: "0.8125rem", color: "var(--color-text-secondary)" }}>
                  {wynik._meta.czas_ms
                    ? `${Math.round(wynik._meta.czas_ms / 1000)} s`
                    : "—"}{" "}
                  · {(wynik.zapytania || []).length} zapytań do bazy
                </p>
              </div>
            )}
          </aside>
          </div>
        </div>
      )}
    </div>
  );
}
