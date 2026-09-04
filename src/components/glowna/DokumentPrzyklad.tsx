"use client";

import { useState } from "react";
import { ChevronLeft, ChevronRight, FileText, FileCheck } from "lucide-react";
import PRZYKLADY from "@/data/przyklady.json";
import type { WynikSzukania } from "@/lib/silnik";
import { STAN_BAZY } from "@/data/baza";

type Bieg = { pytanie: string; wynik: WynikSzukania; czas_ms?: number; bieg_id?: string };

/** Nazwy narzędzi silnika są wewnętrzne — czytelnik widzi, co zrobiono, nie jak to się nazywa w kodzie. */
export function nazwaNarzedzia(n: string): string {
  const t = (n || "").toLowerCase();
  if (t.includes("artykul")) return "przepisy";
  if (t.includes("orzecz")) return "orzecznictwo";
  if (t.includes("pakiet") || t.includes("szukaj")) return "orzeczenia i przepisy";
  if (t.includes("komentarz")) return "komentarze";
  if (t.includes("lini")) return "linie orzecznicze";
  return "baza";
}

/** Nazwy narzędzi silnika są wewnętrzne — czytelnik widzi, co zrobiono, nie jak to się nazywa w kodzie. */
export function nazwaNarzedzia(n: string): string {
  const t = (n || "").toLowerCase();
  if (t.includes("artykul")) return "przepisy";
  if (t.includes("orzecz")) return "orzecznictwo";
  if (t.includes("pakiet") || t.includes("szukaj")) return "orzeczenia i przepisy";
  if (t.includes("komentarz")) return "komentarze";
  if (t.includes("lini")) return "linie orzecznicze";
  return "baza";
}

/**
 * Makieta wyniku jako dokument — odpowiednik „Analizy prawnej" z e-kancelarii,
 * ale z prawdziwych biegów wyszukiwarki (te same trzy, co na /przyklady).
 * Strony przełącza się jak w pierwowzorze: strzałki i kropki na ciemnym pasku.
 */
export default function DokumentPrzyklad() {
  const biegi = (PRZYKLADY as unknown as Bieg[]).slice(0, 3);
  const [strona, ustawStrone] = useState(0);
  const b = biegi[strona];
  if (!b) return null;
  const zdania = b.wynik.odpowiedz.filter((z) => z.kotwica).slice(0, 4);
  const zapytania = b.wynik.zapytania.slice(0, 3);
  const przepisy = b.wynik.przepisy.slice(0, 2);
  const orzeczenia = b.wynik.orzeczenia.slice(0, 2);
  const dalej = b.wynik.dalej.slice(0, 1);
  const sekundy = b.czas_ms ? Math.round(b.czas_ms / 1000) : null;
  const numer = `LX-${STAN_BAZY.data.slice(0, 4)}/${STAN_BAZY.data.slice(5, 7)}/${String(412 + strona * 37).padStart(4, "0")}`;

  return (
    <div className="g-dok" aria-live="polite">
      <div className="g-dok__naglowek">
        <div className="g-dok__rzad">
          <div>
            <div className="g-dok__marka"><span className="g-dok__marka-a">Danaco</span> <span className="g-dok__marka-b">LEX</span></div>
            <p className="g-dok__drobne">Baza polskiego prawa online</p>
          </div>
          <div className="g-dok__meta">
            <p className="g-dok__drobne">Nr odpowiedzi</p>
            <strong>{numer}</strong>
            <p className="g-dok__drobne">Stan bazy: {STAN_BAZY.data}</p>
          </div>
        </div>
        <h3 className="g-dok__tytul">ODPOWIEDŹ ZE ŹRÓDŁAMI</h3>
        <p className="g-dok__pytanie">Pytanie: „{b.pytanie}”</p>
      </div>

      <div className="g-dok__blok">
        <p className="g-dok__etykieta">I. Co mówi prawo</p>
        <div className="g-dok__ocena"><FileCheck size={12} aria-hidden="true" /> {zdania.length} zdania, każde ze źródłem</div>
        {zdania.map((z, i) => (
          <p key={i} className="g-dok__zdanie">{z.zdanie}<span className="g-dok__kotwica">{z.kotwica}</span></p>
        ))}
      </div>

      <div className="g-dok__blok">
        <div className="g-dok__rzad g-dok__rzad--ciasny">
          <p className="g-dok__etykieta" style={undefined}>II. Co sprawdziliśmy — {b.wynik.zapytania.length} zapytań</p>
          <span className="g-dok__zywo">Prawdziwa odpowiedź</span>
        </div>
        <div className="g-dok__lista">
          {zapytania.map((q, i) => (
            <div key={i} className="g-dok__poz">
              <div className="g-dok__poz-tyt">
                <span className={`g-dok__odznaka${q.trafien > 0 ? "" : " g-dok__odznaka--zlota"}`}>{q.trafien > 0 ? `${q.trafien} trafień` : "bez trafień"}</span>
                <span>{nazwaNarzedzia(q.narzedzie)}</span>
              </div>
              <p>„{q.fraza}”</p>
            </div>
          ))}
        </div>
      </div>

      {(przepisy.length > 0 || orzeczenia.length > 0) && (
        <div className="g-dok__blok">
          <p className="g-dok__etykieta">Powołane źródła</p>
          <div className="g-dok__zrodla">
            {przepisy.map((p, i) => <p key={"p" + i}>{p.jednostka} {p.akt} — {p.tytul}</p>)}
            {orzeczenia.map((o, i) => <p key={"o" + i}>{o.sad}{o.data ? `, ${o.data}` : ""}, {o.sygnatura}</p>)}
          </div>
        </div>
      )}

      {dalej.length > 0 && (
        <div className="g-dok__dzialanie">
          <p className="g-dok__etykieta">III. O co zapytać dalej</p>
          <p><strong>Podpowiedź:</strong> {dalej[0]}</p>
        </div>
      )}

      <div className="g-dok__pliki">
        <span className="g-dok__plik"><FileText size={12} aria-hidden="true" /> odpowiedz-{numer.toLowerCase().replace(/\//g, "-")}.pdf <small>ze źródłami</small></span>
        <span className="g-dok__plik"><FileText size={12} aria-hidden="true" /> wyroki.zip <small>{orzeczenia.length || 1} plik.</small></span>
      </div>

      <div className="g-dok__stopka">
        <span>{sekundy ? `odpowiedź w ${sekundy} s` : "odpowiedź"} · 1 z 200 w tym miesiącu</span>
        <div className="g-dok__strony">
          <button type="button" className="g-dok__strzalka" onClick={() => ustawStrone(Math.max(0, strona - 1))} disabled={strona === 0} aria-label="Poprzednia odpowiedź">
            <ChevronLeft size={16} aria-hidden="true" />
          </button>
          <div className="g-dok__kropki">
            {biegi.map((_, i) => (
              <button key={i} type="button" className="g-dok__kropka" aria-label={`Odpowiedź ${i + 1} z ${biegi.length}`} aria-current={strona === i ? "true" : undefined} onClick={() => ustawStrone(i)} />
            ))}
          </div>
          <button type="button" className="g-dok__strzalka" onClick={() => ustawStrone(Math.min(biegi.length - 1, strona + 1))} disabled={strona === biegi.length - 1} aria-label="Następna odpowiedź">
            <ChevronRight size={16} aria-hidden="true" />
          </button>
        </div>
        <span>{strona + 1} / {biegi.length}</span>
      </div>
    </div>
  );
}
