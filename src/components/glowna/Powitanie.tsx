"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Sparkles } from "lucide-react";
import { OKRES_PROBNY_DNI } from "@/data/cennik";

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
          <p className="g-powitanie__tekst">
            Baza polskiego prawa z wyszukiwarką, która układa zapytania za{" "}Ciebie — 3,17 mln orzeczeń
            i{" "}870 tys. przepisów, każde zdanie odpowiedzi ze{" "}wskazaniem źródła.
          </p>
          <p className="g-powitanie__zloto">Pierwsze {OKRES_PROBNY_DNI} dni bezpłatnie, bez karty.</p>
          <div className="g-powitanie__akcje">
            <Link href="/rejestracja" onClick={zamknij} className="g-btn g-btn--zielony">Wypróbuj {OKRES_PROBNY_DNI} dni bezpłatnie</Link>
            <button type="button" onClick={zamknij} className="g-btn g-btn--zloty-obrys">Rozejrzyj się najpierw</button>
          </div>
        </div>
      </div>
    </div>
  );
}
