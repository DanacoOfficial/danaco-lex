import Link from "next/link";
import {
  Scale, Search, ShieldCheck, Layers, Quote, Library, Check, Clock, Wallet, KeyRound, PenLine, Database, FileText,
  Gavel, Briefcase, GraduationCap, Building2, User, Landmark, Heart, HandCoins, Home, Users, Baby, Banknote, ScrollText,
  Link2, Eye, Server, Lock, X,
} from "lucide-react";
import PoleNaStronieGlownej from "@/components/ui/PoleNaStronieGlownej";
import { STAN_BAZY, liczba } from "@/data/baza";
import { ZAGADNIENIA } from "@/data/zagadnienia";
import { FAQ } from "@/data/faq";
import { PRO, OKRES_PROBNY_DNI } from "@/data/cennik";
import { liczbaZ, ORZECZENIA, PRZEPISY, AKTY } from "@/lib/odmiana";

const ZAUFANIE = [
  { ikona: Search, text: "Zapytania układa i wykonuje za Ciebie" },
  { ikona: Scale, text: "Każde zdanie ze wskazaniem źródła" },
  { ikona: Layers, text: `${liczbaZ(STAN_BAZY.orzeczenia, ORZECZENIA)}, ${liczbaZ(STAN_BAZY.artykuly, PRZEPISY)}` },
  { ikona: ShieldCheck, text: `${OKRES_PROBNY_DNI} dni bezpłatnie, bez karty` },
];

const KROKI = [
  { nr: "01", ikona: PenLine, tytul: "Piszesz zwykłym zdaniem", tresc: "Bez operatorów, bez cudzysłowów, bez znajomości nazw aktów. Opisujesz problem tak, jak drugiemu człowiekowi.", czas: "~10 s" },
  { nr: "02", ikona: Database, tytul: "Wyszukiwarka szuka za Ciebie", tresc: "Model dobiera frazy, wykonuje od czterech do siedmiu zapytań w bazie, nietrafione przeformułowuje. Widzisz jawny ślad.", czas: "1–3 min" },
  { nr: "03", ikona: FileText, tytul: "Dostajesz materiał ze źródłem", tresc: "Przepisy w pełnym brzmieniu, orzeczenia z sygnaturą, każde zdanie odpowiedzi z kotwicą. Do zapisania albo pobrania jako PDF.", czas: "od razu", wyrozniony: true },
];

const CECHY = [
  { ikona: Link2, tytul: "Kotwica przy każdym zdaniu", tresc: "Oznaczenie jednostki albo sygnatura, z której zdanie wynika. Zdanie bez źródła nie trafia na ekran." },
  { ikona: Eye, tytul: "Jawny ślad kwerendy", tresc: "Lista zapytań, które naprawdę padły w bazie, z liczbą trafień — wiesz też, czego nie sprawdzono." },
  { ikona: ScrollText, tytul: "Brzmienie, nie streszczenie", tresc: "Przepis przychodzi w pełnym brzmieniu z metryką i stanem obowiązywania, orzeczenie z tezą i datą." },
];

const DLA_KOGO = [
  { ikona: Gavel, tytul: "Prowadzisz kancelarię", tresc: "Potrzebujesz orzecznictwa do konkretnego przepisu, nie listy tysiąca trafień." },
  { ikona: GraduationCap, tytul: "Jesteś aplikantem albo studentem", tresc: "Piszesz pracę, przygotowujesz kazus, uczysz się do egzaminu — źródła muszą być sprawdzalne." },
  { ikona: Briefcase, tytul: "Pracujesz w dziale prawnym", tresc: "Umowy, klauzule, spory z kontrahentami. Odpowiedź z podstawą prawną, nie z pamięci." },
  { ikona: Building2, tytul: "Obsługujesz firmę lub JST", tresc: "Decyzje, odwołania, zamówienia publiczne — orzecznictwo WSA, NSA i KIO w jednym miejscu." },
  { ikona: User, tytul: "Masz własną sprawę", tresc: "Chcesz wiedzieć, co mówi prawo, zanim zapłacisz prawnikowi — z przepisem do przeczytania." },
  { ikona: Landmark, tytul: "Uczysz albo badasz", tresc: "Linie orzecznicze, klauzule niedozwolone i 3 miliony orzeczeń jako materiał do analizy." },
];

const IKONY_GALEZI: Record<string, typeof Scale> = {
  "Prawo cywilne": Scale, "Postępowanie cywilne": Gavel, "Prawo konsumenckie": HandCoins, "Prawo pracy": Briefcase,
  "Prawo rodzinne": Heart, "Prawo karne": ShieldCheck, "Prawo administracyjne": Landmark, "Prawo gospodarcze": Building2,
  "Prawo spadkowe": ScrollText, "Prawo podatkowe": Banknote, "Egzekucja": Banknote, "Prawo mieszkaniowe": Home, "Rodzina": Users, "Dzieci": Baby,
};

const PYTANIA = FAQ.flatMap((g) => g.pytania).slice(0, 10);

const WIARYGODNOSC = [
  { ikona: Link2, tytul: "Źródło przy każdym zdaniu", tresc: "Widok odrzuca zdanie bez kotwicy do jednostki redakcyjnej albo sygnatury. Model nie ma prawa podać źródła spoza wyniku wyszukiwania." },
  { ikona: Server, tytul: "Baza na własnych serwerach w UE", tresc: "Orzeczenia, przepisy i komentarze leżą na serwerach Danaco w Unii Europejskiej. Treść pytania nie opuszcza infrastruktury poza bieg modelu." },
  { ikona: Lock, tytul: "Konto bez hasła", tresc: "Logowanie jednorazowym linkiem z listu. Nie ma hasła do wycieku, nie ma karty do zapisania w okresie bezpłatnym." },
  { ikona: Clock, tytul: "Aktualizacja bezpośrednia", tresc: "Nowe orzeczenia trafiają do bazy od razu po pobraniu ze źródeł publicznych, bez poczekalni. Stan bazy widać na każdej stronie." },
];

export default function Strona() {
  return (
    <>
      <section className="hero hero--zdjecie hero--glowna">
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img src="/hero-temida-1600.webp" srcSet="/hero-temida-800.webp 800w, /hero-temida-1200.webp 1200w, /hero-temida-1600.webp 1600w"
          sizes="(max-width:900px) 100vw, 62vw" width={1600} height={920} alt="" aria-hidden="true" className="hero__zdjecie" fetchPriority="high" />
        <div className="hero__pojemnik lx-pojemnik lx-pojemnik--szeroki">
          <div className="hero__tresc hero__tresc--glowna">
            <p className="hero__marka">Danaco <em>LEX</em></p>
            <p className="hero__nad">Baza polskiego prawa · wyszukiwarka, która szuka za Ciebie</p>
            <h1 className="hero__tytul hero__tytul--glowny">Nie musisz umieć szukać.<br /><em>Napisz, czego potrzebujesz.</em></h1>
            <p className="hero__lead">
              Zwykłe zdanie zamiast kwerendy. Danaco LEX ułoży zapytania, wykona je w bazie
              {" "}{liczba(STAN_BAZY.orzeczenia)} orzeczeń i {liczba(STAN_BAZY.artykuly)} przepisów i wróci
              z materiałem, w którym każde zdanie ma źródło.
            </p>
            <div className="hero__cta">
              <Link href="/rejestracja" className="btn-hero btn-hero--glowny">Wypróbuj {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;</Link>
              <Link href="/jak-to-dziala" className="btn-hero btn-hero--obrys">Jak to działa</Link>
            </div>
            <p className="hero__cena"><strong>{OKRES_PROBNY_DNI} dni</strong> bez opłaty i bez karty · potem <strong>{PRO.cena}</strong> miesięcznie · rezygnacja w każdej chwili</p>
          </div>
        </div>
        <div className="hero__pasek">
          <div className="hero__pasek-rzad lx-pojemnik lx-pojemnik--szeroki">
            {ZAUFANIE.map((z) => (<span key={z.text} className="hero__zaufanie"><z.ikona size={15} strokeWidth={2} />{z.text}</span>))}
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik lx-pojemnik--szeroki">
        <p className="sekcja__nad sekcja__nad--kreska">Jak to działa</p>
        <h2 className="sekcja__tytul sekcja__tytul--duzy">Trzy kroki.<br />Bez kwerend.</h2>
        <p className="sekcja__lead">Nie musisz znać operatorów ani nazw aktów. Opisujesz problem — resztą zajmuje się wyszukiwarka.</p>
        <ol className="kroki lista-czysta">
          {KROKI.map((k) => (
            <li key={k.nr} className={`krok ${k.wyrozniony ? "krok--wyrozniony" : ""}`}>
              <span className="krok__numer" aria-hidden="true">{k.nr}</span>
              <span className="krok__znak" aria-hidden="true">Danaco LEX</span>
              <span className="krok__ikona"><k.ikona size={18} strokeWidth={1.75} aria-hidden="true" /></span>
              <h3 className="krok__tytul">{k.tytul}</h3>
              <p className="krok__tresc">{k.tresc}</p>
              <span className="krok__czas"><Clock size={12} aria-hidden="true" /> {k.czas}</span>
            </li>
          ))}
        </ol>
        <div className="hero__cta sekcja__cta">
          <Link href="/rejestracja" className="lx-btn lx-btn--glowny">Wypróbuj {OKRES_PROBNY_DNI} dni &rarr;</Link>
          <Link href="/przyklady" className="lx-btn lx-btn--obrys">Zobacz przykładowe biegi</Link>
        </div>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik lx-pojemnik--szeroki podglad">
          <div className="podglad__tekst">
            <p className="sekcja__nad sekcja__nad--kreska">Co dostajesz</p>
            <h2 className="sekcja__tytul sekcja__tytul--duzy">Materiał źródłowy, nie ogólniki</h2>
            <p className="sekcja__lead">Odpowiedź jest tablicą zdań, a nie esejem. Każde zdanie ma kotwicę, każdy przepis pełne brzmienie, każde orzeczenie sygnaturę i datę.</p>
            <ul className="lista-czysta cechy">
              {CECHY.map((c) => (
                <li key={c.tytul} className="cecha">
                  <span className="cecha__ikona"><c.ikona size={17} strokeWidth={2} aria-hidden="true" /></span>
                  <div><h3 className="cecha__tytul">{c.tytul}</h3><p className="cecha__tresc">{c.tresc}</p></div>
                </li>
              ))}
            </ul>
            <div className="lx-karta podglad__zastrzezenie">
              Wyszukiwarka nie rozstrzyga sprawy i nie udziela porady prawnej. Podaje materiał źródłowy i wskazuje, co z niego wynika dla zadanego pytania.
            </div>
          </div>
          <div className="podglad__dokument">
            <div className="lx-powloka dokument">
              <div className="lx-pasek">
                <span className="lx-pasek__znak"><span className="lx-pasek__znak-a">Danaco</span> <span className="lx-pasek__znak-b">LEX</span></span>
                <span className="lx-omniboks">po jakim czasie przedawnia się faktura między firmami</span>
                <span className="lx-zeton-daty">stan na {STAN_BAZY.data}</span>
              </div>
              <div className="dokument__tresc">
                <p className="lx-etykieta">Odpowiedź ze źródłami</p>
                <p className="dokument__zdanie">Roszczenia związane z prowadzeniem działalności gospodarczej przedawniają się z upływem trzech lat.<span className="kotwica">art. 118 KC</span></p>
                <p className="dokument__zdanie">Koniec terminu przypada na ostatni dzień roku kalendarzowego, chyba że termin jest krótszy niż dwa lata.<span className="kotwica">art. 118 KC</span></p>
                <p className="dokument__zdanie">Bieg przedawnienia przerywa każda czynność przed sądem przedsięwzięta bezpośrednio w celu dochodzenia roszczenia.<span className="kotwica">art. 123 § 1 KC</span></p>
                <p className="dokument__zdanie">Sąd Najwyższy przyjął, że wniosek o zawezwanie do próby ugodowej przerywa bieg przedawnienia tylko wtedy, gdy zmierza do dochodzenia roszczenia.<span className="kotwica">III CZP 42/04</span></p>
                <p className="lx-etykieta dokument__etykieta">Ślad kwerendy · 5 zapytań</p>
                <ul className="lista-czysta dokument__slad">
                  <li><span className="mono">lex_pakiet</span> „przedawnienie roszczeń z faktury przedsiębiorca” <span className="dokument__trafien">12 trafień</span></li>
                  <li><span className="mono">lex_artykul</span> KC art. 118 <span className="dokument__trafien">1</span></li>
                  <li><span className="mono">lex_orzecznictwo</span> „przerwanie biegu przedawnienia zawezwanie do próby ugodowej” <span className="dokument__trafien">8</span></li>
                </ul>
                <div className="dokument__zrodla">
                  <div className="dokument__zrodlo"><span className="lx-etykieta">Przepis</span><strong className="mono">art. 118 KC</strong><span>Terminy przedawnienia roszczeń · obowiązujący</span></div>
                  <div className="dokument__zrodlo"><span className="lx-etykieta">Orzeczenie</span><strong className="mono">III CZP 42/04</strong><span>Sąd Najwyższy · uchwała · 07.07.2004</span></div>
                </div>
                <p className="lx-etykieta dokument__etykieta">Co dalej</p>
                <div className="dokument__dalej"><span>pokaż orzecznictwo o przerwaniu biegu przedawnienia z ostatnich pięciu lat</span><span>czy uznanie długu przerywa bieg przedawnienia</span></div>
              </div>
              <div className="dokument__stopka"><span>Wynik wyszukiwarki · kredyt 1 z 200</span><span className="mono">92 s · 5 zapytań</span></div>
            </div>
          </div>
        </div>
      </section>

      <section className="pas-szukania">
        <div className="lx-pojemnik pas-szukania__tresc">
          <p className="sekcja__nad pas-szukania__nad">Spróbuj od razu</p>
          <h2 className="pas-szukania__tytul">Zadaj pytanie bazie</h2>
          <p className="pas-szukania__lead">Wpisz problem zwykłym zdaniem. Po zalogowaniu przejdziesz prosto do wyniku — z jawną listą tego, czego wyszukiwarka szukała w Twoim imieniu.</p>
          <PoleNaStronieGlownej />
        </div>
      </section>

      <section className="sekcja lx-pojemnik lx-pojemnik--szeroki dla-kogo">
        <div className="dla-kogo__tekst">
          <p className="sekcja__nad sekcja__nad--kreska">Dla kogo</p>
          <h2 className="sekcja__tytul sekcja__tytul--duzy">Dla Ciebie, jeśli</h2>
          <p className="sekcja__lead">Ta sama baza i ta sama wyszukiwarka — inne pytania.</p>
          <div className="hero__cta"><Link href="/rejestracja" className="lx-btn lx-btn--glowny">Załóż konto &rarr;</Link><Link href="/dla-kancelarii" className="lx-btn lx-btn--obrys">Dla instytucji</Link></div>
        </div>
        <ul className="lista-czysta dla-kogo__lista">
          {DLA_KOGO.map((d) => (
            <li key={d.tytul} className="lx-karta dla-kogo__poz">
              <span className="dla-kogo__ikona"><d.ikona size={16} strokeWidth={2} aria-hidden="true" /></span>
              <div><h3 className="karta__tytul">{d.tytul}</h3><p className="karta__tresc lx-tresc">{d.tresc}</p></div>
            </li>
          ))}
        </ul>
      </section>

      <section className="sekcja sekcja--tlo">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <p className="sekcja__nad sekcja__nad--kreska">Zagadnienia</p>
          <h2 className="sekcja__tytul sekcja__tytul--duzy">Nie wiesz, jak to nazwać?</h2>
          <p className="sekcja__lead">Zacznij od zagadnienia — każde prowadzi do wyszukiwarki z gotowym pytaniem.</p>
          <ol className="lista-czysta zagadnienia-siatka">
            {ZAGADNIENIA.slice(0, 12).map((z, i) => {
              const Ikona = IKONY_GALEZI[z.galaz] || Scale;
              return (
                <li key={z.slug}>
                  <Link href={`/zagadnienia/${z.slug}`} className="lx-karta zag">
                    <span className="zag__numer" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>
                    <span className="krok__znak" aria-hidden="true">Danaco LEX</span>
                    <span className="zag__ikona"><Ikona size={16} strokeWidth={2} aria-hidden="true" /></span>
                    <h3 className="karta__tytul">{z.tytul}</h3>
                    <p className="karta__tresc lx-tresc">{z.skrot}</p>
                  </Link>
                </li>
              );
            })}
          </ol>
          <p className="sekcja__wiecej">Nie widzisz swojego tematu? Wyszukiwarka nie potrzebuje kategorii — <Link href="/zagadnienia">wszystkie zagadnienia</Link> albo <Link href="/szukaj">zadaj pytanie wprost</Link>.</p>
        </div>
      </section>

      <section className="sekcja lx-pojemnik lx-pojemnik--szeroki">
        <p className="sekcja__nad sekcja__nad--kreska">Dwa produkty</p>
        <h2 className="sekcja__tytul sekcja__tytul--duzy">Osobno przeglądasz, osobno pytasz</h2>
        <p className="sekcja__lead">Repozytorium jest do czytania prawa. Wyszukiwarka jest do pytania o nie. Oba pracują na tej samej bazie.</p>
        <div className="produkty">
          <div className="lx-karta produkt">
            <span className="krok__znak" aria-hidden="true">Danaco LEX</span>
            <Library size={22} strokeWidth={1.75} aria-hidden="true" className="produkt__ikona" />
            <p className="produkt__nad">Produkt pierwszy</p>
            <h3 className="produkt__tytul">Repozytorium prawa</h3>
            <p className="produkt__tresc">Akty, przepisy w wersjach czasowych, orzecznictwo, komentarze, linie orzecznicze i klauzule niedozwolone — powiązane ze sobą, nie rozsypane po portalach.</p>
            <ul className="produkt__lista">
              {[`${liczbaZ(STAN_BAZY.akty, AKTY)} z metryką i stanem obowiązywania`, "Co sądy mówiły o tym artykule — orzeczenia przypięte do jednostki", "Orzeczenie do pliku PDF z tezą i pełnym uzasadnieniem"].map((x) => (
                <li key={x} className="produkt__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{x}</span></li>
              ))}
            </ul>
            <div className="produkt__akcje"><Link href="/repozytorium" className="lx-btn lx-btn--glowny">Poznaj repozytorium &rarr;</Link><Link href="/repo" className="lx-btn lx-btn--obrys">Wejdź</Link></div>
          </div>
          <div className="lx-karta produkt">
            <span className="krok__znak" aria-hidden="true">Danaco LEX</span>
            <Search size={22} strokeWidth={1.75} aria-hidden="true" className="produkt__ikona" />
            <p className="produkt__nad">Produkt drugi</p>
            <h3 className="produkt__tytul">Inteligentna wyszukiwarka</h3>
            <p className="produkt__tresc">Piszesz zwykłym zdaniem, a system dobiera frazy, wykonuje zapytania i wraca z materiałem, w którym każde zdanie ma źródło.</p>
            <ul className="produkt__lista">
              {["Od czterech do siedmiu zapytań na jedno pytanie", "Jawny ślad kwerendy: co sprawdzono i ile dało trafień", "Ścieżka wyszukiwania — kolejny krok pogłębia wątek"].map((x) => (
                <li key={x} className="produkt__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{x}</span></li>
              ))}
            </ul>
            <div className="produkt__akcje"><Link href="/wyszukiwarka" className="lx-btn lx-btn--glowny">Poznaj wyszukiwarkę &rarr;</Link><Link href="/szukaj" className="lx-btn lx-btn--obrys">Zadaj pytanie</Link></div>
          </div>
        </div>
      </section>

      <section className="sekcja sekcja--tlo" id="cennik">
        <div className="lx-pojemnik lx-pojemnik--szeroki porownanie">
          <div className="porownanie__tekst">
            <p className="sekcja__nad sekcja__nad--kreska">Cennik</p>
            <h2 className="sekcja__tytul sekcja__tytul--duzy">Jedna cena. <em className="zloty">Bez widełek.</em></h2>
            <p className="sekcja__lead">{OKRES_PROBNY_DNI} dni bezpłatnie, potem {PRO.cena} miesięcznie. Rezygnacja z panelu, bez okresu wypowiedzenia. Strony tematyczne, słownik i dokumenty zostają otwarte.</p>
            <ul className="lista-czysta porownanie__argumenty">
              {[[Clock, "Bez karty w okresie bezpłatnym"], [Wallet, "Faktura do każdej płatności"], [KeyRound, "Konto bez hasła — logowanie linkiem"]].map(([I, t]) => {
                const Ikona = I as typeof Clock;
                return <li key={String(t)}><Ikona size={15} strokeWidth={2} aria-hidden="true" /> {String(t)}</li>;
              })}
            </ul>
          </div>
          <div className="lx-karta porownanie__karta porownanie__karta--reczne">
            <p className="porownanie__nazwa">Ręczne szukanie</p>
            <p className="porownanie__cena">godziny</p>
            <p className="porownanie__opis">ISAP, portale orzeczeń SN, sądów powszechnych, NSA i KIO — każdy osobno, każdy ze swoją składnią.</p>
            <ul className="porownanie__lista porownanie__lista--minus">
              <li><X size={14} aria-hidden="true" /> Sam układasz i poprawiasz kwerendy</li>
              <li><X size={14} aria-hidden="true" /> Orzeczenia i przepisy w różnych źródłach</li>
              <li><X size={14} aria-hidden="true" /> Nie wiesz, czego nie sprawdziłeś</li>
              <li><X size={14} aria-hidden="true" /> Brzmienie na dzień zdarzenia trzeba rekonstruować</li>
            </ul>
          </div>
          <div className="lx-karta porownanie__karta porownanie__karta--pro">
            <span className="porownanie__odznaka">Lepsza opcja</span>
            <p className="porownanie__nazwa">Danaco LEX · {PRO.nazwa}</p>
            <p className="porownanie__cena">{PRO.cena}<span className="cennik__okres"> / {PRO.okres}</span></p>
            <p className="porownanie__opis">Pierwsze {OKRES_PROBNY_DNI} dni bezpłatnie, bez karty.</p>
            <ul className="porownanie__lista">
              {PRO.zawiera.slice(0, 5).map((x) => <li key={x}><Check size={14} strokeWidth={2.5} aria-hidden="true" /> {x}</li>)}
            </ul>
            <Link href="/rejestracja" className="btn-hero btn-hero--glowny cennik__akcja">Zacznij {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;</Link>
            <p className="cennik__drobne"><Link href="/cennik">Pełny cennik</Link> · rezygnacja w każdej chwili</p>
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik lx-pojemnik--szeroki dla-kogo">
        <div className="dla-kogo__tekst">
          <p className="sekcja__nad sekcja__nad--kreska">Wiarygodność</p>
          <h2 className="sekcja__tytul sekcja__tytul--duzy">Skąd wiesz, że to prawda</h2>
          <p className="sekcja__lead">Model nie ma prawa podać sygnatury spoza wyniku. Zdanie bez kotwicy jest odrzucane, zanim trafi na ekran.</p>
          <dl className="liczby">
            <div><dt>{liczba(STAN_BAZY.orzeczenia)}</dt><dd>orzeczeń w bazie</dd></div>
            <div><dt>{liczba(STAN_BAZY.artykuly)}</dt><dd>jednostek redakcyjnych</dd></div>
            <div><dt>24/7</dt><dd>dostępność</dd></div>
          </dl>
        </div>
        <ul className="lista-czysta dla-kogo__lista">
          {WIARYGODNOSC.map((w) => (
            <li key={w.tytul} className="lx-karta dla-kogo__poz">
              <span className="dla-kogo__ikona"><w.ikona size={16} strokeWidth={2} aria-hidden="true" /></span>
              <div><h3 className="karta__tytul">{w.tytul}</h3><p className="karta__tresc lx-tresc">{w.tresc}</p></div>
            </li>
          ))}
        </ul>
      </section>

      <section className="sekcja sekcja--tlo" id="pytania">
        <div className="lx-pojemnik lx-pojemnik--szeroki dla-kogo">
          <div className="dla-kogo__tekst">
            <p className="sekcja__nad sekcja__nad--kreska">Pytania</p>
            <h2 className="sekcja__tytul sekcja__tytul--duzy">Częste pytania</h2>
            <p className="sekcja__lead">Nie znalazłeś odpowiedzi? Napisz — odpowiadamy w dni robocze.</p>
            <div className="hero__cta"><Link href="/kontakt" className="lx-btn lx-btn--obrys">Napisz do nas</Link><Link href="/faq" className="lx-btn lx-btn--obrys">Wszystkie pytania</Link></div>
          </div>
          <div className="faq-skrot faq-skrot--szeroki">
            {PYTANIA.map((p) => (
              <details key={p.p}><summary>{p.p}</summary><p className="faq-skrot__odp">{p.o}</p></details>
            ))}
          </div>
        </div>
      </section>

      <section className="sekcja lx-pojemnik cta-koncowe">
        <h2 className="cta-koncowe__tytul">Zacznij od jednego pytania — <em>wynik w minutę do trzech.</em></h2>
        <p className="cta-koncowe__lead">Rejestracja adresem poczty otwiera {OKRES_PROBNY_DNI} dni bezpłatnego dostępu do repozytorium i wyszukiwarki. Bez hasła, bez karty.</p>
        <div className="hero__cta cta-koncowe__cta"><Link href="/rejestracja" className="btn-hero btn-hero--glowny">Wypróbuj {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;</Link></div>
        <p className="cta-koncowe__chipy"><span><Check size={13} aria-hidden="true" /> Bez karty</span><span><Check size={13} aria-hidden="true" /> Bez hasła</span><span><Check size={13} aria-hidden="true" /> Rezygnacja w każdej chwili</span></p>
      </section>

      <section className="lx-pojemnik lx-pojemnik--szeroki">
        <div className="cta-pas cta-pas--waski">
          <div><p className="cta-pas__nad">Prowadzisz kancelarię, dział prawny albo uczelnię?</p><p className="cta-pas__tresc-lewa">Licencje zespołowe, API do systemów wewnętrznych i materiały dla mediów — osobna oferta.</p></div>
          <Link href="/dla-kancelarii" className="btn-hero btn-hero--glowny">Dla instytucji &rarr;</Link>
        </div>
      </section>
    </>
  );
}
