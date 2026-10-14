import type { Metadata } from "next";
import Link from "next/link";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import { STAN_BAZY, liczba } from "@/data/baza";
import { PRO, OKRES_PROBNY_DNI } from "@/data/cennik";

export const metadata: Metadata = {
  title: "Dla mediów",
  description: "Materiały prasowe Danaco LEX: czym jest serwis, liczby bazy, zasada źródła, znak i kontakt.",
  alternates: { canonical: "https://danaco-lex.pl/dla-mediow" },
  openGraph: {
    title: "Dla mediów",
    description: "Materiały prasowe Danaco LEX: czym jest serwis, liczby bazy, zasada źródła, znak i kontakt.",
    url: "https://danaco-lex.pl/dla-mediow",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const LICZBY = [
  [liczba(STAN_BAZY.orzeczenia), "orzeczeń SN, sądów powszechnych, NSA, WSA, TK i KIO"],
  [liczba(STAN_BAZY.artykuly), "artykułów aktów prawnych"],
  [liczba(STAN_BAZY.akty), "aktów prawnych z metryką"],
  [liczba(STAN_BAZY.autotezy), "autotez — tez wyprowadzonych maszynowo, oznaczonych jako opracowanie"],
  ["7 463", "klauzul niedozwolonych z rejestru UOKiK"],
  [liczba(STAN_BAZY.linie), "linii orzeczniczych"],
];

export default function Strona() {
  return (
    <>
      <HeroPodstrony nadtytul="Dla mediów" tytul="Materiały" wyrozniony="prasowe" lead={<>Danaco LEX to baza polskiego prawa z wyszukiwarką, w której użytkownik nie układa zapytań: pisze zwykłym zdaniem, a system dobiera frazy, wykonuje zapytania i wraca z materiałem, w którym każde zdanie ma źródło.</>} dzialania={[{ href: "/kontakt", nazwa: <>Kontakt dla mediów &rarr;</>, glowne: true }, { href: "/o-nas", nazwa: "O projekcie" }]} />
      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">W jednym akapicie</p>
        <h2 className="sekcja__tytul">Opis do cytowania</h2>
        <blockquote className="lx-karta repo-teza"><p className="repo-teza__tresc">Danaco LEX (danaco-lex.pl) udostępnia repozytorium polskiego prawa — {liczba(STAN_BAZY.orzeczenia)} orzeczeń i {liczba(STAN_BAZY.artykuly)} przepisów — oraz wyszukiwarkę, która sama układa i wykonuje zapytania w bazie na podstawie pytania zadanego zwykłym zdaniem. Każde zdanie odpowiedzi ma wskazane źródło: artykuł albo sygnaturę wyroku; zdanie bez źródła nie jest pokazywane. Serwis prowadzi Danaco Holding Group; dostęp: {OKRES_PROBNY_DNI} dni bezpłatnie, potem pakiet {PRO.nazwa} za {PRO.cena} miesięcznie.</p></blockquote>
      </section>
      <section className="sekcja sekcja--tlo"><div className="lx-pojemnik">
        <p className="sekcja__nad">Liczby</p>
        <h2 className="sekcja__tytul">Stan bazy na {STAN_BAZY.data}</h2>
        <dl className="liczby liczby--szeroko">{LICZBY.map(([n, o]) => <div key={o}><dt>{n}</dt><dd>{o}</dd></div>)}</dl>
        <p className="konto__drobne">Liczby pochodzą z pomiaru bazy i są aktualizowane wraz z nią. Bieżący stan: <Link href="/o-bazie">co jest w bazie</Link> i <Link href="/aktualnosc">aktualność danych</Link>.</p>
      </div></section>
      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Zasady, o które warto pytać</p>
        <div className="siatka siatka--3">
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Źródło przy każdym zdaniu</h3><p className="repo__opis">Wyszukiwarka nie ma prawa podać sygnatury spoza wyniku wyszukiwania. Zdanie bez źródła nie trafia na ekran. To ograniczenie architektoniczne, nie obietnica.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Pełna lista sprawdzonych zapytań</h3><p className="repo__opis">Użytkownik widzi zapytania wykonane w jego imieniu i liczbę trafień — także to, czego nie sprawdzono.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Nie porada prawna</h3><p className="repo__opis">Serwis podaje przepisy i wyroki i nie zastępuje adwokata ani radcy prawnego. Mówimy o tym na każdej stronie.</p></div>
        </div>
        <h2 className="sekcja__tytul sekcja__tytul--maly">Znak i zasady użycia</h2>
        <p className="repo__opis">Znak Danaco LEX w wersji poziomej i sygnet są do pobrania jako pliki SVG: <a href="/znak-poziomy.svg" download>znak poziomy</a>, <a href="/znak-poziomy-na-ciemnym.svg" download>na ciemnym tle</a>. Nie zmieniamy proporcji, barw ani pola ochronnego; nazwę zapisujemy „Danaco LEX”.</p>
        <p className="repo__opis">Kontakt dla mediów: <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a> (odpowiadamy w dni robocze).</p>
      </section>
    </>
  );
}
