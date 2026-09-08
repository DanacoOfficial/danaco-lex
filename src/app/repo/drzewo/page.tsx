import type { Metadata } from "next";
import Link from "next/link";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, dataPl, STATUS_KLASA, type Akt, type Galaz } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, StanAktu, Stronicowanie } from "@/components/repo/Repo";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Drzewo aktów", robots: { index: false, follow: false } };

type Poziom =
  | { poziom: "publikator"; galezie: Galaz[]; aktow_lacznie: number }
  | { poziom: "rocznik"; publikator: string; galezie: Galaz[] }
  | { poziom: "akt"; publikator: string; rocznik: string; razem: number; strona: number; na_strone: number; akty: Akt[] };

/**
 * Drzewo katalogowe całej bazy aktów: publikator → rocznik → akt (§ 6).
 * Poziom rozstrzyga usługa repozytorium, strona tylko rysuje gałęzie i ścieżkę
 * powrotu, żeby żaden poziom nie był ślepym zaułkiem.
 */
export default async function Strona({ searchParams }: { searchParams: Promise<{ publikator?: string; rocznik?: string; status?: string; strona?: string }> }) {
  const p = await searchParams;
  const pyt = new URLSearchParams();
  if (p.publikator) pyt.set("publikator", p.publikator);
  if (p.rocznik) pyt.set("rocznik", p.rocznik);
  if (p.status) pyt.set("status", p.status);
  const b = await bramkaRepozytorium(`/repo/drzewo${pyt.size ? "?" + pyt.toString() : ""}`);
  if (!b.ok) return b.element;

  const d = await repo<Poziom>("/drzewo", { publikator: p.publikator, rocznik: p.rocznik, status: p.status, strona: p.strona });
  if (!d.ok) return <Niedostepne kod={d.kod} />;

  const sciezka: { href?: string; nazwa: string }[] = [{ href: "/repo/drzewo", nazwa: "Drzewo aktów" }];
  if (p.publikator) sciezka.push({ href: `/repo/drzewo?publikator=${encodeURIComponent(p.publikator)}`, nazwa: p.publikator });
  if (p.rocznik) sciezka.push({ nazwa: `rocznik ${p.rocznik}` });

  if (d.poziom === "akt") {
    const baza = `/repo/drzewo?publikator=${encodeURIComponent(d.publikator)}&rocznik=${encodeURIComponent(d.rocznik)}`;
    return (
      <section className="sekcja lx-pojemnik">
        <NaglowekRepo sciezka={sciezka} tytul={`${d.publikator}, rocznik ${d.rocznik}`} lead={`${liczba(d.razem)} aktów w tym roczniku. Nazwy pełne, bez skrótów.`} />
        <ol className="lista-czysta repo-drzewo__akty">
          {d.akty.map((a) => (
            <li key={a.skrot} className="repo-drzewo__akt">
              <Link href={`/repo/akty/${adresAktu(a.skrot)}`}>
                <span className="repo-drzewo__nazwa">{a.nazwa}</span>
                <span className="repo-drzewo__metryka">
                  {a.publikator || ""}
                  {a.wejscie_w_zycie ? ` · w życie ${dataPl(a.wejscie_w_zycie)}` : ""}
                  {a.jednostek ? ` · ${liczba(a.jednostek)} jednostek` : ""}
                </span>
              </Link>
              <StanAktu grupa={a.status_grupa} surowy={a.status} klasa={`${STATUS_KLASA[a.status_grupa] || "lx-stan"} lx-stan--maly`} />
            </li>
          ))}
        </ol>
        <Stronicowanie razem={d.razem} strona={d.strona} naStrone={d.na_strone} baza={baza} />
      </section>
    );
  }

  const rocznik = d.poziom === "rocznik";
  const tytul = rocznik ? d.publikator : "Drzewo aktów prawnych";
  const lead = rocznik
    ? "Roczniki publikatora. Wybierz rok, żeby zobaczyć akty."
    : `Cała baza aktów w układzie katalogowym: ${liczba(d.aktow_lacznie)} pozycji w trzech publikatorach.`;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={sciezka} tytul={tytul} lead={lead} />
      <ul className="lista-czysta repo-drzewo">
        {d.galezie.map((g) => {
          const adres = rocznik
            ? `/repo/drzewo?publikator=${encodeURIComponent(d.publikator)}&rocznik=${encodeURIComponent(g.nazwa)}`
            : `/repo/drzewo?publikator=${encodeURIComponent(g.nazwa)}`;
          return (
            <li key={g.nazwa}>
              <Link href={adres} className="lx-karta repo-drzewo__galaz">
                <span className="repo-drzewo__galaz-nazwa">{rocznik ? `Rocznik ${g.nazwa}` : g.nazwa}</span>
                <span className="repo-drzewo__galaz-n">{liczba(g.aktow || 0)} aktów</span>
              </Link>
            </li>
          );
        })}
      </ul>
      <p className="konto__drobne">
        Drzewo obejmuje całą bazę. Szukanie po nazwie albo publikatorze prowadzi przez <Link href="/repo/akty">wykaz aktów</Link>.
      </p>
    </section>
  );
}
