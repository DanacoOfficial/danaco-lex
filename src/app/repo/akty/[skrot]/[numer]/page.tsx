import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, dataPl, STATUS_KLASA, type Akt, type OrzeczenieSkrot, type Komentarz } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, StanAktu, ListaOrzeczen } from "@/components/repo/Repo";
import Zapisz from "@/components/repo/Zapisz";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Jednostka redakcyjna", robots: { index: false, follow: false } };

type Odp = {
  akt: Akt;
  jednostka: { numer: string; oznaczenie: string; tytul: string | null; tekst: string; pozycja: number; uchylony: boolean };
  poprzednia: { numer: string; oznaczenie: string; tytul: string | null } | null;
  nastepna: { numer: string; oznaczenie: string; tytul: string | null } | null;
  orzeczenia: { razem: number; lista: OrzeczenieSkrot[] };
  komentarze: Komentarz[];
};

export default async function Strona({ params }: { params: Promise<{ skrot: string; numer: string }> }) {
  const { skrot, numer } = await params;
  const b = await bramkaRepozytorium(`/repo/akty/${skrot}/${numer}`);
  if (!b.ok) return b.element;
  const d = await repo<Odp>(`/akty/${encodeURIComponent(decodeURIComponent(skrot))}/${encodeURIComponent(decodeURIComponent(numer))}`);
  if (!d.ok) return d.kod === "brak_aktu" || d.kod === "brak_jednostki" ? notFound() : <Niedostepne kod={d.kod} />;
  const a = d.akt, j = d.jednostka;
  const hrefAktu = `/repo/akty/${adresAktu(a.skrot)}`;
  const href = `${hrefAktu}/${encodeURIComponent(j.numer)}`;
  const akapity = (j.tekst || "").split(/\n{2,}|\r?\n(?=§|\d+\.|[a-z]\))/).map((x) => x.trim()).filter(Boolean);
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo
        sciezka={[{ href: "/repo/akty", nazwa: "Akty prawne" }, { href: hrefAktu, nazwa: a.skrot }, { nazwa: j.oznaczenie || `art. ${j.numer}` }]}
        tytul={<><span className="repo-jednostka__ozn">{j.oznaczenie || `art. ${j.numer} ${a.skrot}`}</span>{j.tytul && j.tytul !== "Uchylony" ? <><br />{j.tytul}</> : null}</>}
        narzedzia={<Zapisz rodzaj="przepis" klucz={`${a.skrot}/${j.numer}`} tytul={`${j.oznaczenie || `art. ${j.numer} ${a.skrot}`}${j.tytul ? " — " + j.tytul : ""}`} href={href} />}
      >
        <p className="repo-jednostka__akt">
          <Link href={hrefAktu}>{a.nazwa}</Link> · <StanAktu grupa={a.status_grupa} surowy={a.status} klasa={`${STATUS_KLASA[a.status_grupa] || "lx-stan"} lx-stan--maly`} />
          {a.wersja_od ? <span className="lx-zeton-daty"> brzmienie od {dataPl(a.wersja_od)}{a.wersja_do ? ` do ${dataPl(a.wersja_do)}` : ""}</span> : null}
        </p>
      </NaglowekRepo>

      <div className="repo-dwie">
        <article className={`lx-jednostka ${j.uchylony ? "lx-jednostka--uchylona" : ""} repo-jednostka`}>
          <p className="lx-jednostka__oznaczenie">{j.oznaczenie || `art. ${j.numer}`}</p>
          <div className="lx-jednostka__tresc repo-jednostka__tekst">
            {akapity.length > 1 ? akapity.map((x, i) => <p key={i}>{x}</p>) : <p>{j.tekst}</p>}
          </div>
          <nav className="repo-jednostka__sasiedzi" aria-label="Sąsiednie jednostki">
            {d.poprzednia ? <Link href={`${hrefAktu}/${encodeURIComponent(d.poprzednia.numer)}`}>&larr; {d.poprzednia.oznaczenie}</Link> : <span />}
            {d.nastepna ? <Link href={`${hrefAktu}/${encodeURIComponent(d.nastepna.numer)}`}>{d.nastepna.oznaczenie} &rarr;</Link> : <span />}
          </nav>
        </article>
        <aside className="repo-bok">
          <h2 className="karta__tytul">Co sądy mówiły o tej jednostce</h2>
          <p className="repo__opis">{liczba(d.orzeczenia.razem)} powiązanych orzeczeń. Poniżej 30 najnowszych; więcej przez wyszukiwarkę.</p>
          {d.komentarze.length > 0 && (
            <>
              <h3 className="karta__tytul">Komentarze</h3>
              <ul className="lista-czysta repo-komentarze">
                {d.komentarze.map((k) => (
                  <li key={k.id}><Link href={`/repo/komentarze/${k.id}`}>{k.autor || "Komentarz"}{k.rok_wydania ? ` (${k.rok_wydania})` : ""}</Link>{k.publikacja ? <span className="repo__opis"> — {k.publikacja}</span> : null}</li>
                ))}
              </ul>
            </>
          )}
        </aside>
      </div>
      <h2 className="sekcja__tytul sekcja__tytul--maly">Orzeczenia do {j.oznaczenie || `art. ${j.numer} ${a.skrot}`}</h2>
      <ListaOrzeczen orzeczenia={d.orzeczenia.lista} pusta="Baza nie ma orzeczeń przypisanych do tej jednostki." />
    </section>
  );
}
