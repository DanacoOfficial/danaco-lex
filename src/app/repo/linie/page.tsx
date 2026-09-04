import type { Metadata } from "next";
import Link from "next/link";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, type Linia } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, Stronicowanie } from "@/components/repo/Repo";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Linie orzecznicze", robots: { index: false, follow: false } };

export default async function Strona({ searchParams }: { searchParams: Promise<{ q?: string; dziedzina?: string; strona?: string }> }) {
  const p = await searchParams;
  const baza = `/repo/linie?q=${encodeURIComponent(p.q || "")}&dziedzina=${p.dziedzina || ""}`;
  const b = await bramkaRepozytorium(baza);
  if (!b.ok) return b.element;
  const d = await repo<{ razem: number; strona: number; na_strone: number; linie: Linia[]; dziedziny?: { dziedzina: string; n: number }[] }>("/linie", { q: p.q, dziedzina: p.dziedzina, strona: p.strona });
  if (!d.ok) return <Niedostepne kod={d.kod} />;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ nazwa: "Linie orzecznicze" }]} tytul="Linie orzecznicze" lead={`${liczba(d.razem)} opracowań. Każde spina orzeczenia rozstrzygające to samo zagadnienie.`} />
      <form method="get" className="repo-filtry" role="search">
        <div className="lx-pole repo-filtry__pole"><label className="lx-pole__etykieta" htmlFor="q">Słowa z tytułu, zagadnienia albo treści</label><input id="q" name="q" defaultValue={p.q || ""} className="lx-pole__wejscie" /></div>
        <div className="lx-pole"><label className="lx-pole__etykieta" htmlFor="dziedzina">Dziedzina</label>
          <select id="dziedzina" name="dziedzina" defaultValue={p.dziedzina || ""} className="lx-pole__wejscie"><option value="">wszystkie</option>{(d.dziedziny || []).map((x) => <option key={x.dziedzina} value={x.dziedzina}>{x.dziedzina} ({x.n})</option>)}</select></div>
        <button type="submit" className="lx-btn lx-btn--glowny">Filtruj</button>
      </form>
      <div className="lx-lista">
        {d.linie.map((l) => (
          <Link key={l.id} href={`/repo/linie/${l.id}`} className="lx-lista__wiersz repo-wiersz">
            <span className="lx-lista__sygnatura">{l.dziedzina || "—"}</span>
            <span className="lx-lista__teza">{l.tytul}{l.autor ? ` — ${l.autor}` : ""}</span>
            <span className="lx-lista__meta">{l.liczba_cytowanych ? `${l.liczba_cytowanych} orz.` : ""}{l.rok ? ` · ${l.rok}` : ""}</span>
          </Link>
        ))}
      </div>
      <Stronicowanie razem={d.razem} strona={d.strona} naStrone={d.na_strone} baza={baza} />
    </section>
  );
}
