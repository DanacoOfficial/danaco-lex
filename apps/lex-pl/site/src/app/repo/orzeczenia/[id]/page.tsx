import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { FileDown } from "lucide-react";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, dataPl, naZdaniu, numerPozycji, SADY_NAZWY } from "@/lib/repo";
import { NaglowekRepo, Niedostepne } from "@/components/repo/Repo";
import Zapisz from "@/components/repo/Zapisz";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Orzeczenie", robots: { index: false, follow: false } };

type Odp = {
  orzeczenie: { id: number; danaco_id: number | null; sygnatura: string; sad: string; sad_typ: string; sad_pelny: string; rodzaj: string | null; data_wyroku: string | null; lex_nr: string | null; status: string | null; tytul: string | null; teza: string | null; teza_pochodna: number; tekst_znakow: number | null; zrodlo: string | null; dziedzina: string | null };
  tekst: string | null;
  autotezy: { pozycja: number; norma: string | null; teza: string; zrodlo: string; status: string }[];
  przepisy: { akt_skrot: string; numer: string; paragraf: string | null; surowy: string; oznaczenie: string | null; tytul: string | null }[];
  cytuje: { cel_id: number | null; sygnatura_cel: string; wystapien: number; sad_typ: string | null; data_wyroku: string | null }[];
  cytowane_przez: { razem: number; lista: { zrodlo_id: number; sygnatura: string; sad_typ: string; data_wyroku: string | null; wystapien: number }[] };
  ranking: number;
  klauzule: { id: number; numer: string; tresc: string; branza: string | null }[];
  linie: { id: number; tytul: string; dziedzina: string | null }[];
};

export default async function Strona({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  const b = await bramkaRepozytorium(`/repo/orzeczenia/${id}`);
  if (!b.ok) return b.element;
  const d = await repo<Odp>(`/orzeczenia/${encodeURIComponent(id)}`);
  if (!d.ok) return d.kod === "brak_orzeczenia" || d.kod === "zly_identyfikator" ? notFound() : <Niedostepne kod={d.kod} />;
  const o = d.orzeczenie;
  const href = `/repo/orzeczenia/${o.id}`;
  const akapity = (d.tekst || "").split(/\r?\n\s*\r?\n|\r?\n(?=\s*[A-ZĄĆĘŁŃÓŚŹŻ])/).map((x) => x.trim()).filter(Boolean);
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo
        sciezka={[{ href: "/repo/orzeczenia", nazwa: "Orzecznictwo" }, { nazwa: o.sygnatura }]}
        tytul={<><span className="repo-jednostka__ozn">{o.sygnatura}</span><br /><span className="repo-orz__sad">{o.sad_pelny || o.sad}</span></>}
        narzedzia={<><Zapisz rodzaj="orzeczenie" klucz={String(o.id)} tytul={`${o.sygnatura} — ${o.sad_pelny || o.sad}`} href={href} /><Link href={`${href}/pdf`} className="lx-btn lx-btn--obrys"><FileDown size={15} aria-hidden="true" /> PDF</Link></>}
      >
        <dl className="repo-metryka">
          {o.rodzaj && <div><dt>Rodzaj</dt><dd>{o.rodzaj}</dd></div>}
          {o.data_wyroku && <div><dt>Data</dt><dd>{dataPl(o.data_wyroku)}</dd></div>}
          <div><dt>Sąd</dt><dd>{SADY_NAZWY[o.sad_typ] || o.sad_typ}</dd></div>
          {o.dziedzina && <div><dt>Dziedzina</dt><dd>{o.dziedzina}</dd></div>}
          <div><dt>Numer pozycji</dt><dd className="tabela__data">{numerPozycji(o) || "—"}</dd></div>
          {d.ranking > 0 && <div><dt>Cytowań w bazie</dt><dd>{liczba(d.ranking)}</dd></div>}
          {o.tekst_znakow ? <div><dt>Objętość</dt><dd>{liczba(o.tekst_znakow)} znaków</dd></div> : null}
        </dl>
      </NaglowekRepo>

      <div className="repo-dwie">
        <div>
          {o.teza && (
            <article className="lx-karta repo-teza">
              <p className="lx-etykieta">{o.teza_pochodna ? "Teza pochodna (z uzasadnienia)" : "Teza"}</p>
              <p className="repo-teza__tresc">{naZdaniu(o.teza, 900)[0]}</p>
              {naZdaniu(o.teza, 900)[1] && (
                <details className="repo-orz__wiecej">
                  <summary>Pokaż więcej</summary>
                  <p className="repo-teza__tresc">{naZdaniu(o.teza, 900)[1]}</p>
                </details>
              )}
            </article>
          )}
          {d.autotezy.length > 0 && (
            <article className="lx-karta repo-teza repo-teza--auto">
              <p className="lx-etykieta">Autotezy — opracowanie maszynowe, nie teza sądu</p>
              <ol className="repo-autotezy">
                {d.autotezy.map((a) => (
                  <li key={a.pozycja}>{a.norma && <span className="lx-kotwica">{a.norma}</span>} {a.teza}</li>
                ))}
              </ol>
            </article>
          )}
          {akapity.length > 0 ? (
            <article className="repo-tresc">
              <h2 className="sekcja__tytul sekcja__tytul--maly">Treść orzeczenia</h2>
              {akapity.map((x, i) => <p key={i}>{x}</p>)}
            </article>
          ) : (
            <p className="repo__opis">Baza ma dla tego orzeczenia metrykę i tezę, bez pełnego tekstu uzasadnienia.</p>
          )}
        </div>
        <aside className="repo-bok">
          {d.przepisy.length > 0 && (
            <>
              <h2 className="karta__tytul">Powołane przepisy</h2>
              <ul className="lista-czysta repo-lista-bok">
                {d.przepisy.map((p, i) => (
                  <li key={i}>
                    {p.oznaczenie ? <Link href={`/repo/akty/${adresAktu(p.akt_skrot)}/${encodeURIComponent(p.numer)}`} className="lx-kotwica">{p.oznaczenie}</Link> : <span className="lx-kotwica">{p.surowy}</span>}
                    {p.tytul && p.tytul !== "Uchylony" ? <span className="repo__opis"> {p.tytul}</span> : null}
                  </li>
                ))}
              </ul>
            </>
          )}
          {d.cytuje.length > 0 && (
            <>
              <h2 className="karta__tytul">Powołane orzeczenia</h2>
              <ul className="lista-czysta repo-lista-bok">
                {d.cytuje.map((c, i) => (
                  <li key={i}>{c.cel_id ? <Link href={`/repo/orzeczenia/${c.cel_id}`}>{c.sygnatura_cel}</Link> : c.sygnatura_cel}{c.data_wyroku ? <span className="repo__opis"> · {dataPl(c.data_wyroku)}</span> : null}</li>
                ))}
              </ul>
            </>
          )}
          {d.cytowane_przez.razem > 0 && (
            <>
              <h2 className="karta__tytul">Powołujące się na to orzeczenie ({liczba(d.cytowane_przez.razem)})</h2>
              <ul className="lista-czysta repo-lista-bok">
                {d.cytowane_przez.lista.map((c) => (
                  <li key={c.zrodlo_id}><Link href={`/repo/orzeczenia/${c.zrodlo_id}`}>{c.sygnatura}</Link><span className="repo__opis"> · {c.sad_typ}{c.data_wyroku ? ` · ${dataPl(c.data_wyroku)}` : ""}</span></li>
                ))}
              </ul>
            </>
          )}
          {d.linie.length > 0 && (
            <>
              <h2 className="karta__tytul">Linie orzecznicze</h2>
              <ul className="lista-czysta repo-lista-bok">{d.linie.map((l) => <li key={l.id}><Link href={`/repo/linie/${l.id}`}>{l.tytul}</Link></li>)}</ul>
            </>
          )}
          {d.klauzule.length > 0 && (
            <>
              <h2 className="karta__tytul">Klauzule niedozwolone</h2>
              <ul className="lista-czysta repo-lista-bok">{d.klauzule.map((k) => <li key={k.id}><Link href={`/repo/klauzule/${k.id}`}>nr {k.numer}</Link><span className="repo__opis"> — {k.tresc}</span></li>)}</ul>
            </>
          )}
          <p className="repo-orz__stopka">
            <Link href="/repo/orzeczenia">Wykaz orzeczeń</Link> · <Link href="/repo/orzecznictwo">Drzewo orzecznictwa</Link> · <Link href="/repo">Repozytorium</Link>
          </p>
          <p className="konto__drobne">Źródło: {o.zrodlo || "baza Danaco LEX"}. Przed powołaniem w piśmie sprawdź treść w publikatorze.</p>
        </aside>
      </div>
    </section>
  );
}
