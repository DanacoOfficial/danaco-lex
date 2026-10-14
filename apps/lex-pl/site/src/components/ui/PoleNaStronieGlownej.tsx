"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Search } from "lucide-react";

const PRZYKLADY = [
  "jak długo przedawnia się roszczenie z faktury między przedsiębiorcami",
  "czy pracodawca może wypowiedzieć umowę bez podania przyczyny",
  "kiedy sąd oddala powództwo o zapłatę z weksla in blanco",
  "art. 385(1) KC",
];

export default function PoleNaStronieGlownej() {
  const [wpis, ustawWpis] = useState("");
  const nawigator = useRouter();
  function wyslij(p: string) { const t = p.trim(); if (t) nawigator.push(`/szukaj?q=${encodeURIComponent(t)}`); }
  return (
    <div className="pole-glowne">
      <form onSubmit={(e) => { e.preventDefault(); wyslij(wpis); }}
        className="pole-glowne__forma">
        <Search size={20} className="pole-glowne__lupa" />
        <label htmlFor="pole-glowne" className="przeskocz-etykieta">Czego szukasz w bazie prawa</label>
        <input id="pole-glowne" type="text" value={wpis} onChange={(e) => ustawWpis(e.target.value)}
          placeholder="Napisz, czego szukasz — resztę zrobi wyszukiwarka"
          className="pole-glowne__wejscie" />
        <button type="submit" className="lx-btn lx-btn--glowny pole-glowne__przycisk">Szukaj</button>
      </form>
      <div className="pole-glowne__przyklady">
        {PRZYKLADY.map((p) => (
          <button key={p} type="button" onClick={() => wyslij(p)}
            className="pole-glowne__przyklad">
            {p.length > 52 ? p.slice(0,52) + "…" : p}
          </button>
        ))}
      </div>
    </div>
  );
}
