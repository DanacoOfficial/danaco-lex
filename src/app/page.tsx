import Link from "next/link";
import {
  Scale, FileText, Search, ShieldCheck, Layers, Quote, Library, Check, Clock, Wallet, KeyRound,
} from "lucide-react";
import PoleNaStronieGlownej from "@/components/ui/PoleNaStronieGlownej";
import { ZBIORY, STAN_BAZY, liczba } from "@/data/baza";
import { ZAGADNIENIA } from "@/data/zagadnienia";
import { FAQ } from "@/data/faq";
import { PRO, DOSTEP, OKRES_PROBNY_DNI } from "@/data/cennik";
import { liczbaZ, ORZECZENIA, PRZEPISY, AKTY } from "@/lib/odmiana";

const ZAUFANIE = [
  { ikona: Search, text: "Zapytania układa i wykonuje za Ciebie" },
  { ikona: Scale, text: "Każde zdanie ze wskazaniem źródła" },
  { ikona: Layers, text: `${liczbaZ(STAN_BAZY.orzeczenia, ORZECZENIA)}, ${liczbaZ(STAN_BAZY.artykuly, PRZEPISY)}` },
  { ikona: ShieldCheck, text: "Dostęp bezpłatny, bez konta" },
];
const KROKI = [
  { nr: "1", tytul: "Piszesz zwykłym zdaniem", tresc: "Bez operatorów, bez cudzysłowów, bez znajomości nazw aktów. Opisujesz problem tak, jak drugiemu człowiekowi." },
  { nr: "2", tytul: "Wyszukiwarka układa zapytania", tresc: "Model rozpoznaje zagadnienie i dobiera frazy — zwykle od czterech do siedmiu. Nietrafione przeformułowuje." },
  { nr: "3", tytul: "Wykonuje je w bazie", tresc: "Przepisy, orzecznictwo, komentarze i linie orzecznicze — pełnotekstowo i znaczeniowo. Widzisz jawny ślad zapytań." },
  { nr: "4", tytul: "Dostajesz materiał ze źródłem", tresc: "Każde zdanie ma kotwicę do jednostki redakcyjnej albo sygnatury. Zdanie bez źródła nie trafia na ekran." },
];
const PRODUKTY = [
  {
    ikona: Library,
    nad: "Produkt pierwszy",
    tytul: "Repozytorium prawa",
    tresc: "Akty, przepisy w wersjach czasowych, orzecznictwo, komentarze i linie orzecznicze — powiązane ze sobą, nie rozsypane po portalach.",
    punkty: [
      `${liczbaZ(STAN_BAZY.akty, AKTY)} z metryką i stanem obowiązywania`,
      "Brzmienie przepisu na dzień zdarzenia, nie tylko dzisiejsze",
      "Co sądy mówiły o tym artykule — orzeczenia przypięte do jednostki",
    ],
    glowne: { href: "/repozytorium", nazwa: "Poznaj repozytorium" },
    drugie: { href: "/przepisy", nazwa: "Wejdź w przepisy" },
  },
  {
    ikona: Search,
    nad: "Produkt drugi",
    tytul: "Inteligentna wyszukiwarka",
    tresc: "Piszesz zwykłym zdaniem, a system dobiera frazy, wykonuje zapytania i wraca z materiałem, w którym każde zdanie ma źródło.",
    punkty: [
      "Od czterech do siedmiu zapytań na jedno pytanie",
      "Jawny ślad kwerendy: co sprawdzono i ile dało trafień",
      "Zdanie bez kotwicy jest odrzucane przez widok",
    ],
    glowne: { href: "/wyszukiwarka", nazwa: "Poznaj wyszukiwarkę" },
    drugie: { href: "/szukaj", nazwa: "Zadaj pytanie" },
  },
];
const ARGUMENTY = [
  { ikona: Clock, tytul: `${OKRES_PROBNY_DNI} dni bez opłaty i bez karty`, tresc: "Rejestracja adresem poczty otwiera pełny dostęp. O sposób płatności pytamy dopiero, gdy zdecydujesz się zostać." },
  { ikona: Wallet, tytul: "Jedna cena, bez widełek", tresc: `${PRO.cena} miesięcznie za repozytorium bez ograniczeń i wyszukiwanie na miesięczny limit kredytów. Rezygnacja z panelu, bez okresu wypowiedzenia.` },
  { ikona: KeyRound, tytul: "Strony tematyczne zostają otwarte", tresc: "Zagadnienia, słownik, metodyka i dokumenty serwisu są dostępne bez konta — także po zakończeniu okresu bezpłatnego." },
];
const PYTANIA_SKROT = FAQ.flatMap((g) => g.pytania).filter((p) =>
  ["Czym to się różni od zwykłej wyszukiwarki prawa?", "Skąd wiem, że odpowiedź nie jest zmyślona?", "Dlaczego wyszukiwanie trwa kilkadziesiąt sekund?", "Czy baza jest kompletna?"].includes(p.p),
);

export default function Strona() {
  return (
    <>
      <section className="hero hero--zdjecie">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/hero-temida-1600.webp"
          srcSet="/hero-temida-800.webp 800w, /hero-temida-1200.webp 1200w, /hero-temida-1600.webp 1600w"
          sizes="(max-width:900px) 100vw, 62vw"
          width={1600}
          height={920}
          alt=""
          aria-hidden="true"
          className="hero__zdjecie"
          fetchPriority="high"
        />
        <div className="hero__pojemnik lx-pojemnik lx-pojemnik--szeroki">
          <div className="hero__tresc">
            <p className="hero__nad">Baza polskiego prawa · dostęp bezpłatny</p>
            <h1 className="hero__tytul">Nie musisz<br />umieć <em>szukać</em></h1>
            <p className="hero__lead">
              Napisz zwykłym zdaniem, czego potrzebujesz. Danaco LEX ułoży zapytania,
              wykona je w bazie i wróci z przepisami i orzecznictwem — każde zdanie
              odpowiedzi ze wskazaniem źródła.
            </p>
            <div className="hero__cta">
              <Link href="/szukaj" className="btn-hero btn-hero--glowny">Otwórz wyszukiwarkę &rarr;</Link>
              <Link href="/jak-to-dziala" className="btn-hero btn-hero--obrys">Jak to działa</Link>
            </div>
            <dl className="hero__liczby">
              {[[liczba(STAN_BAZY.orzeczenia), "orzeczeń"], [liczba(STAN_BAZY.artykuly), "przepisów"], [liczba(STAN_BAZY.akty), "aktów prawnych"]].map(([n, opis]) => (
                <div key={opis} className="hero__liczba-w"><dt className="hero__liczba">{n}</dt><dd className="hero__liczba-opis">{opis}</dd></div>
              ))}
            </dl>
          </div>
        </div>
        <div className="hero__pasek">
          <div className="hero__pasek-rzad lx-pojemnik lx-pojemnik--szeroki">
            {ZAUFANIE.map((z) => (<span key={z.text} className="hero__zaufanie"><z.ikona size={15} strokeWidth={2} />{z.text}</span>))}
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Spróbuj od razu</p>
        <h2 className="sekcja__tytul">Zadaj pytanie bazie</h2>
        <p className="sekcja__lead">Wpisz problem zwykłym zdaniem. Przejdziesz prosto do wyniku — z jawną listą tego, czego wyszukiwarka szukała w Twoim imieniu.</p>
        <PoleNaStronieGlownej />
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Zasada działania</p>
          <h2 className="sekcja__tytul">Pracę wyszukiwawczą robi system</h2>
          <p className="sekcja__lead">Różnica wobec zwykłej wyszukiwarki jest jedna: nie Ty układasz zapytania.</p>
          <ol className="siatka siatka--4 lista-czysta">
            {KROKI.map((k) => (
              <li key={k.nr} className="lx-karta"><span className="krok__nr">{k.nr}</span>
                <h3 className="karta__tytul karta__tytul--krok">{k.tytul}</h3>
                <p className="lx-tresc karta__tresc">{k.tresc}</p></li>
            ))}
          </ol>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Dwa produkty</p>
        <h2 className="sekcja__tytul">Osobno przeglądasz, osobno pytasz</h2>
        <p className="sekcja__lead">Repozytorium jest do czytania prawa. Wyszukiwarka jest do pytania o nie. Oba pracują na tej samej bazie.</p>
        <div className="produkty">
          {PRODUKTY.map((p) => (
            <div key={p.tytul} className="lx-karta produkt">
              <p.ikona size={22} strokeWidth={1.75} aria-hidden="true" className="produkt__ikona" />
              <p className="produkt__nad">{p.nad}</p>
              <h3 className="produkt__tytul">{p.tytul}</h3>
              <p className="produkt__tresc">{p.tresc}</p>
              <ul className="produkt__lista">
                {p.punkty.map((x) => (
                  <li key={x} className="produkt__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{x}</span></li>
                ))}
              </ul>
              <div className="produkt__akcje">
                <Link href={p.glowne.href} className="lx-btn lx-btn--glowny">{p.glowne.nazwa} &rarr;</Link>
                <Link href={p.drugie.href} className="lx-btn lx-btn--obrys">{p.drugie.nazwa}</Link>
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Baza</p>
          <h2 className="sekcja__tytul">Co jest w bazie</h2>
          <p className="sekcja__lead">Stan na {STAN_BAZY.data}. Liczby z pomiaru bazy, nie z materiałów marketingowych.</p>
          <div className="siatka siatka--3">
            {ZBIORY.map((z) => (
              <Link key={z.nazwa} href={z.href} className="lx-karta">
                <p className="karta__liczba">{liczba(z.liczba)}</p>
                <h3 className="karta__tytul">{z.nazwa}</h3>
                <p className="lx-tresc karta__tresc">{z.opis}</p>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Zagadnienia</p>
        <h2 className="sekcja__tytul">Nie wiesz, jak to nazwać?</h2>
        <p className="sekcja__lead">Zacznij od zagadnienia — każde prowadzi do wyszukiwarki z gotowym pytaniem.</p>
        <div className="siatka siatka--4">
          {ZAGADNIENIA.slice(0, 8).map((z) => (
            <Link key={z.slug} href={`/zagadnienia/${z.slug}`} className="lx-karta">
              <p className="lx-etykieta karta__etykieta">{z.galaz}</p>
              <h3 className="karta__tytul">{z.tytul}</h3>
              <p className="lx-tresc karta__tresc">{z.skrot}</p>
            </Link>
          ))}
        </div>
        <p className="sekcja__wiecej"><Link href="/zagadnienia">Wszystkie zagadnienia &rarr;</Link></p>
      </section>

      <section className="sekcja sekcja--tlo" id="cennik">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Cennik</p>
          <h2 className="sekcja__tytul">Jeden pakiet. Bez widełek</h2>
          <p className="sekcja__lead">{DOSTEP.krotko}. {DOSTEP.poProbnym}</p>
          <div className="cennik-skrot">
            <div className="lx-karta cennik-skrot__karta">
              <p className="cennik__nazwa">{PRO.nazwa}</p>
              <p className="cennik__cena">{PRO.cena}<span className="cennik__okres"> / {PRO.okres}</span></p>
              <p className="cennik__probny">Pierwsze {OKRES_PROBNY_DNI} dni bezpłatnie</p>
              <ul className="cennik__lista">
                {PRO.zawiera.slice(0, 4).map((p) => (
                  <li key={p} className="cennik__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" className="cennik__tak" /><span>{p}</span></li>
                ))}
              </ul>
              <Link href="/cennik" className="btn-hero btn-hero--glowny cennik__akcja">Pełny cennik &rarr;</Link>
            </div>
            <div className="cennik-skrot__argument">
              {ARGUMENTY.map((a) => (
                <div key={a.tytul} className="cennik-skrot__punkt">
                  <span className="cennik-skrot__punkt-ikona"><a.ikona size={18} strokeWidth={2} aria-hidden="true" /></span>
                  <div><h3>{a.tytul}</h3><p>{a.tresc}</p></div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik" id="pytania">
        <p className="sekcja__nad">Pytania</p>
        <h2 className="sekcja__tytul">Zanim zaczniesz</h2>
        <div className="faq-skrot">
          {PYTANIA_SKROT.map((p) => (
            <details key={p.p}><summary>{p.p}</summary><p className="faq-skrot__odp">{p.o}</p></details>
          ))}
        </div>
        <p className="sekcja__wiecej"><Link href="/faq">Wszystkie pytania i odpowiedzi &rarr;</Link></p>
      </section>

      <section className="sekcja lx-pojemnik">
        <div className="cta-pas">
          <Quote size={40} className="cta-pas__ikona" strokeWidth={1.5} aria-hidden="true" />
          <h2 className="cta-pas__tytul-lewy">Czego ten serwis <em>nie robi</em></h2>
          <p className="cta-pas__tresc-lewa">
            Danaco LEX podaje materiał źródłowy i wskazuje, co z niego wynika. Nie rozstrzyga sprawy, nie udziela porady prawnej
            i nie zastępuje adwokata ani radcy prawnego. Nie twierdzi też niczego o prawie bez wskazania jednostki redakcyjnej —
            jeśli baza czegoś nie potwierdza, mówi wprost, że nie znalazł.
          </p>
          <div className="hero__cta">
            <Link href="/szukaj" className="btn-hero btn-hero--glowny">Zadaj pierwsze pytanie &rarr;</Link>
            <Link href="/granice" className="btn-hero btn-hero--obrys"><FileText size={17} /> Granice systemu</Link>
          </div>
        </div>
      </section>
    </>
  );
}
