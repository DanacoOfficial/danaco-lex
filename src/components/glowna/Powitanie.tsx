"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Sparkles } from "lucide-react";

const KLUCZ = "lex_powitanie_zamkniete_v1";

/** Okno powitalne pierwszej wizyty — wzór LaunchBanner z e-kancelaria.app, raz na sesję przeglądarki. */
export default function Powitanie() {
  const [widoczne, ustawWidoczne] = useState(false);

  useEffect(() => {
    try {
      if (sessionStorage.getItem(KLUCZ)) return;
      if (document.cookie.split(";").some((c) => c.trim() === "lex_z=1")) return;
    } catch { return; }
    const t = setTimeout(() => ustawWidoczne(true), 1000);
    return () => clearTimeout(t);
  }, []);

  function zamknij() {
    ustawWidoczne(false);
    try { sessionStorage.setItem(KLUCZ, "1"); } catch { /* brak pamięci sesji — okno po prostu zniknie */ }
  }

  if (!widoczne) return null;
  return (
    <div className="g-powitanie" onClick={zamknij} role="dialog" aria-modal="true" aria-labelledby="powitanie-tytul">
      <div className="g-powitanie__karta" onClick={(e) => e.stopPropagation()}>
        <div className="g-powitanie__linia" />
        <div className="g-powitanie__tresc">
          <p className="g-powitanie__marka"><span className="g-powitanie__marka-a">Danaco</span> <span className="g-powitanie__marka-b">LEX</span></p>
          <div className="g-powitanie__ikona"><Sparkles size={28} aria-hidden="true" /></div>
          <h2 id="powitanie-tytul" className="g-powitanie__tytul">Witaj w Danaco LEX</h2>
          <p className="g-powitanie__tekst">Zadaj pytanie własnymi słowami, a wyszukiwarka przejrzy za{" "}Ciebie ponad trzy miliony orzeczeń i{" "}wszystkie polskie przepisy. Odpowiedź w{" "}kilka minut, z{" "}konkretnym źródłem przy każdym zdaniu.</p>
          <p className="g-powitanie__zloto">Sprawdź, co mówi prawo w Twojej sprawie.</p>
          <div className="g-powitanie__akcje">
            <Link href="/szukaj" onClick={zamknij} className="g-btn g-btn--zielony">Zadaj pytanie</Link>
            <button type="button" onClick={zamknij} className="g-btn g-btn--zloty-obrys">Rozejrzyj się najpierw</button>
          </div>
        </div>
      </div>
    </div>
  );
}
