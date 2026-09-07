import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, type Linia, type OrzeczenieSkrot } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, ListaOrzeczen } from "@/components/repo/Repo";

export const metadata: Metadata = { title: "Linia orzecznicza", robots: { index: false, follow: false } };

export default async function Strona({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const b = await bramkaRepozytorium(`/repo/linie/${id}`);
  if (!b.ok) return b.element;
  const d = await repo<{ linia: Linia & { tresc: string }; orzeczenia: (OrzeczenieSkrot & { sygnatura: string; id: number | null })[] }>(`/linie/${encodeURIComponent(id)}`);
  if (!d.ok) return d.kod === "brak_linii" ? notFound() : <Niedostepne kod={d.kod} />;
  const l = d.linia;
  const akapity = (l.tresc || "").split(/\r?\n\s*\r?\n|\r?\n/).map((x) => x.trim()).filter(Boolean);
  const wBazie = d.orzeczenia.filter((o) => o.id);
  const pozaBaza = d.orzeczenia.filter((o) => !o.id);
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ href: "/repo/linie", nazwa: "Linie orzecznicze" }, { nazwa: l.tytul.slice(0, 40) }]} tytul={l.tytul}>
        <dl className="repo-metryka">
          {l.autor && <div><dt>Autor</dt><dd>{l.autor}</dd></div>}
          {l.dziedzina && <div><dt>Dziedzina</dt><dd>{l.dziedzina}</dd></div>}
          {l.publikator && <div><dt>Publikator</dt><dd>{l.publikator}{l.rok ? `, ${l.rok}` : ""}</dd></div>}
          {l.liczba_pogladow ? <div><dt>Poglądów</dt><dd>{l.liczba_pogladow}</dd></div> : null}
        </dl>
      </NaglowekRepo>
      <div className="repo-dwie">
        <article className="repo-tresc">{akapity.map((x, i) => <p key={i}>{x}</p>)}</article>
        <aside className="repo-bok">
          <h2 className="karta__tytul">Orzeczenia linii ({d.orzeczenia.length})</h2>
          <ListaOrzeczen orzeczenia={wBazie as OrzeczenieSkrot[]} pusta="Żadne z orzeczeń tej linii nie jest jeszcze w bazie." />
          {pozaBaza.length > 0 && <p className="konto__drobne">Poza bazą: {pozaBaza.map((o) => o.sygnatura).join(", ")}</p>}
        </aside>
      </div>
    </section>
  );
}
