import type { Metadata } from "next";
import Link from "next/link";
import { Library, Scale, BookOpen, GitBranch, FileWarning, Link2 } from "lucide-react";
import { STAN_BAZY, liczba } from "@/data/baza";
import { DOSTEP } from "@/data/cennik";

export const metadata: Metadata = {
  title: "Repozytorium prawa polskiego",
  description:
    `Akty prawne, orzecznictwo, komentarze, linie orzecznicze i klauzule niedozwolone ` +
    `w jednym miejscu: ${liczba(STAN_BAZY.orzeczenia)} orzeczeń i ${liczba(STAN_BAZY.artykuly)} ` +
    "jednostek redakcyjnych z metryką aktu i stanem obowiązywania.",
  alternates: { canonical: "https://danaco-lex.pl/repozytorium" },
};

const ZBIORY_REPO = [
  {
    ikona: Scale,
    nazwa: "Orzecznictwo",
    liczba: STAN_BAZY.orzeczenia,
    jednostka: "orzeczeń",
    opis:
      "Sąd Najwyższy, sądy apelacyjne, okręgowe i rejonowe, sądy administracyjne, " +
      "Krajowa Izba Odwoławcza oraz interpretacje podatkowe. Każde z treścią, " +
      "sygnaturą, datą i składem sądu.",
    href: "/orzecznictwo",
  },
  {
    ikona: Library,
    nazwa: "Akty prawne",
    liczba: STAN_BAZY.akty,
    jednostka: "aktów",
    opis:
      "Ustawy, rozporządzenia i akty wykonawcze wraz z publikatorem, datą wejścia " +
      "w życie i stanem obowiązywania — od obowiązującego po uchylony.",
    href: "/przepisy",
  },
  {
    ikona: BookOpen,
    nazwa: "Przepisy",
    liczba: STAN_BAZY.artykuly,
    jednostka: "jednostek redakcyjnych",
    opis:
      "Artykuły, paragrafy, ustępy i punkty w pełnym brzmieniu, każdy przypisany " +
      "do aktu i do wersji czasowej.",
    href: "/przepisy",
  },
  {
    ikona: FileWarning,
    nazwa: "Autotezy",
    liczba: STAN_BAZY.autotezy,
    jednostka: "autotez",
    opis:
      "Tezy wyprowadzone maszynowo z uzasadnień orzeczeń SN, SA i SO — dla orzeczeń, " +
      "które własnej tezy nie mają. Zawsze oznaczone jako opracowanie, nie jako " +
      "teza sądu.",
    href: "/orzecznictwo",
  },
  {
    ikona: BookOpen,
    nazwa: "Komentarze",
    liczba: STAN_BAZY.komentarze,
    jednostka: "komentarzy",
    opis: "Opracowania przypisane do konkretnych jednostek redakcyjnych.",
    href: "/komentarze",
  },
  {
    ikona: GitBranch,
    nazwa: "Linie orzecznicze",
    liczba: STAN_BAZY.linie,
    jednostka: "linii",
    opis:
      "Ustalone kierunki wykładni, spinające orzeczenia rozstrzygające to samo " +
      "zagadnienie — razem z rozbieżnościami.",
    href: "/orzecznictwo",
  },
];

export default function Strona() {
  return (
    <>
      <section className="hero hero--dokument">
        <div className="hero__pojemnik lx-pojemnik lx-pojemnik--szeroki">
          <div className="hero__tresc">
            <p className="hero__nad">Produkt · repozytorium</p>
            <h1 className="hero__tytul">
              Całe prawo<br />w <em>jednym miejscu</em>
            </h1>
            <p className="hero__lead">
              Akty prawne, orzecznictwo, komentarze i linie orzecznicze bez przeskakiwania
              między portalami. Każdy rekord z metryką: skąd pochodzi, od kiedy obowiązuje
              i co się z nim wiąże.
            </p>
            <div className="hero__cta">
              <Link href="/przepisy" className="btn-hero btn-hero--glowny">
                Wejdź w przepisy &rarr;
              </Link>
              <Link href="/o-bazie" className="btn-hero btn-hero--obrys">
                Pełny skład bazy
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Zbiory</p>
        <h2 className="sekcja__tytul">Co znajdziesz w repozytorium</h2>
        <p className="sekcja__lead">
          Liczby ze stanu bazy na {STAN_BAZY.data}. To pomiar, nie zapowiedź.
        </p>
        <div className="siatka siatka--3" style={{ marginTop: "2rem" }}>
          {ZBIORY_REPO.map((z) => (
            <div key={z.nazwa} className="lx-karta repo__karta">
              <z.ikona size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <p className="repo__liczba">{liczba(z.liczba)}</p>
              <p className="repo__jednostka">{z.jednostka}</p>
              <h3 className="repo__nazwa">{z.nazwa}</h3>
              <p className="repo__opis">{z.opis}</p>
              <Link href={z.href} className="cennik__odsylacz">Otwórz &rarr;</Link>
            </div>
          ))}
        </div>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Powiązania</p>
          <h2 className="sekcja__tytul">Najmocniejsze w tej bazie</h2>
          <p className="sekcja__lead">
            Repozytorium nie jest zbiorem osobnych dokumentów. Orzeczenia są przypisane do
            konkretnych jednostek redakcyjnych, a jednostki wiedzą, które orzeczenia ich
            dotyczą — stąd pytanie, na które trudno odpowiedzieć ręcznie:
            <strong> co sądy mówiły o tym artykule</strong>.
          </p>
          <div className="siatka siatka--3" style={{ marginTop: "1.75rem" }}>
            <div className="lx-karta repo__karta">
              <Link2 size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <h3 className="repo__nazwa">Orzeczenie &rarr; przepis</h3>
              <p className="repo__opis">
                Powiązania między orzeczeniami a jednostkami redakcyjnymi, na których
                się opierają. Wejście od strony artykułu daje orzecznictwo do niego.
              </p>
            </div>
            <div className="lx-karta repo__karta">
              <GitBranch size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <h3 className="repo__nazwa">Orzeczenie &rarr; orzeczenie</h3>
              <p className="repo__opis">
                Cytowania między orzeczeniami razem z wagą — widać, które rozstrzygnięcia
                są dla danego zagadnienia węzłowe.
              </p>
            </div>
            <div className="lx-karta repo__karta">
              <BookOpen size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <h3 className="repo__nazwa">Wersje czasowe</h3>
              <p className="repo__opis">
                Jednostka redakcyjna ma zapisany okres obowiązywania, więc da się czytać
                brzmienie na dzień zdarzenia, nie tylko dzisiejsze.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Dostęp</p>
        <h2 className="sekcja__tytul">Jak wejść do repozytorium</h2>
        <p className="sekcja__lead">{DOSTEP.probny} {DOSTEP.poProbnym}</p>
        <div className="hero__cta" style={{ marginTop: "1.5rem" }}>
          <Link href="/cennik" className="btn-hero btn-hero--glowny">Zobacz cennik &rarr;</Link>
          <Link href="/wyszukiwarka" className="btn-hero btn-hero--obrys">
            Drugi produkt: wyszukiwarka
          </Link>
        </div>
      </section>
    </>
  );
}
