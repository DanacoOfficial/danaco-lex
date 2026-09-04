import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, dataPl, type Klauzula } from "@/lib/repo";
import { NaglowekRepo, Niedostepne } from "@/components/repo/Repo";

export const metadata: Metadata = { title: "Klauzula niedozwolona", robots: { index: false, follow: false } };

export default async function Strona({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const b = await bramkaRepozytorium(`/repo/klauzule/${id}`);
  if (!b.ok) return b.element;
  const d = await repo<{ klauzula: Klauzula & { zrodlo?: string | null }; orzeczenia: { id: number; sygnatura: string; sad_typ: string; data_wyroku: string | null }[] }>(`/klauzule/${encodeURIComponent(id)}`);
  if (!d.ok) return d.kod === "brak_klauzuli" ? notFound() : <Niedostepne kod={d.kod} />;
  const k = d.klauzula;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ href: "/repo/klauzule", nazwa: "Klauzule niedozwolone" }, { nazwa: `nr ${k.numer}` }]} tytul={<>Klauzula nr <span className="repo-jednostka__ozn">{k.numer}</span></>}>
        <dl className="repo-metryka">
          {k.branza && <div><dt>Branża</dt><dd>{k.branza}</dd></div>}
          {k.sygn_sokik && <div><dt>Sygnatura SOKiK</dt><dd className="tabela__data">{k.sygn_sokik}</dd></div>}
          {k.data_wyroku && <div><dt>Data wyroku</dt><dd>{dataPl(k.data_wyroku)}</dd></div>}
          {k.data_wpisu && <div><dt>Data wpisu</dt><dd>{dataPl(k.data_wpisu)}</dd></div>}
          {k.status_rejestr && <div><dt>Stan w rejestrze</dt><dd>{k.status_rejestr}</dd></div>}
        </dl>
      </NaglowekRepo>
      <article className="lx-karta repo-teza"><p className="lx-etykieta">Treść klauzuli</p><p className="repo-teza__tresc">{k.tresc}</p></article>
      {d.orzeczenia.length > 0 && (
        <p className="repo__opis">Orzeczenia w bazie: {d.orzeczenia.map((o, i) => <span key={o.id}>{i > 0 ? ", " : ""}<Link href={`/repo/orzeczenia/${o.id}`}>{o.sygnatura}</Link></span>)}</p>
      )}
      <p className="konto__drobne">Źródło: rejestr klauzul niedozwolonych UOKiK{k.zrodlo ? ` (${k.zrodlo})` : ""}.</p>
    </section>
  );
}
