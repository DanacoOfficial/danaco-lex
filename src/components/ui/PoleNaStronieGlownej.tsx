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
    <div style={{ width:"100%", maxWidth:"46rem" }}>
      <form onSubmit={(e) => { e.preventDefault(); wyslij(wpis); }}
        style={{ display:"flex", gap:".5rem", alignItems:"center", background:"var(--color-bg-surface)",
          border:"1px solid var(--color-border-default)", borderRadius:"var(--radius-card)", padding:".5rem .5rem .5rem 1.125rem", boxShadow:"var(--shadow-lg)" }}>
        <Search size={20} style={{ color:"var(--color-text-muted)", flex:"none" }} />
        <label htmlFor="pole-glowne" style={{ position:"absolute", left:"-9999px" }}>Czego szukasz w bazie prawa</label>
        <input id="pole-glowne" type="text" value={wpis} onChange={(e) => ustawWpis(e.target.value)}
          placeholder="Napisz, czego szukasz — resztę zrobi wyszukiwarka"
          style={{ flex:1, minWidth:0, border:"none", outline:"none", background:"transparent", fontSize:"1.0625rem", fontFamily:"var(--font-ui)", color:"var(--color-text-primary)", padding:".75rem 0" }} />
        <button type="submit" className="lx-btn lx-btn--glowny" style={{ flex:"none" }}>Szukaj</button>
      </form>
      <div style={{ marginTop:"1rem", display:"flex", flexWrap:"wrap", gap:".5rem" }}>
        {PRZYKLADY.map((p) => (
          <button key={p} type="button" onClick={() => wyslij(p)}
            style={{ fontSize:".8125rem", color:"var(--color-text-secondary)", background:"var(--color-bg-surface)", border:"1px solid var(--color-border-default)", borderRadius:"999px", padding:".375rem .875rem", cursor:"pointer", fontFamily:"var(--font-ui)" }}>
            {p.length > 52 ? p.slice(0,52) + "…" : p}
          </button>
        ))}
      </div>
    </div>
  );
}
