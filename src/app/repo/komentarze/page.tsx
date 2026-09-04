import type { Metadata } from "next";
import Link from "next/link";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, type Komentarz } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, Stronicowanie } from "@/components/repo/Repo";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Komentarze", robots: { index: false, follow: false } };

export default async function Strona({ searchParams }: { searchParams: Promise<{ q?: string; kodeks?: string; numer?: string; strona?: string }> }) {
  const p = await searchParams;
  const baza = `/repo/komentarze?q=${encodeURIComponent(p.q || "")}&kodeks=${p.kodeks || ""}&numer=${p.numer || ""}`;
  const b = await bramkaRepozytorium(baza);
  if (!b.ok) return b.element;
  const d = await repo<{ razem: number; strona: number; na_strone: number; komentarze: Komentarz[]; kodeksy?: { kodeks: string; n: number }[] }>("/komentarze", { q: p.q, kodeks: p.kodeks, numer: p.numer, strona: p.strona });
  if (!d.ok) return <Niedostepne kod={d.kod} />;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ nazwa: "Komentarze" }]} tytul="Komentarze" lead={`${liczba(d.razem)} komentarzy spełnia warunki.`} />
      <form method="get" className="repo-filtry" role="search">
        <div className="lx-pole repo-filtry__pole"><label className="lx-pole__etykieta" htmlFor="q">Słowa z treści, tytułu albo autor</label><input id="q" name="q" defaultValue={p.q || ""} className="lx-pole__wejscie" /></div>
        <div className="lx-pole"><label className="lx-pole__etykieta" htmlFor="kodeks">Akt</label><input id="kodeks" name="kodeks" defaultValue={p.kodeks || ""} className="lx-pole__wejscie" placeholder="KC" /></div>
        <div className="lx-pole"><label className="lx-pole__etykieta" htmlFor="numer">Artykuł</label><input id="numer" name="numer" defaultValue={p.numer || ""} className="lx-pole__wejscie" placeholder="118" /></div>
        <button type="submit" className="lx-btn lx-btn--glowny">Filtruj</button>
      </form>
      {d.kodeksy && !p.q && !p.kodeks && (
        <p className="repo-chipy">{d.kodeksy.map((k) => <Link key={k.kodeks} href={`/repo/komentarze?kodeks=${k.kodeks}`} className="lx-etykieta repo-chip">{k.kodeks} · {k.n}</Link>)}</p>
      )}
      <div className="lx-lista">
        {d.komentarze.map((k) => (
          <Link key={k.id} href={`/repo/komentarze/${k.id}`} className="lx-lista__wiersz repo-wiersz">
            <span className="lx-lista__sygnatura">art. {k.numer_artykulu} {k.kodeks}</span>
            <span className="lx-lista__teza">{k.tytul_artykulu || ""}{k.autor ? ` — ${k.autor}` : ""}</span>
            <span className="lx-lista__meta">{k.rok_wydania || ""}{k.liczba_znakow ? ` · ${Math.round(k.liczba_znakow / 1000)} tys. zn.` : ""}</span>
          </Link>
        ))}
      </div>
      <Stronicowanie razem={d.razem} strona={d.strona} naStrone={d.na_strone} baza={baza} />
    </section>
  );
}
