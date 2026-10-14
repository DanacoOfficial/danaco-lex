import type { Metadata } from "next";
import Link from "next/link";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import { PenLine, SearchCode, Database, Quote, Route, ShieldAlert } from "lucide-react";
import { STAN_BAZY, liczba } from "@/data/baza";
import { DOSTEP } from "@/data/cennik";

export const metadata: Metadata = {
  title: "Inteligentna wyszukiwarka prawa",
  description:
    "Napisz zwykłym zdaniem, czego potrzebujesz. Wyszukiwarka dobiera frazy, wykonuje " +
    "zapytania w bazie i wraca z przepisami i orzecznictwem — każde zdanie odpowiedzi " +
    "ze wskazaniem artykułu albo sygnatury.",
  alternates: { canonical: "https://danaco-lex.pl/wyszukiwarka" },
  openGraph: {
    title: "Inteligentna wyszukiwarka prawa",
    description: "Napisz zwykłym zdaniem, czego potrzebujesz. Wyszukiwarka dobiera frazy, wykonuje " +
    "zapytania w bazie i wraca z przepisami i orzecznictwem — każde zdanie odpowiedzi " +
    "ze wskazaniem artykułu albo sygnatury.",
    url: "https://danaco-lex.pl/wyszukiwarka",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const KROKI = [
  {
    ikona: PenLine,
    nr: "1",
    tytul: "Piszesz zwykłym zdaniem",
    tresc:
      "Bez operatorów, bez cudzysłowów, bez znajomości nazw aktów. Opisujesz problem " +
      "tak, jak opisałbyś go drugiemu człowiekowi.",
  },
  {
    ikona: SearchCode,
    nr: "2",
    tytul: "Wyszukiwarka układa zapytania",
    tresc:
      "Wyszukiwarka rozpoznaje zagadnienie i dobiera frazy — zwykle od czterech do siedmiu. " +
      "Nietrafione przeformułowuje i próbuje inaczej.",
  },
  {
    ikona: Database,
    nr: "3",
    tytul: "Wykonuje je w bazie",
    tresc:
      "Przepisy, orzecznictwo, komentarze i linie orzecznicze — pełnotekstowo " +
      "i znaczeniowo. Widzisz pełną listę tego, o co pytała i ile znalazła.",
  },
  {
    ikona: Quote,
    nr: "4",
    tytul: "Dostajesz materiał ze źródłem",
    tresc:
      "Każde zdanie wskazuje artykuł albo sygnaturę wyroku. Zdanie bez " +
      "źródła nie trafia na ekran.",
  },
];

export default function Strona() {
  return (
    <>
      <HeroPodstrony
        nadtytul="Produkt · wyszukiwarka"
        tytul="Pracę wyszukiwawczą"
        wyrozniony="robi za Ciebie wyszukiwarka"
        lead={<>Różnica wobec zwykłej wyszukiwarki jest jedna: nie Ty układasz zapytania.
              Opisujesz, czego potrzebujesz, a resztę — dobór fraz, przejście po wynikach
              i zwięzłe omówienie ze wskazaniem źródeł — wykonuje wyszukiwarka.</>}
        dzialania={[
          { href: "/szukaj", nazwa: <>Otwórz wyszukiwarkę &rarr;</>, glowne: true },
          { href: "/przewodniki", nazwa: <>Jak pytać, żeby znaleźć</>, glowne: false },
        ]}
      />

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Zasada działania</p>
        <h2 className="sekcja__tytul">Cztery kroki, jedno pytanie</h2>
        <p className="sekcja__lead">
          Jedno pytanie to zwykle od czterech do siedmiu zapytań w bazie liczącej{" "}
          {liczba(STAN_BAZY.orzeczenia)} orzeczeń.
        </p>
        <div className="siatka siatka--4 siatka--gora">
          {KROKI.map((k) => (
            <div key={k.nr} className="lx-karta repo__karta">
              <k.ikona size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <p className="repo__jednostka">Krok {k.nr}</p>
              <h3 className="repo__nazwa">{k.tytul}</h3>
              <p className="repo__opis">{k.tresc}</p>
            </div>
          ))}
        </div>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Czego nie zobaczysz w innych wyszukiwarkach</p>
          <h2 className="sekcja__tytul">Źródło i lista sprawdzonych zapytań</h2>
          <div className="siatka siatka--2 siatka--gora">
            <div className="lx-karta repo__karta">
              <Quote size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <h3 className="repo__nazwa">Źródło przy każdym zdaniu</h3>
              <p className="repo__opis">
                Każde zdanie niosące twierdzenie o prawie ma wskazany artykuł
                albo sygnaturę, z której wynika. Zdanie bez źródła nie trafia na ekran — również wtedy, gdy wyszukiwarka chciałaby
                je napisać.
              </p>
            </div>
            <div className="lx-karta repo__karta">
              <Route size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
              <h3 className="repo__nazwa">Pełna lista sprawdzonych zapytań</h3>
              <p className="repo__opis">
                Widzisz listę zapytań, które faktycznie padły w bazie, i liczbę trafień
                każdego. Bez tego nie wiedziałbyś, czego <em>nie</em> sprawdzono — a to
                przy pracy na źródłach jest ważniejsze od samej odpowiedzi.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Granice</p>
        <h2 className="sekcja__tytul">Czego wyszukiwarka nie robi</h2>
        <div className="lx-karta repo__karta repo__karta--waska">
          <ShieldAlert size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
          <p className="repo__opis">
            Nie rozstrzyga sprawy, nie udziela porady prawnej i nie zastępuje adwokata ani
            radcy prawnego. Nie twierdzi też niczego o prawie bez wskazania artykułu — jeśli baza czegoś nie potwierdza, mówi wprost, że nie znalazła.
          </p>
          <Link href="/granice" className="cennik__odsylacz">Czego nie robimy &rarr;</Link>
        </div>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Dostęp</p>
          <h2 className="sekcja__tytul">Jak zacząć</h2>
          <p className="sekcja__lead">Wyszukiwarka jest dostępna po założeniu konta — wystarczy adres e-mail, bez hasła. Zasady dostępu i cena są w cenniku.</p>
          <div className="hero__cta sekcja__cta">
            <Link href="/cennik" className="btn-hero btn-hero--glowny">Zobacz cennik &rarr;</Link>
            <Link href="/repozytorium" className="btn-hero btn-hero--obrys">
              Drugi produkt: biblioteka
            </Link>
          </div>
        </div>
      </section>
    </>
  );
}
