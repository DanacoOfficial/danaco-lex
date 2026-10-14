import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, type Komentarz } from "@/lib/repo";
import { NaglowekRepo, Niedostepne } from "@/components/repo/Repo";

export const metadata: Metadata = { title: "Komentarz", robots: { index: false, follow: false } };

export default async function Strona({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const b = await bramkaRepozytorium(`/repo/komentarze/${id}`);
  if (!b.ok) return b.element;
  const d = await repo<{ komentarz: Komentarz & { tresc: string; kompletnosc?: string | null } }>(`/komentarze/${encodeURIComponent(id)}`);
  if (!d.ok) return d.kod === "brak_komentarza" ? notFound() : <Niedostepne kod={d.kod} />;
  const k = d.komentarz;
  const akapity = (k.tresc || "").split(/\r?\n\s*\r?\n|\r?\n/).map((x) => x.trim()).filter(Boolean);
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ href: "/repo/komentarze", nazwa: "Komentarze" }, { nazwa: `art. ${k.numer_artykulu} ${k.kodeks}` }]} tytul={<>Komentarz do <span className="repo-jednostka__ozn">art. {k.numer_artykulu} {k.kodeks}</span>{k.tytul_artykulu ? <><br />{k.tytul_artykulu}</> : null}</>}>
        <dl className="repo-metryka">
          {k.autor && <div><dt>Autor</dt><dd>{k.autor}</dd></div>}
          {k.publikacja && <div><dt>Publikacja</dt><dd>{k.publikacja}</dd></div>}
          {k.wydawnictwo && <div><dt>Wydawnictwo</dt><dd>{k.wydawnictwo}{k.rok_wydania ? `, ${k.rok_wydania}` : ""}</dd></div>}
          {k.stan_prawny && <div><dt>Stan prawny</dt><dd>{k.stan_prawny}</dd></div>}
          <div><dt>Przepis</dt><dd><Link href={`/repo/akty/${adresAktu(k.kodeks)}/${encodeURIComponent(k.numer_artykulu)}`}>art. {k.numer_artykulu} {k.kodeks} w repozytorium</Link></dd></div>
        </dl>
      </NaglowekRepo>
      <article className="repo-tresc">{akapity.map((x, i) => <p key={i}>{x}</p>)}</article>
    </section>
  );
}
