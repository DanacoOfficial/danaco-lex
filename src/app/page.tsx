import Link from "next/link";
import { Scale, FileText, Search, ShieldCheck, Layers, Quote } from "lucide-react";
import PoleNaStronieGlownej from "@/components/ui/PoleNaStronieGlownej";
import { ZBIORY, STAN_BAZY, liczba } from "@/data/baza";
import { ZAGADNIENIA } from "@/data/zagadnienia";

const ZAUFANIE = [
  { ikona: Search, text: "Zapytania układa i wykonuje za Ciebie" },
  { ikona: Scale, text: "Każde zdanie ze wskazaniem źródła" },
  { ikona: Layers, text: `${liczba(STAN_BAZY.orzeczenia)} orzeczeń, ${liczba(STAN_BAZY.artykuly)} przepisów` },
  { ikona: ShieldCheck, text: "Dostęp bezpłatny, bez konta" },
];
const KROKI = [
  { nr: "1", tytul: "Piszesz zwykłym zdaniem", tresc: "Bez operatorów, bez cudzysłowów, bez znajomości nazw aktów. Opisujesz problem tak, jak drugiemu człowiekowi." },
  { nr: "2", tytul: "Wyszukiwarka układa zapytania", tresc: "Model rozpoznaje zagadnienie i dobiera frazy — zwykle od czterech do siedmiu. Nietrafione przeformułowuje." },
  { nr: "3", tytul: "Wykonuje je w bazie", tresc: "Przepisy, orzecznictwo, komentarze i linie orzecznicze — pełnotekstowo i znaczeniowo. Widzisz jawny ślad zapytań." },
  { nr: "4", tytul: "Dostajesz materiał ze źródłem", tresc: "Każde zdanie ma kotwicę do jednostki redakcyjnej albo sygnatury. Zdanie bez źródła nie trafia na ekran." },
];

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
              {[[liczba(STAN_BAZY.orzeczenia),"orzeczeń"],[liczba(STAN_BAZY.artykuly),"przepisów"],[liczba(STAN_BAZY.akty),"aktów prawnych"]].map(([n,opis]) => (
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
          <ol className="siatka siatka--4" style={{ listStyle:"none", margin:0, padding:0 }}>
            {KROKI.map((k) => (
              <li key={k.nr} className="lx-karta"><span className="krok__nr">{k.nr}</span>
                <h3 style={{ fontSize:"1.125rem", marginBottom:".5rem" }}>{k.tytul}</h3>
                <p className="lx-tresc" style={{ margin:0 }}>{k.tresc}</p></li>
            ))}
          </ol>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Baza</p>
        <h2 className="sekcja__tytul">Co jest w bazie</h2>
        <p className="sekcja__lead">Stan na {STAN_BAZY.data}. Liczby z pomiaru bazy, nie z materiałów marketingowych.</p>
        <div className="siatka siatka--3">
          {ZBIORY.map((z) => (
            <Link key={z.nazwa} href={z.href} className="lx-karta">
              <p style={{ margin:"0 0 .25rem", fontFamily:"var(--font-display)", fontSize:"1.875rem", fontWeight:700, color:"var(--color-brand-primary)" }}>{liczba(z.liczba)}</p>
              <h3 style={{ fontSize:"1.0625rem", marginBottom:".5rem" }}>{z.nazwa}</h3>
              <p className="lx-tresc" style={{ margin:0 }}>{z.opis}</p>
            </Link>
          ))}
        </div>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik">
          <p className="sekcja__nad">Zagadnienia</p>
          <h2 className="sekcja__tytul">Nie wiesz, jak to nazwać?</h2>
          <p className="sekcja__lead">Zacznij od zagadnienia — każde prowadzi do wyszukiwarki z gotowym pytaniem.</p>
          <div className="siatka siatka--4">
            {ZAGADNIENIA.slice(0,8).map((z) => (
              <Link key={z.slug} href={`/zagadnienia/${z.slug}`} className="lx-karta">
                <p className="lx-etykieta" style={{ marginBottom:".4rem" }}>{z.galaz}</p>
                <h3 style={{ fontSize:"1.0625rem", marginBottom:".375rem" }}>{z.tytul}</h3>
                <p className="lx-tresc" style={{ margin:0 }}>{z.skrot}</p>
              </Link>
            ))}
          </div>
          <p style={{ marginTop:"1.5rem" }}><Link href="/zagadnienia" style={{ fontWeight:600 }}>Wszystkie zagadnienia &rarr;</Link></p>
        </div>
      </section>

      <section className="sekcja lx-pojemnik">
        <div className="cta-pas">
          <Quote size={40} style={{ color:"var(--color-brand-gold)", marginBottom:"1rem" }} strokeWidth={1.5} />
          <h2 style={{ fontSize:"clamp(1.5rem,3vw,2rem)", color:"var(--color-text-light)", maxWidth:"24ch", marginBottom:"1rem" }}>
            Czego ten serwis <em style={{ fontStyle:"normal", color:"var(--color-brand-gold)" }}>nie robi</em>
          </h2>
          <p style={{ maxWidth:"60ch", color:"var(--color-text-light-secondary)", marginBottom:"1.5rem" }}>
            Danaco LEX podaje materiał źródłowy i wskazuje, co z niego wynika. Nie rozstrzyga sprawy, nie udziela porady prawnej
            i nie zastępuje adwokata ani radcy prawnego. Nie twierdzi też niczego o prawie bez wskazania jednostki redakcyjnej —
            jeśli baza czegoś nie potwierdza, mówi wprost, że nie znalazł.
          </p>
          <Link href="/granice" className="btn-hero btn-hero--obrys"><FileText size={17} /> Granice systemu</Link>
        </div>
      </section>
    </>
  );
}
