import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, dataPl, STATUS_KLASA, type Akt, type Jednostka } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, StanAktu } from "@/components/repo/Repo";
import Zapisz from "@/components/repo/Zapisz";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Akt prawny", robots: { index: false, follow: false } };

export default async function Strona({ params }: { params: Promise<{ skrot: string }> }) {
  const { skrot } = await params;
  const b = await bramkaRepozytorium(`/repo/akty/${skrot}`);
  if (!b.ok) return b.element;
  const d = await repo<{ akt: Akt; jednostki: Jednostka[]; komentarze: number; orzeczen: number }>(`/akty/${encodeURIComponent(decodeURIComponent(skrot))}`);
  if (!d.ok) return d.kod === "brak_aktu" ? notFound() : <Niedostepne kod={d.kod} />;
  const a = d.akt;
  const href = `/repo/akty/${adresAktu(a.skrot)}`;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo
        sciezka={[{ href: "/repo/akty", nazwa: "Akty prawne" }, { nazwa: a.skrot }]}
        tytul={a.nazwa}
        narzedzia={<Zapisz rodzaj="akt" klucz={a.skrot} tytul={a.nazwa} href={href} />}
      >
        <dl className="repo-metryka">
          <div><dt>Skrót</dt><dd className="tabela__data">{a.skrot}</dd></div>
          {a.publikator && <div><dt>Publikator</dt><dd>{a.publikator}</dd></div>}
          {a.data_aktu && <div><dt>Data aktu</dt><dd>{dataPl(a.data_aktu)}</dd></div>}
          {a.wejscie_w_zycie && <div><dt>Wejście w życie</dt><dd>{dataPl(a.wejscie_w_zycie)}</dd></div>}
          {a.wersja_od && <div><dt>Brzmienie od</dt><dd>{dataPl(a.wersja_od)}{a.wersja_do ? ` do ${dataPl(a.wersja_do)}` : " (aktualne)"}</dd></div>}
          <div><dt>Stan</dt><dd><StanAktu grupa={a.status_grupa} surowy={a.status} klasa={STATUS_KLASA[a.status_grupa] || "lx-stan"} /></dd></div>
          <div><dt>Jednostek</dt><dd>{liczba(d.jednostki.length)}</dd></div>
          <div><dt>Powiązań z orzeczeniami</dt><dd>{liczba(d.orzeczen)}</dd></div>
          {d.komentarze > 0 && <div><dt>Komentarzy</dt><dd><Link href={`/repo/komentarze?kodeks=${a.skrot}`}>{liczba(d.komentarze)}</Link></dd></div>}
        </dl>
      </NaglowekRepo>
      {d.jednostki.length === 0 ? (
        <p className="repo__opis">Ten akt nie ma w bazie rozbioru na jednostki redakcyjne — jest znany z metryki i powiązań.</p>
      ) : (
        <ol className="lista-czysta repo-spis">
          {d.jednostki.map((j) => (
            <li key={j.numer + j.pozycja} className={j.uchylony ? "repo-spis__poz repo-spis__poz--uchylona" : "repo-spis__poz"}>
              <Link href={`${href}/${encodeURIComponent(j.numer)}`}>
                <span className="repo-spis__ozn">{j.oznaczenie || `art. ${j.numer}`}</span>
                <span className="repo-spis__tytul">{j.tytul || ""}</span>
              </Link>
            </li>
          ))}
        </ol>
      )}
    </section>
  );
}
