import type { Metadata } from "next";
import Link from "next/link";
import { Library, Scale, BookOpen, GitBranch, FileWarning, Search, FolderTree, Gavel } from "lucide-react";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo } from "@/lib/repo";
import { NaglowekRepo, Niedostepne } from "@/components/repo/Repo";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Repozytorium", robots: { index: false, follow: false } };

type Slowniki = { sady: { kod: string; nazwa: string; n: number }[]; branze_klauzul: { branza: string; n: number }[]; kodeksy_komentarzy: { kodeks: string; n: number }[] };

export default async function Strona() {
  const b = await bramkaRepozytorium("/repo");
  if (!b.ok) return b.element;
  const s = await repo<Slowniki>("/slowniki");
  if (!s.ok) return <Niedostepne kod={s.kod} />;
  const ZBIORY = [
    { ikona: FolderTree, nazwa: "Drzewo aktów", liczba: liczba(STAN_BAZY.akty), href: "/repo/drzewo", opis: "Cała baza w układzie katalogowym: publikator, rocznik, akt, a w akcie księgi i rozdziały." },
    { ikona: Gavel, nazwa: "Orzecznictwo według dziedzin", liczba: liczba(STAN_BAZY.orzeczenia), href: "/repo/orzecznictwo", opis: "Podział dziedzina prawa → rodzaj sądu → sąd, z przejściem do wykazu z filtrami." },
    { ikona: Library, nazwa: "Akty prawne", liczba: liczba(STAN_BAZY.akty), href: "/repo/akty", opis: "Ustawy, rozporządzenia, akty wykonawcze — z metryką, publikatorem i stanem obowiązywania." },
    { ikona: Scale, nazwa: "Orzecznictwo", liczba: liczba(STAN_BAZY.orzeczenia), href: "/repo/orzeczenia", opis: "SN, sądy powszechne, NSA i WSA, TK, KIO, interpretacje. Filtry po sądzie, dacie, treści i sygnaturze." },
    { ikona: BookOpen, nazwa: "Komentarze", liczba: liczba(STAN_BAZY.komentarze), href: "/repo/komentarze", opis: "Opracowania przypisane do artykułów kodeksów." },
    { ikona: GitBranch, nazwa: "Linie orzecznicze", liczba: liczba(STAN_BAZY.linie), href: "/repo/linie", opis: "Ustalone kierunki wykładni z listą orzeczeń, które je tworzą." },
    { ikona: FileWarning, nazwa: "Klauzule niedozwolone", liczba: "7 463", href: "/repo/klauzule", opis: "Rejestr klauzul z sygnaturą SOKiK, branżą i datą wpisu." },
  ];
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[]} tytul="Biblioteka prawa" lead={`Stan bazy na ${STAN_BAZY.data}. Przeglądanie nie zużywa limitu pytań.`} />
      <form action="/repo/orzeczenia" method="get" className="repo-szukaj" role="search">
        <label className="lx-pole__etykieta" htmlFor="repo-syg">Sygnatura albo słowa z treści orzeczenia</label>
        <div className="repo-szukaj__rzad">
          <input id="repo-syg" name="q" className="lx-pole__wejscie" placeholder="np. III CZP 42/04 albo: przedawnienie faktura" />
          <button type="submit" className="lx-btn lx-btn--glowny"><Search size={16} aria-hidden="true" /> Szukaj</button>
        </div>
      </form>
      <div className="siatka siatka--3 siatka--gora">
        {ZBIORY.map((z) => (
          <Link key={z.href} href={z.href} className="lx-karta repo__karta">
            <z.ikona size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
            <p className="repo__liczba">{z.liczba}</p>
            <h2 className="repo__nazwa">{z.nazwa}</h2>
            <p className="repo__opis">{z.opis}</p>
          </Link>
        ))}
        <Link href="/panel/zapisane" className="lx-karta repo__karta">
          <p className="repo__jednostka">Moje</p>
          <h2 className="repo__nazwa">Zapisane materiały</h2>
          <p className="repo__opis">Akty, przepisy i orzeczenia odłożone przyciskiem „Zapisz”.</p>
        </Link>
      </div>
      <h2 className="sekcja__tytul sekcja__tytul--maly">Orzecznictwo według sądów</h2>
      <ul className="lista-czysta repo-sady">
        {s.sady.filter((x) => x.n > 0).map((x) => (
          <li key={x.kod}><Link href={`/repo/orzeczenia?sad=${x.kod}`} className="lx-karta repo-sady__poz"><span className="repo-sady__nazwa">{x.nazwa}</span><span className="repo-sady__n">{liczba(x.n)}</span></Link></li>
        ))}
      </ul>
    </section>
  );
}
