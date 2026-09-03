"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import { NAWIGACJA_GLOWNA } from "@/data/nawigacja";
import Znak from "./Znak";

export default function Naglowek() {
  const sciezka = usePathname();
  const [otwarte, ustawOtwarte] = useState(false);
  return (
    <header className="naglowek">
      <div className="naglowek__rzad lx-pojemnik lx-pojemnik--szeroki">
        <Link href="/" aria-label="Danaco LEX — strona główna" style={{ display:"flex", alignItems:"center" }}><Znak wysokosc={32} /></Link>
        <nav className="naglowek__naw" aria-label="Nawigacja główna">
          {NAWIGACJA_GLOWNA.map((p) => {
            const a = sciezka === p.href || sciezka.startsWith(p.href + "/");
            return (<Link key={p.href} href={p.href} aria-current={a ? "page" : undefined} className={`naglowek__link${a ? " naglowek__link--aktywny" : ""}`}>{p.nazwa}</Link>);
          })}
          <Link href="/szukaj" className="naglowek__cta">Szukaj w bazie</Link>
        </nav>
        <button type="button" className="naglowek__menu" aria-expanded={otwarte} aria-label={otwarte ? "Zamknij menu" : "Otwórz menu"} onClick={() => ustawOtwarte((v) => !v)}>Menu</button>
      </div>
      {otwarte && (
        <nav aria-label="Nawigacja główna, widok wąski" className="lx-pojemnik" style={{ paddingBottom:"1rem", display:"grid", gap:".75rem" }}>
          {NAWIGACJA_GLOWNA.map((p) => (<Link key={p.href} href={p.href} className="naglowek__link" onClick={() => ustawOtwarte(false)}>{p.nazwa}</Link>))}
          <Link href="/szukaj" className="naglowek__cta" onClick={() => ustawOtwarte(false)} style={{ justifySelf:"start" }}>Szukaj w bazie</Link>
        </nav>
      )}
    </header>
  );
}
