import type { Metadata } from "next";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, type OrzeczenieSkrot } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, ListaOrzeczen, Stronicowanie } from "@/components/repo/Repo";
import WyborPakietu from "@/components/repo/WyborPakietu";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Orzecznictwo", robots: { index: false, follow: false } };

const SADY = [["", "wszystkie sądy"], ["SN", "Sąd Najwyższy"], ["SA", "sądy apelacyjne"], ["SO", "sądy okręgowe"], ["SR", "sądy rejonowe"], ["NSA", "NSA"], ["WSA", "WSA"], ["TK", "Trybunał Konstytucyjny"], ["KIO", "KIO"], ["interpretacja", "interpretacje podatkowe"]];
const WZOR_SYGNATURY = /^[IVXL]{0,5}\s*[A-ZŻŹĆŃÓŁĘĄŚa-z]{1,6}\s*\d+\/\d{2,4}$/;

export default async function Strona({ searchParams }: { searchParams: Promise<{ q?: string; sad?: string; od?: string; do?: string; strona?: string; pakiet?: string }> }) {
  const p = await searchParams;
  const q = (p.q || "").trim().slice(0, 300);
  const zapytanie: Record<string, string | undefined> = { sad: p.sad, od: p.od, do: p.do, strona: p.strona };
  if (q && WZOR_SYGNATURY.test(q)) zapytanie.sygnatura = q; else if (q) zapytanie.q = q;
  const baza = `/repo/orzeczenia?q=${encodeURIComponent(q)}&sad=${p.sad || ""}&od=${p.od || ""}&do=${p.do || ""}`;
  const b = await bramkaRepozytorium(baza);
  if (!b.ok) return b.element;
  const d = await repo<{ razem: number; przyblizone?: boolean; strona: number; na_strone: number; orzeczenia: OrzeczenieSkrot[]; tryb: string }>("/orzeczenia", zapytanie);
  if (!d.ok) return <Niedostepne kod={d.kod} />;
  const opis = d.tryb === "sygnatura" ? `Sygnatura „${q}”: ${liczba(d.razem)} orzeczeń.` : d.tryb === "tekst" ? `${liczba(d.razem)}${d.przyblizone ? "+" : ""} orzeczeń z frazą „${q}”, od najlepiej dopasowanych.` : `${liczba(d.razem)} orzeczeń, od najnowszych.`;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ nazwa: "Orzecznictwo" }]} tytul="Orzecznictwo" lead={opis} />
      <form method="get" className="repo-filtry" role="search">
        <div className="lx-pole repo-filtry__pole">
          <label className="lx-pole__etykieta" htmlFor="q">Sygnatura albo słowa z treści</label>
          <input id="q" name="q" defaultValue={q} className="lx-pole__wejscie" placeholder="np. III CZP 42/04 albo: przedawnienie faktura" />
        </div>
        <div className="lx-pole">
          <label className="lx-pole__etykieta" htmlFor="sad">Sąd</label>
          <select id="sad" name="sad" defaultValue={p.sad || ""} className="lx-pole__wejscie">{SADY.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select>
        </div>
        <div className="lx-pole"><label className="lx-pole__etykieta" htmlFor="od">Od</label><input id="od" name="od" type="date" defaultValue={p.od || ""} className="lx-pole__wejscie" /></div>
        <div className="lx-pole"><label className="lx-pole__etykieta" htmlFor="do">Do</label><input id="do" name="do" type="date" defaultValue={p.do || ""} className="lx-pole__wejscie" /></div>
        <button type="submit" className="lx-btn lx-btn--glowny">Szukaj</button>
      </form>
      {p.pakiet === "w_przygotowaniu" && <p className="lx-pole__blad" role="status">Pakiet jest obszerny i składa się w tle. Wróć do tej listy za minutę i pobierz go ponownie tym samym wyborem.</p>}
      {d.orzeczenia.length > 1 ? (
        <div className="pakiet-uklad">
          <WyborPakietu ids={d.orzeczenia.map((o) => o.id)} />
          <ListaOrzeczen orzeczenia={d.orzeczenia} />
        </div>
      ) : (
        <ListaOrzeczen orzeczenia={d.orzeczenia} />
      )}
      <Stronicowanie razem={d.razem} strona={d.strona} naStrone={d.na_strone} baza={baza} przyblizone={d.przyblizone} />
      <p className="konto__drobne">Wyszukiwanie pełnotekstowe dopasowuje wszystkie podane słowa (bez odmiany). O pytanie zwykłym zdaniem, z doborem fraz i kotwicami, proś <a href="/szukaj">wyszukiwarkę</a> — to zużywa kredyt.</p>
    </section>
  );
}
