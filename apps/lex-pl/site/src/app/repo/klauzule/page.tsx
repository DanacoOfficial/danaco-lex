import type { Metadata } from "next";
import Link from "next/link";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, dataPl, type Klauzula } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, Stronicowanie } from "@/components/repo/Repo";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Klauzule niedozwolone", robots: { index: false, follow: false } };

export default async function Strona({ searchParams }: { searchParams: Promise<{ q?: string; branza?: string; strona?: string }> }) {
  const p = await searchParams;
  const baza = `/repo/klauzule?q=${encodeURIComponent(p.q || "")}&branza=${encodeURIComponent(p.branza || "")}`;
  const b = await bramkaRepozytorium(baza);
  if (!b.ok) return b.element;
  const d = await repo<{ razem: number; strona: number; na_strone: number; klauzule: Klauzula[]; branze?: { branza: string; n: number }[] }>("/klauzule", { q: p.q, branza: p.branza, strona: p.strona });
  if (!d.ok) return <Niedostepne kod={d.kod} />;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ nazwa: "Klauzule niedozwolone" }]} tytul="Klauzule niedozwolone" lead={`${liczba(d.razem)} wpisów rejestru z sygnaturą SOKiK i branżą.`} />
      <form method="get" className="repo-filtry" role="search">
        <div className="lx-pole repo-filtry__pole"><label className="lx-pole__etykieta" htmlFor="q">Słowa z treści klauzuli</label><input id="q" name="q" defaultValue={p.q || ""} className="lx-pole__wejscie" placeholder="np. odstąpienie od umowy" /></div>
        <div className="lx-pole"><label className="lx-pole__etykieta" htmlFor="branza">Branża</label>
          <select id="branza" name="branza" defaultValue={p.branza || ""} className="lx-pole__wejscie"><option value="">wszystkie</option>{(d.branze || []).map((x) => <option key={x.branza} value={x.branza}>{x.branza} ({x.n})</option>)}</select></div>
        <button type="submit" className="lx-btn lx-btn--glowny">Filtruj</button>
      </form>
      <ul className="lista-czysta repo-klauzule">
        {d.klauzule.map((k) => (
          <li key={k.id} className="lx-karta repo-klauzula">
            <p className="lx-etykieta">nr {k.numer} · {k.branza || "—"}{k.data_wpisu ? ` · wpis ${dataPl(k.data_wpisu)}` : ""}</p>
            <p className="repo-klauzula__tresc"><Link href={`/repo/klauzule/${k.id}`}>{k.tresc}{k.tresc.length >= 300 ? "…" : ""}</Link></p>
            <p className="repo__opis">{k.sygn_sokik ? `SOKiK ${k.sygn_sokik}` : ""}{k.data_wyroku ? ` · wyrok ${dataPl(k.data_wyroku)}` : ""}{k.status_rejestr ? ` · ${k.status_rejestr}` : ""}</p>
          </li>
        ))}
      </ul>
      <Stronicowanie razem={d.razem} strona={d.strona} naStrone={d.na_strone} baza={baza} />
    </section>
  );
}
