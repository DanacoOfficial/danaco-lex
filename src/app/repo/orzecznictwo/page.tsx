import type { Metadata } from "next";
import Link from "next/link";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, SADY_NAZWY, type Galaz } from "@/lib/repo";
import { NaglowekRepo, Niedostepne } from "@/components/repo/Repo";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Drzewo orzecznictwa", robots: { index: false, follow: false } };

type Poziom =
  | { poziom: "dziedzina"; galezie: Galaz[]; orzeczen_lacznie: number }
  | { poziom: "rodzaj_sadu"; dziedzina: string; galezie: Galaz[] }
  | { poziom: "sad"; dziedzina: string; sad_typ: string; galezie: Galaz[] };

const NAZWY_DZIEDZIN: Record<string, string> = {
  administracyjne: "Prawo administracyjne", podatkowe: "Prawo podatkowe", cywilne: "Prawo cywilne",
  karne: "Prawo karne", ubezpieczen: "Ubezpieczenia społeczne", gospodarcze: "Prawo gospodarcze",
  pracy: "Prawo pracy", "kontrola-nadzwyczajna": "Kontrola nadzwyczajna", dyscyplinarne: "Sprawy dyscyplinarne",
  "zagadnienia-prawne": "Zagadnienia prawne",
};

/**
 * Orzecznictwo w podziale dziedzina prawa → rodzaj sądu → sąd (§ 6), nigdy
 * jedna wielka tabela. Gałąź „Bez przypisanej dziedziny” jest prawdziwym
 * stanem bazy — 2,1 mln orzeczeń nie ma wypełnionej dziedziny.
 */
export default async function Strona({ searchParams }: { searchParams: Promise<{ dziedzina?: string; sad_typ?: string }> }) {
  const p = await searchParams;
  const pyt = new URLSearchParams();
  if (p.dziedzina) pyt.set("dziedzina", p.dziedzina);
  if (p.sad_typ) pyt.set("sad_typ", p.sad_typ);
  const b = await bramkaRepozytorium(`/repo/orzecznictwo${pyt.size ? "?" + pyt.toString() : ""}`);
  if (!b.ok) return b.element;

  const d = await repo<Poziom>("/drzewo-orzecznictwa", { dziedzina: p.dziedzina, sad_typ: p.sad_typ });
  if (!d.ok) return <Niedostepne kod={d.kod} />;

  const sciezka: { href?: string; nazwa: string }[] = [{ href: "/repo/orzecznictwo", nazwa: "Orzecznictwo według dziedzin" }];
  if (p.dziedzina) sciezka.push({ href: `/repo/orzecznictwo?dziedzina=${encodeURIComponent(p.dziedzina)}`, nazwa: NAZWY_DZIEDZIN[p.dziedzina] || p.dziedzina });
  if (p.sad_typ) sciezka.push({ nazwa: SADY_NAZWY[p.sad_typ] || p.sad_typ });

  if (d.poziom === "sad") {
    return (
      <section className="sekcja lx-pojemnik">
        <NaglowekRepo
          sciezka={sciezka}
          tytul={SADY_NAZWY[d.sad_typ] || d.sad_typ}
          lead={`${NAZWY_DZIEDZIN[d.dziedzina] || d.dziedzina}: ${liczba(d.galezie.length)} sądów tego rodzaju z orzeczeniami w bazie.`}
        />
        <ul className="lista-czysta repo-drzewo">
          {d.galezie.map((g) => (
            <li key={g.nazwa}>
              <Link href={`/repo/orzeczenia?sad=${encodeURIComponent(d.sad_typ)}&q=${encodeURIComponent(g.nazwa)}`} className="lx-karta repo-drzewo__galaz">
                <span className="repo-drzewo__galaz-nazwa">{g.nazwa}</span>
                <span className="repo-drzewo__galaz-n">{liczba(g.orzeczen || 0)} orzeczeń</span>
              </Link>
            </li>
          ))}
        </ul>
        <p className="konto__drobne">
          Wykaz otwiera się z filtrem rodzaju sądu; nazwa sądu trafia do pola treści, bo usługa
          repozytorium nie ma osobnego filtru po konkretnym sądzie.
        </p>
      </section>
    );
  }

  const wDziedzinie = d.poziom === "rodzaj_sadu";
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo
        sciezka={sciezka}
        tytul={wDziedzinie ? NAZWY_DZIEDZIN[d.dziedzina] || d.dziedzina : "Orzecznictwo według dziedzin"}
        lead={wDziedzinie ? "Rodzaje sądów w tej dziedzinie. Wybierz rodzaj, żeby zejść do konkretnych sądów." : `Cała baza orzecznictwa w podziale na dziedziny: ${liczba(d.orzeczen_lacznie)} orzeczeń.`}
      />
      <ul className="lista-czysta repo-drzewo">
        {d.galezie.map((g) => {
          const adres = wDziedzinie
            ? `/repo/orzecznictwo?dziedzina=${encodeURIComponent(d.dziedzina)}&sad_typ=${encodeURIComponent(g.nazwa)}`
            : `/repo/orzecznictwo?dziedzina=${encodeURIComponent(g.nazwa)}`;
          return (
            <li key={g.nazwa}>
              <Link href={adres} className="lx-karta repo-drzewo__galaz">
                <span className="repo-drzewo__galaz-nazwa">{wDziedzinie ? SADY_NAZWY[g.nazwa] || g.nazwa : NAZWY_DZIEDZIN[g.nazwa] || g.nazwa}</span>
                <span className="repo-drzewo__galaz-n">{liczba(g.orzeczen || 0)} orzeczeń</span>
              </Link>
            </li>
          );
        })}
      </ul>
      <p className="konto__drobne">
        Filtry po sygnaturze, dacie i treści działają w <Link href="/repo/orzeczenia">wykazie orzeczeń</Link>.
      </p>
    </section>
  );
}
