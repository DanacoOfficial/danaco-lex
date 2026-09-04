import type { Metadata } from "next";
import Link from "next/link";
import { Check, X } from "lucide-react";
import { PRO, DOSTEP, OKRES_PROBNY_DNI } from "@/data/cennik";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Cennik",
  description:
    `Pakiet Pro — ${PRO.cena} miesięcznie: repozytorium polskiego prawa bez ograniczeń ` +
    `i inteligentne wyszukiwanie z limitem kredytów. Pierwsze ${OKRES_PROBNY_DNI} dni bezpłatnie.`,
  alternates: { canonical: "https://danaco-lex.pl/cennik" },
};

const CO_JEST_OTWARTE = [
  "Strony zagadnień i słownik pojęć",
  "Opisy tego, co jest w bazie i skąd pochodzi",
  "Metodyka wyszukiwania i granice systemu",
  "Dokumentacja oraz opis API dla instytucji",
  "Wszystkie dokumenty prawne serwisu",
];

export default function Strona() {
  return (
    <>
      <section className="hero hero--dokument">
        <div className="hero__pojemnik lx-pojemnik lx-pojemnik--szeroki">
          <div className="hero__tresc">
            <p className="hero__nad">Cennik</p>
            <h1 className="hero__tytul">
              Jeden pakiet.<br />Bez <em>widełek</em>
            </h1>
            <p className="hero__lead">
              Repozytorium polskiego prawa i wyszukiwarka, która układa zapytania za Ciebie.
              {" "}{DOSTEP.krotko}. Jednorazowej opłaty aktywacyjnej nie ma, umowy na czas
              określony nie ma.
            </p>
            <div className="hero__cta">
              <Link href="/rejestracja" className="btn-hero btn-hero--glowny">
                Wypróbuj {OKRES_PROBNY_DNI} dni &rarr;
              </Link>
              <Link href="/wyszukiwarka" className="btn-hero btn-hero--obrys">
                Zobacz, jak działa wyszukiwarka
              </Link>
            </div>
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik" id="pakiet">
        <p className="sekcja__nad">Pakiet</p>
        <h2 className="sekcja__tytul">{PRO.nazwa}</h2>
        <p className="sekcja__lead">{PRO.opis}</p>

        <div className="cennik">
          <div className="cennik__karta lx-karta">
            <p className="cennik__nazwa">{PRO.nazwa}</p>
            <p className="cennik__cena">
              {PRO.cena}
              <span className="cennik__okres"> / {PRO.okres}</span>
            </p>
            <p className="cennik__probny">
              Pierwsze {OKRES_PROBNY_DNI} dni bezpłatnie
            </p>
            <ul className="cennik__lista">
              {PRO.zawiera.map((p) => (
                <li key={p} className="cennik__poz">
                  <Check size={16} strokeWidth={2.5} aria-hidden="true" className="cennik__tak" />
                  <span>{p}</span>
                </li>
              ))}
              {PRO.pozaZakresem.map((p) => (
                <li key={p} className="cennik__poz cennik__poz--nie">
                  <X size={16} strokeWidth={2.5} aria-hidden="true" className="cennik__nie" />
                  <span>{p}</span>
                </li>
              ))}
            </ul>
            <Link href="/rejestracja" className="btn-hero btn-hero--glowny cennik__akcja">
              Zacznij {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;
            </Link>
            <p className="cennik__drobne">
              Rezygnacja w każdej chwili z panelu. Rozliczenie miesięczne, bez okresu
              wypowiedzenia.
            </p>
          </div>

          <div className="cennik__obok">
            <div className="lx-karta">
              <h3 className="cennik__pod-tyt">Co obejmuje repozytorium</h3>
              <p className="cennik__pod-tresc">
                {liczba(STAN_BAZY.orzeczenia)} orzeczeń, {liczba(STAN_BAZY.artykuly)} jednostek
                redakcyjnych z {liczba(STAN_BAZY.akty)} aktów prawnych,{" "}
                {liczba(STAN_BAZY.autotezy)} autotez, {liczba(STAN_BAZY.komentarze)} komentarzy
                i {liczba(STAN_BAZY.linie)} linii orzeczniczych. Stan na {STAN_BAZY.data}.
              </p>
              <Link href="/o-bazie" className="cennik__odsylacz">Pełny skład bazy &rarr;</Link>
            </div>
            <div className="lx-karta">
              <h3 className="cennik__pod-tyt">Czym są kredyty</h3>
              <p className="cennik__pod-tresc">
                Przeglądanie repozytorium jest bez ograniczeń. Kredyt zużywa jedno
                inteligentne wyszukiwanie — bieg modelu, który dobiera frazy, wykonuje
                zapytania w bazie i składa odpowiedź z kotwicami. Nieudany bieg nie zabiera
                kredytu.
              </p>
              <Link href="/metodyka" className="cennik__odsylacz">Metodyka wyszukiwania &rarr;</Link>
            </div>
          </div>
        </div>
      </section>

      <section className="sekcja sekcja--tlo" id="otwarte">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Bez konta</p>
          <h2 className="sekcja__tytul">Co zostaje otwarte</h2>
          <p className="sekcja__lead">
            {DOSTEP.poProbnym}
          </p>
          <ul className="cennik__otwarte">
            {CO_JEST_OTWARTE.map((p) => (
              <li key={p}>
                <Check size={16} strokeWidth={2.5} aria-hidden="true" className="cennik__tak" />
                <span>{p}</span>
              </li>
            ))}
          </ul>
        </div>
      </section>

      <section className="sekcja lx-pojemnik" id="pytania">
        <p className="sekcja__nad">Pytania o opłaty</p>
        <h2 className="sekcja__tytul">Zanim zapłacisz</h2>
        <dl className="cennik__faq">
          <dt>Czy potrzebna jest karta, żeby zacząć?</dt>
          <dd>
            Nie. {OKRES_PROBNY_DNI} dni bezpłatnego dostępu otwiera samo potwierdzenie
            adresu poczty. O sposób płatności pytamy dopiero wtedy, gdy zdecydujesz się
            na pakiet.
          </dd>
          <dt>Co się dzieje po {OKRES_PROBNY_DNI} dniach?</dt>
          <dd>
            Repozytorium i wyszukiwarka przestają być dostępne, a konto zostaje. Zapisane
            akty i historia wyszukiwań czekają na wypadek, gdybyś wrócił.
          </dd>
          <dt>Czy to jest porada prawna?</dt>
          <dd>
            Nie. Serwis podaje materiał źródłowy ze wskazaniem jednostki redakcyjnej albo
            sygnatury. Nie rozstrzyga sprawy, nie udziela porady i nie zastępuje adwokata
            ani radcy prawnego. Zob. <Link href="/granice">granice systemu</Link>.
          </dd>
          <dt>Czy da się kupić dostęp dla zespołu?</dt>
          <dd>
            Licencja dla kancelarii, firmy albo uczelni ustalana jest indywidualnie —
            napisz przez <Link href="/kontakt">kontakt</Link>.
          </dd>
        </dl>
      </section>

      <section className="cta-pas">
        <div className="lx-pojemnik cta-pas__tresc">
          <h2 className="cta-pas__tytul">
            {liczba(STAN_BAZY.orzeczenia)} orzeczeń. Zacznij od jednego pytania.
          </h2>
          <p className="cta-pas__lead">{DOSTEP.probny}</p>
          <Link href="/rejestracja" className="btn-hero btn-hero--glowny">
            Wypróbuj {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;
          </Link>
        </div>
      </section>
    </>
  );
}
