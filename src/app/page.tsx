import Link from "next/link";
import {
  Scale, Search, ShieldCheck, Layers, Library, Check, Clock, Wallet, KeyRound, PenLine, Database, FileText,
  Gavel, Briefcase, GraduationCap, Building2, User, Landmark, Heart, HandCoins, Home, Users, Baby, Banknote, ScrollText,
  Link2, Eye, Server, Lock, X, ChevronRight, ArrowRight, Quote, Timer, ListChecks, MessageSquareQuote, BookOpenCheck,
} from "lucide-react";
import PoleNaStronieGlownej from "@/components/ui/PoleNaStronieGlownej";
import DokumentPrzyklad from "@/components/glowna/DokumentPrzyklad";
import Powitanie from "@/components/glowna/Powitanie";
import PRZYKLADY from "@/data/przyklady.json";
import type { WynikSzukania } from "@/lib/silnik";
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
  { nr: "01", ikona: PenLine, tytul: "Piszesz zwykłym zdaniem", tresc: "Bez operatorów, bez cudzysłowów, bez znajomości nazw aktów. Opisujesz problem tak, jak drugiemu człowiekowi — o każdej porze.", czas: "~10 s" },
  { nr: "02", ikona: Database, tytul: "Wyszukiwarka szuka za Ciebie", tresc: "Model dobiera frazy, wykonuje od czterech do siedmiu zapytań w bazie, nietrafione przeformułowuje. Widzisz jawny ślad każdego.", czas: "1–3 min" },
  { nr: "03", ikona: FileText, tytul: "Dostajesz materiał ze źródłem", tresc: "Przepisy w pełnym brzmieniu, orzeczenia z sygnaturą, każde zdanie odpowiedzi z kotwicą. Do zapisania albo pobrania jako PDF.", czas: "od razu", akcent: true },
];

const PUNKTY = [
  { ikona: Link2, mocne: "Kotwica przy każdym zdaniu", reszta: "oznaczenie jednostki albo sygnatura, z której zdanie wynika." },
  { ikona: Eye, mocne: "Jawny ślad kwerendy", reszta: "lista zapytań, które naprawdę padły, z liczbą trafień." },
  { ikona: ScrollText, mocne: "Brzmienie, nie streszczenie", reszta: "przepis z metryką i stanem obowiązywania, orzeczenie z tezą i datą." },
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

const WIARYGODNOSC = [
  { ikona: Link2, tytul: "Źródło przy każdym zdaniu", tresc: "Widok odrzuca zdanie bez kotwicy do jednostki redakcyjnej albo sygnatury. Model nie ma prawa podać źródła spoza wyniku wyszukiwania." },
  { ikona: Server, tytul: "Baza na własnych serwerach w UE", tresc: "Orzeczenia, przepisy i komentarze leżą na serwerach Danaco w Unii Europejskiej. Treść pytania nie opuszcza infrastruktury poza bieg modelu." },
  { ikona: Lock, tytul: "Konto bez hasła", tresc: "Logowanie jednorazowym linkiem z listu. Nie ma hasła do wycieku, nie ma karty do zapisania w okresie bezpłatnym." },
  { ikona: Clock, tytul: "Aktualizacja bezpośrednia", tresc: "Nowe orzeczenia trafiają do bazy od razu po pobraniu ze źródeł publicznych, bez poczekalni. Stan bazy widać na każdej stronie." },
];

const SADY: { kod: string; nazwa: string; n: string }[] = [
  { kod: "sn", nazwa: "Sąd Najwyższy", n: "201 732" },
  { kod: "sa", nazwa: "Sądy apelacyjne", n: "89 424" },
  { kod: "so", nazwa: "Sądy okręgowe", n: "158 629" },
  { kod: "sr", nazwa: "Sądy rejonowe", n: "30 645" },
  { kod: "nsa", nazwa: "NSA", n: "445 957" },
  { kod: "wsa", nazwa: "Wojewódzkie sądy administracyjne", n: "1 802 482" },
  { kod: "tk", nazwa: "Trybunał Konstytucyjny", n: "13 377" },
  { kod: "kio", nazwa: "Krajowa Izba Odwoławcza", n: "22 094" },
  { kod: "interpretacje", nazwa: "Interpretacje podatkowe", n: "198 254" },
];

type Bieg = { pytanie: string; wynik: WynikSzukania; czas_ms?: number };
const BIEGI = (PRZYKLADY as unknown as Bieg[]).slice(0, 3);
const PYTANIA = FAQ.flatMap((g) => g.pytania).slice(0, 10);

function Znaczek() {
  return <span className="g-znaczek" aria-hidden="true"><span className="g-znaczek-a">Danaco</span> <span className="g-znaczek-b">LEX</span></span>;
}

export default function Strona() {
  return (
    <>
      <Powitanie />

      {/* HERO — wlasne zdjecie z pakietu pod gradientem jak w e-kancelarii */}
      <section className="hero g-hero">
        <div className="g-hero__foto" aria-hidden="true" />
        <div className="g-hero__cien" aria-hidden="true" />
        <div className="g-hero__tresc lx-pojemnik lx-pojemnik--szeroki">
          <div className="g-hero__kolumna">
            <p className="g-hero__marka"><span className="g-hero__marka-a">Danaco</span> <span className="g-hero__marka-b">LEX</span></p>
            <p className="g-hero__nad">Baza polskiego prawa z wyszukiwarką, która szuka za Ciebie</p>
            <h1 className="g-hero__tytul">Nie musisz umieć szukać.<br /><em>Napisz, czego potrzebujesz.</em></h1>
            <p className="g-hero__lead">
              Zwykłe zdanie zamiast kwerendy. Danaco LEX ułoży zapytania, wykona je w bazie
              {" "}{liczba(STAN_BAZY.orzeczenia)} orzeczeń i {liczba(STAN_BAZY.artykuly)} przepisów i wróci
              z materiałem, w którym każde zdanie ma źródło.
            </p>
            <div className="g-hero__cta">
              <Link href="/rejestracja" className="g-btn g-btn--zielony">Wypróbuj {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;</Link>
              <Link href="/przyklady" className="g-btn g-btn--zloty-obrys">Zobacz przykładowy wynik</Link>
            </div>
            <p className="g-hero__cena"><strong>{OKRES_PROBNY_DNI} dni</strong> — bezpłatnie, bez karty <i>&middot;</i> <strong>{PRO.cena}</strong> — miesięcznie po okresie próbnym <i>&middot;</i> wynik w 1–3 min</p>
          </div>
        </div>
        <div className="g-hero__pasek">
          <div className="g-hero__pasek-rzad lx-pojemnik lx-pojemnik--szeroki">
            {ZAUFANIE.map((z) => (<span key={z.text} className="g-hero__zaufanie"><z.ikona size={14} strokeWidth={2} aria-hidden="true" />{z.text}</span>))}
          </div>
        </div>
      </section>

      {/* TRZY KROKI */}
      <section id="jak-to-dziala" className="g-sekcja">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <p className="g-nad">Jak to działa</p>
          <h2 className="g-tytul">Trzy kroki. Bez kwerend</h2>
          <p className="g-lead">Nie musisz znać operatorów ani nazw aktów. Opisujesz problem — resztą zajmuje się wyszukiwarka</p>
          <ol className="g-kroki lista-czysta">
            {KROKI.map((k, i) => (
              <li key={k.nr} className="g-krok">
                <div className={`g-krok__karta${k.akcent ? " g-krok__karta--akcent" : ""}`}>
                  <Znaczek />
                  <span className="g-krok__numer" aria-hidden="true">{k.nr}</span>
                  <span className="g-krok__ikona"><k.ikona size={20} strokeWidth={1.75} aria-hidden="true" /></span>
                  <h3 className="g-krok__tytul">{k.tytul}</h3>
                  <p className="g-krok__tresc">{k.tresc}</p>
                  <span className="g-krok__czas">⚡ {k.czas}</span>
                </div>
                {i < KROKI.length - 1 && <span className="g-krok__strzalka" aria-hidden="true"><ChevronRight size={14} /></span>}
              </li>
            ))}
          </ol>
          <div className="g-cta">
            <Link href="/rejestracja" className="g-btn g-btn--zielony">Wypróbuj {OKRES_PROBNY_DNI} dni <ArrowRight size={16} aria-hidden="true" /></Link>
            <Link href="/przyklady" className="g-btn g-btn--zloty-obrys">Zobacz przykładowe biegi</Link>
          </div>
        </div>
      </section>

      {/* CO DOSTAJESZ — dokument z prawdziwych biegow */}
      <section className="g-sekcja g-sekcja--tlo">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-podglad">
          <div>
            <p className="g-nad">Co dostajesz</p>
            <h2 className="g-tytul">Materiał źródłowy, nie ogólniki</h2>
            <p className="g-lead">Odpowiedź jest tablicą zdań, a nie esejem. Każde zdanie ma kotwicę, każdy przepis pełne brzmienie, każde orzeczenie sygnaturę i datę.</p>
            <div className="g-minikarty">
              <div className="g-minikarta"><Znaczek /><Library size={20} aria-hidden="true" /><h3>Repozytorium prawa</h3><p>Akty w wersjach czasowych, orzeczenia przypięte do jednostek, komentarze, linie, klauzule.</p></div>
              <div className="g-minikarta"><Znaczek /><Search size={20} aria-hidden="true" /><h3>Wynik z kotwicami</h3><p>Zdania ze źródłem, ślad kwerendy, przepisy i orzeczenia. PDF do pobrania.</p></div>
            </div>
            <div className="g-punkty">
              {PUNKTY.map((p) => (
                <div key={p.mocne} className="g-punkt"><p.ikona size={18} aria-hidden="true" /><p><strong>{p.mocne}</strong> — {p.reszta}</p></div>
              ))}
            </div>
            <div className="g-zastrzezenie">Wyszukiwarka nie rozstrzyga sprawy i nie udziela porady prawnej. Podaje materiał źródłowy i wskazuje, co z niego wynika dla zadanego pytania.</div>
          </div>
          <div className="g-dokument-w"><DokumentPrzyklad /></div>
        </div>
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <div className="g-cta">
            <Link href="/rejestracja" className="g-btn g-btn--zielony">Zadaj pierwsze pytanie — bezpłatnie</Link>
            <Link href="/przyklady" className="g-btn g-btn--zloty-obrys">Zobacz pełne biegi</Link>
          </div>
        </div>
      </section>

      {/* CIEMNY PAS Z WYSZUKIWARKA */}
      <section className="g-pas">
        <div className="g-pas__tresc">
          <span className="g-pas__nad"><Database size={15} aria-hidden="true" /> Baza prawa Danaco LEX</span>
          <h2 className="g-pas__tytul">Zadaj pytanie bazie</h2>
          <p className="g-pas__lead">{liczba(STAN_BAZY.orzeczenia)} orzeczeń i {liczba(STAN_BAZY.artykuly)} przepisów. Opisz zagadnienie własnymi słowami — wyszukiwarka szuka po znaczeniu, nie tylko po słowach. Po zalogowaniu przejdziesz prosto do wyniku.</p>
          <PoleNaStronieGlownej />
        </div>
      </section>

      {/* DLA KOGO */}
      <section className="g-sekcja">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-dla">
          <div>
            <p className="g-nad">Dla kogo</p>
            <h2 className="g-tytul">Dla Ciebie, jeśli</h2>
            <p className="g-lead">Ta sama baza i ta sama wyszukiwarka — inne pytania.</p>
            <div className="g-hero__cta" style={undefined}>
              <Link href="/rejestracja" className="g-btn g-btn--zielony g-btn--maly">Załóż konto <ArrowRight size={14} aria-hidden="true" /></Link>
              <Link href="/dla-kancelarii" className="g-btn g-btn--zloty-obrys g-btn--maly">Dla instytucji</Link>
            </div>
          </div>
          <ul className="lista-czysta g-dla__lista">
            {DLA_KOGO.map((d) => (
              <li key={d.tytul} className="g-dla__poz"><d.ikona size={18} strokeWidth={2} aria-hidden="true" /><div><h3>{d.tytul}</h3><p>{d.tresc}</p></div></li>
            ))}
          </ul>
        </div>
      </section>

      {/* ZAGADNIENIA — trzy kolumny jak „Rodzaje spraw" */}
      <section id="zagadnienia" className="g-sekcja g-sekcja--tlo">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <p className="g-nad">Zagadnienia</p>
          <h2 className="g-tytul">Nie wiesz, jak to nazwać?</h2>
          <p className="g-lead">Zacznij od zagadnienia — każde prowadzi do wyszukiwarki z gotowym pytaniem.</p>
          <ol className="g-zag lista-czysta">
            {ZAGADNIENIA.slice(0, 12).map((z, i) => {
              const Ikona = IKONY_GALEZI[z.galaz] || Scale;
              return (
                <li key={z.slug}>
                  <Link href={`/zagadnienia/${z.slug}`} className="g-zag__karta">
                    <Znaczek />
                    <span className="g-zag__linia" aria-hidden="true" />
                    <span className="g-zag__numer" aria-hidden="true">{String(i + 1).padStart(2, "0")}</span>
                    <span className="g-zag__ikona"><Ikona size={22} strokeWidth={2} aria-hidden="true" /></span>
                    <h3 className="g-zag__tytul">{z.tytul}</h3>
                    <p className="g-zag__opis">{z.skrot}</p>
                    <span className="g-zag__wiecej">Dowiedz się więcej <ArrowRight size={12} aria-hidden="true" /></span>
                  </Link>
                </li>
              );
            })}
          </ol>
          <p className="g-uwaga">Nie widzisz swojego tematu? Wyszukiwarka nie potrzebuje kategorii — <Link href="/zagadnienia">wszystkie zagadnienia</Link> albo <Link href="/szukaj">zadaj pytanie wprost</Link>.</p>
        </div>
      </section>

      {/* DWA PRODUKTY */}
      <section className="g-sekcja">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <p className="g-nad">Dwa produkty</p>
          <h2 className="g-tytul">Osobno przeglądasz, osobno pytasz</h2>
          <p className="g-lead g-lead--szeroki">Repozytorium jest do czytania prawa. Wyszukiwarka jest do pytania o nie. Oba pracują na tej samej bazie.</p>
          <div className="g-produkty">
            <div className="g-produkt">
              <Znaczek />
              <span className="g-produkt__ikona"><Library size={22} strokeWidth={1.75} aria-hidden="true" /></span>
              <p className="g-produkt__nad">Produkt pierwszy</p>
              <h3 className="g-produkt__tytul">Repozytorium prawa</h3>
              <p className="g-produkt__tresc">Akty, przepisy w wersjach czasowych, orzecznictwo, komentarze, linie orzecznicze i klauzule niedozwolone — powiązane ze sobą, nie rozsypane po portalach.</p>
              <ul className="g-produkt__lista">
                {[`${liczbaZ(STAN_BAZY.akty, AKTY)} z metryką i stanem obowiązywania`, "Co sądy mówiły o tym artykule — orzeczenia przypięte do jednostki", "Orzeczenie do pliku PDF z tezą i pełnym uzasadnieniem"].map((x) => (
                  <li key={x}><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{x}</span></li>
                ))}
              </ul>
              <div className="g-produkt__akcje"><Link href="/repozytorium" className="g-btn g-btn--zielony g-btn--maly">Poznaj repozytorium <ArrowRight size={14} aria-hidden="true" /></Link><Link href="/repo" className="g-btn g-btn--zloty-obrys g-btn--maly">Wejdź</Link></div>
            </div>
            <div className="g-produkt">
              <Znaczek />
              <span className="g-produkt__ikona"><Search size={22} strokeWidth={1.75} aria-hidden="true" /></span>
              <p className="g-produkt__nad">Produkt drugi</p>
              <h3 className="g-produkt__tytul">Inteligentna wyszukiwarka</h3>
              <p className="g-produkt__tresc">Piszesz zwykłym zdaniem, a system dobiera frazy, wykonuje zapytania i wraca z materiałem, w którym każde zdanie ma źródło.</p>
              <ul className="g-produkt__lista">
                {["Od czterech do siedmiu zapytań na jedno pytanie", "Jawny ślad kwerendy: co sprawdzono i ile dało trafień", "Ścieżka wyszukiwania — kolejny krok pogłębia wątek"].map((x) => (
                  <li key={x}><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{x}</span></li>
                ))}
              </ul>
              <div className="g-produkt__akcje"><Link href="/wyszukiwarka" className="g-btn g-btn--zielony g-btn--maly">Poznaj wyszukiwarkę <ArrowRight size={14} aria-hidden="true" /></Link><Link href="/szukaj" className="g-btn g-btn--zloty-obrys g-btn--maly">Zadaj pytanie</Link></div>
            </div>
          </div>
        </div>
      </section>

      {/* CENNIK */}
      <section className="g-sekcja g-sekcja--tlo" id="cennik">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-cennik">
          <div>
            <p className="g-nad">Cennik</p>
            <h2 className="g-tytul">Jedna cena. <em>Bez widełek.</em></h2>
            <p className="g-lead" style={undefined}>{OKRES_PROBNY_DNI} dni bezpłatnie, potem {PRO.cena} miesięcznie. Rezygnacja z panelu, bez okresu wypowiedzenia. Strony tematyczne, słownik i dokumenty zostają otwarte.</p>
            <ul className="g-cennik__argumenty">
              <li><Clock size={15} strokeWidth={2} aria-hidden="true" /> Bez karty w okresie bezpłatnym</li>
              <li><Wallet size={15} strokeWidth={2} aria-hidden="true" /> Faktura do każdej płatności</li>
              <li><KeyRound size={15} strokeWidth={2} aria-hidden="true" /> Konto bez hasła — logowanie linkiem</li>
            </ul>
          </div>
          <div className="g-cennik__karta g-cennik__karta--reczne">
            <p className="g-cennik__nazwa">Ręczne szukanie</p>
            <p className="g-cennik__cena">godziny</p>
            <p className="g-cennik__opis">ISAP, portale orzeczeń SN, sądów powszechnych, NSA i KIO — każdy osobno, każdy ze swoją składnią.</p>
            <ul className="g-cennik__lista g-cennik__lista--minus">
              <li><X size={14} aria-hidden="true" /> Sam układasz i poprawiasz kwerendy</li>
              <li><X size={14} aria-hidden="true" /> Orzeczenia i przepisy w różnych źródłach</li>
              <li><X size={14} aria-hidden="true" /> Nie wiesz, czego nie sprawdziłeś</li>
              <li><X size={14} aria-hidden="true" /> Brzmienie na dzień zdarzenia trzeba rekonstruować</li>
            </ul>
          </div>
          <div className="g-cennik__karta g-cennik__karta--pro">
            <span className="g-cennik__odznaka">Lepsza opcja</span>
            <p className="g-cennik__nazwa">Danaco LEX · {PRO.nazwa}</p>
            <p className="g-cennik__cena">{PRO.cena}<small>/ {PRO.okres}</small></p>
            <p className="g-cennik__opis">Pierwsze {OKRES_PROBNY_DNI} dni bezpłatnie, bez karty. Jedna opłata — bez ukrytych kosztów.</p>
            <ul className="g-cennik__lista">
              {PRO.zawiera.slice(0, 6).map((x) => <li key={x}><Check size={14} strokeWidth={2.5} aria-hidden="true" /> {x}</li>)}
            </ul>
            <Link href="/rejestracja" className="g-btn g-btn--zielony g-btn--pelny">Zacznij {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;</Link>
            <p className="g-cennik__drobne"><Link href="/cennik">Pełny cennik</Link> · płatność kartą przez Stripe · rezygnacja w każdej chwili</p>
          </div>
        </div>
      </section>

      {/* WIARYGODNOSC (odpowiednik „Twoje dane sa bezpieczne") */}
      <section className="g-sekcja">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-dla">
          <div>
            <p className="g-nad">Wiarygodność</p>
            <h2 className="g-tytul">Skąd wiesz, że to prawda</h2>
            <p className="g-lead">Model nie ma prawa podać sygnatury spoza wyniku. Zdanie bez kotwicy jest odrzucane, zanim trafi na ekran.</p>
            <dl className="g-liczby">
              <div><dt>{liczba(STAN_BAZY.orzeczenia)}</dt><dd>orzeczeń w bazie</dd></div>
              <div><dt>{liczba(STAN_BAZY.artykuly)}</dt><dd>jednostek redakcyjnych</dd></div>
              <div><dt>24/7</dt><dd>dostępność</dd></div>
            </dl>
          </div>
          <ul className="lista-czysta g-dla__lista">
            {WIARYGODNOSC.map((w) => (
              <li key={w.tytul} className="g-dla__poz"><w.ikona size={18} strokeWidth={2} aria-hidden="true" /><div><h3>{w.tytul}</h3><p>{w.tresc}</p></div></li>
            ))}
          </ul>
        </div>
      </section>

      {/* PRZYKLADOWE BIEGI (odpowiednik „Sprawy, ktore pomoglismy wygrac") */}
      <section className="g-sekcja g-sekcja--tlo">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <p className="g-nad">Prawdziwe biegi</p>
          <h2 className="g-tytul">Pytania, na które baza już odpowiedziała</h2>
          <p className="g-lead g-lead--szeroki">Trzy wyniki wykonane kontem testowym, bez retuszu. Każde zdanie ma kotwicę, każdy bieg jawny ślad zapytań.</p>
          <div className="g-biegi">
            {BIEGI.map((b, i) => {
              const zdania = b.wynik.odpowiedz.filter((z) => z.kotwica);
              return (
                <Link key={i} href="/przyklady" className="g-bieg">
                  <p className="g-bieg__nad"><Quote size={13} aria-hidden="true" /> Bieg {i + 1}</p>
                  <p className="g-bieg__pytanie">{b.pytanie}</p>
                  <p className="g-bieg__zdanie">{zdania[0]?.zdanie}<span className="g-dok__kotwica">{zdania[0]?.kotwica}</span></p>
                  <div className="g-bieg__meta">
                    <span><Timer size={12} aria-hidden="true" /> <strong>{b.czas_ms ? `${Math.round(b.czas_ms / 1000)} s` : "—"}</strong></span>
                    <span><ListChecks size={12} aria-hidden="true" /> <strong>{b.wynik.zapytania.length}</strong> zapytań</span>
                    <span><MessageSquareQuote size={12} aria-hidden="true" /> <strong>{zdania.length}</strong> zdań z kotwicą</span>
                    <span><BookOpenCheck size={12} aria-hidden="true" /> <strong>{b.wynik.przepisy.length + b.wynik.orzeczenia.length}</strong> źródeł</span>
                  </div>
                </Link>
              );
            })}
          </div>
        </div>
      </section>

      {/* ORZECZNICTWO WEDLUG SADOW (odpowiednik miast) */}
      <section className="g-sekcja g-sady">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <h2 className="g-tytul" style={undefined}>Orzecznictwo według sądów</h2>
          <p className="g-lead" style={{ marginInline: "auto", maxWidth: "44rem" }}>Każdy zbiór ma osobny przegląd: zakres, liczby i przykładowe pytania, które prowadzą prosto do wyszukiwarki.</p>
          <ul className="g-sady__lista">
            {SADY.map((s) => (
              <li key={s.kod}><Link href={`/orzecznictwo/przeglad/${s.kod}`} className="g-sad"><Scale size={14} aria-hidden="true" /> {s.nazwa} <small>{s.n}</small></Link></li>
            ))}
          </ul>
        </div>
      </section>

      {/* PYTANIA */}
      <section className="g-sekcja g-sekcja--tlo" id="pytania">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-faq">
          <div>
            <p className="g-nad">Pytania</p>
            <h2 className="g-tytul">Częste pytania</h2>
            <p className="g-lead">Nie znalazłeś odpowiedzi? Napisz — odpowiadamy w dni robocze.</p>
            <div className="g-hero__cta"><Link href="/kontakt" className="g-btn g-btn--zloty-obrys g-btn--maly">Napisz do nas</Link><Link href="/faq" className="g-btn g-btn--zloty-obrys g-btn--maly">Wszystkie pytania</Link></div>
          </div>
          <div className="g-faq__lista">
            {PYTANIA.map((p) => (
              <details key={p.p}><summary>{p.p}</summary><p className="g-faq__odp">{p.o}</p></details>
            ))}
          </div>
        </div>
      </section>

      {/* KONCOWE WEZWANIE */}
      <section className="lx-pojemnik g-koniec">
        <h2 className="g-koniec__tytul">Zacznij od jednego pytania — <em>wynik w minutę do trzech.</em></h2>
        <p className="g-koniec__lead">Rejestracja adresem poczty otwiera {OKRES_PROBNY_DNI} dni bezpłatnego dostępu do repozytorium i wyszukiwarki. Bez hasła, bez karty.</p>
        <div className="g-koniec__cta"><Link href="/rejestracja" className="g-btn g-btn--zielony">Wypróbuj {OKRES_PROBNY_DNI} dni bezpłatnie &rarr;</Link></div>
        <p className="g-koniec__chipy"><span><Check size={13} aria-hidden="true" /> Bez karty</span><span><Check size={13} aria-hidden="true" /> Bez hasła</span><span><Check size={13} aria-hidden="true" /> Rezygnacja w każdej chwili</span></p>
      </section>
    </>
  );
}
