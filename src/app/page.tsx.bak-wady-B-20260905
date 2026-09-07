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
  { ikona: Search, text: "Szuka za Ciebie w przepisach i orzeczeniach" },
  { ikona: Scale, text: "Przy każdym zdaniu przepis albo wyrok" },
  { ikona: Layers, text: `${liczbaZ(STAN_BAZY.orzeczenia, ORZECZENIA)}, ${liczbaZ(STAN_BAZY.artykuly, PRZEPISY)}` },
  { ikona: ShieldCheck, text: "Konto bez hasła, logowanie e-mailem" },
];

const KROKI = [
  { nr: "01", ikona: PenLine, tytul: "Opisz, o co chodzi", tresc: "Własnymi słowami, jak koledze. Nie musisz znać numerów artykułów ani nazw ustaw — wystarczy jedno zdanie o Twojej sytuacji.", czas: "~10 s" },
  { nr: "02", ikona: Database, tytul: "Szukamy za Ciebie", tresc: "Wyszukiwarka sama układa kilka zapytań, przegląda ponad trzy miliony orzeczeń i przepisy, a nietrafione próby poprawia. Widzisz, co sprawdziła.", czas: "1–3 min" },
  { nr: "03", ikona: FileText, tytul: "Czytasz odpowiedź ze źródłami", tresc: "Krótkie zdania, a przy każdym konkretny przepis albo wyrok z sygnaturą. Pełne brzmienie przepisów, orzeczenia do pobrania w PDF.", czas: "od razu", akcent: true },
];

const PUNKTY = [
  { ikona: Link2, mocne: "Źródło przy każdym zdaniu", reszta: "numer artykułu albo sygnatura wyroku, z których to zdanie wynika." },
  { ikona: Eye, mocne: "Widzisz, czego szukaliśmy", reszta: "lista wykonanych zapytań z liczbą trafień — wiesz też, czego nie sprawdzono." },
  { ikona: ScrollText, mocne: "Pełne brzmienie, nie streszczenie", reszta: "przepis w aktualnym brzmieniu, orzeczenie z tezą i datą wydania." },
];

const DLA_KOGO = [
  { ikona: Gavel, tytul: "Prowadzisz kancelarię", tresc: "Potrzebujesz wyroków do konkretnego przepisu, nie listy tysiąca trafień do przejrzenia." },
  { ikona: GraduationCap, tytul: "Jesteś aplikantem albo studentem", tresc: "Piszesz pracę, przygotowujesz kazus, uczysz się do egzaminu — każde źródło możesz sprawdzić." },
  { ikona: Briefcase, tytul: "Pracujesz w dziale prawnym", tresc: "Umowy, klauzule, spory z kontrahentami. Odpowiedź z podstawą prawną, nie z pamięci." },
  { ikona: Building2, tytul: "Obsługujesz firmę albo urząd", tresc: "Decyzje, odwołania, zamówienia publiczne — wyroki sądów administracyjnych i Krajowej Izby Odwoławczej w jednym miejscu." },
  { ikona: User, tytul: "Masz własną sprawę", tresc: "Chcesz wiedzieć, co mówi prawo, zanim pójdziesz do prawnika — i przeczytać ten przepis samemu." },
  { ikona: Landmark, tytul: "Uczysz albo badasz", tresc: "Linie orzecznicze, klauzule niedozwolone i ponad trzy miliony orzeczeń jako materiał do pracy." },
];

const IKONY_GALEZI: Record<string, typeof Scale> = {
  "Prawo cywilne": Scale, "Postępowanie cywilne": Gavel, "Prawo konsumenckie": HandCoins, "Prawo pracy": Briefcase,
  "Prawo rodzinne": Heart, "Prawo karne": ShieldCheck, "Prawo administracyjne": Landmark, "Prawo gospodarcze": Building2,
  "Prawo spadkowe": ScrollText, "Prawo podatkowe": Banknote, "Egzekucja": Banknote, "Prawo mieszkaniowe": Home, "Rodzina": Users, "Dzieci": Baby,
};

const WIARYGODNOSC = [
  { ikona: Link2, tytul: "Źródło przy każdym zdaniu", tresc: "Zdanie bez wskazania przepisu albo wyroku nie trafia na ekran. Wyszukiwarka może powołać tylko to, co naprawdę znalazła w bazie." },
  { ikona: Server, tytul: "Baza na własnych serwerach w UE", tresc: "Orzeczenia, przepisy i komentarze leżą na serwerach Danaco w Unii Europejskiej. Twoje pytanie nie jest nigdzie sprzedawane ani wykorzystywane do reklam." },
  { ikona: Lock, tytul: "Konto bez hasła", tresc: "Logujesz się jednorazowym linkiem z e-maila. Nie ma hasła, które mogłoby wyciec, i nie prosimy o kartę przy zakładaniu konta." },
  { ikona: Clock, tytul: "Baza na bieżąco", tresc: "Nowe orzeczenia trafiają do bazy od razu po publikacji w zbiorach sądów. Datę stanu bazy widzisz na każdej stronie." },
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
            <p className="g-hero__nad">Baza polskiego prawa online</p>
            <h1 className="g-hero__tytul">Nie musisz umieć szukać.<br /><em>Napisz, czego potrzebujesz.</em></h1>
            <p className="g-hero__lead">
              Opisz sprawę własnymi słowami. Wyszukiwarka przejrzy za Ciebie ponad trzy miliony
              orzeczeń i wszystkie przepisy, a odpowiedź dostaniesz w krótkich zdaniach — przy każdym
              konkretny artykuł albo wyrok.
            </p>
            <div className="g-hero__cta">
              <Link href="/szukaj" className="g-btn g-btn--zielony">Zadaj pytanie &rarr;</Link>
              <Link href="/przyklady" className="g-btn g-btn--zloty-obrys">Zobacz przykładową odpowiedź</Link>
            </div>
            <p className="g-hero__cena"><strong>{liczba(STAN_BAZY.orzeczenia)}</strong> orzeczeń <i>&middot;</i> <strong>{liczba(STAN_BAZY.artykuly)}</strong> przepisów <i>&middot;</i> odpowiedź w 1–3 minuty</p>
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
          <h2 className="g-tytul">Trzy kroki. Bez komplikacji</h2>
          <p className="g-lead">Nie musisz znać przepisów ani umieć szukać w bazach prawa. Opisz, co się stało — resztą zajmie się wyszukiwarka.</p>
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
            <Link href="/szukaj" className="g-btn g-btn--zielony">Zadaj pytanie <ArrowRight size={16} aria-hidden="true" /></Link>
            <Link href="/przyklady" className="g-btn g-btn--zloty-obrys">Zobacz przykładowe odpowiedzi</Link>
          </div>
        </div>
      </section>

      {/* CO DOSTAJESZ — dokument z prawdziwych biegow */}
      <section className="g-sekcja g-sekcja--tlo">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-podglad">
          <div>
            <p className="g-nad">Co dostajesz</p>
            <h2 className="g-tytul">Konkretne źródła, nie ogólniki</h2>
            <p className="g-lead">Odpowiedź to kilka krótkich zdań, a nie wypracowanie. Przy każdym zdaniu przepis albo wyrok, każdy przepis w pełnym brzmieniu, każdy wyrok z sygnaturą i datą.</p>
            <div className="g-minikarty">
              <div className="g-minikarta"><Znaczek /><Library size={20} aria-hidden="true" /><h3>Biblioteka prawa</h3><p>Ustawy w brzmieniu z dowolnej daty, wyroki przypięte do artykułów, komentarze, linie orzecznicze, klauzule niedozwolone.</p></div>
              <div className="g-minikarta"><Znaczek /><Search size={20} aria-hidden="true" /><h3>Odpowiedź ze źródłami</h3><p>Zdania z przepisem albo wyrokiem, lista tego, co sprawdzono, orzeczenia do pobrania w PDF.</p></div>
            </div>
            <div className="g-punkty">
              {PUNKTY.map((p) => (
                <div key={p.mocne} className="g-punkt"><p.ikona size={18} aria-hidden="true" /><p><strong>{p.mocne}</strong> — {p.reszta}</p></div>
              ))}
            </div>
            <div className="g-zastrzezenie">Wyszukiwarka nie ocenia Twojej sprawy i nie zastępuje prawnika. Pokazuje, co mówią przepisy i sądy w podobnych sytuacjach — z dokładnym wskazaniem, gdzie to sprawdzić.</div>
          </div>
          <div className="g-dokument-w"><DokumentPrzyklad /></div>
        </div>
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <div className="g-cta">
            <Link href="/szukaj" className="g-btn g-btn--zielony">Zadaj pierwsze pytanie</Link>
            <Link href="/przyklady" className="g-btn g-btn--zloty-obrys">Zobacz pełne odpowiedzi</Link>
          </div>
        </div>
      </section>

      {/* CIEMNY PAS Z WYSZUKIWARKA */}
      <section className="g-pas">
        <div className="g-pas__tresc">
          <span className="g-pas__nad"><Database size={15} aria-hidden="true" /> Baza prawa Danaco LEX</span>
          <h2 className="g-pas__tytul">Zadaj pytanie bazie</h2>
          <p className="g-pas__lead">Ponad trzy miliony orzeczeń i wszystkie polskie przepisy. Opisz problem własnymi słowami — wyszukiwarka rozumie sens, nie tylko słowa. Po zalogowaniu przejdziesz prosto do odpowiedzi.</p>
          <PoleNaStronieGlownej />
        </div>
      </section>

      {/* DLA KOGO */}
      <section className="g-sekcja">
        <div className="lx-pojemnik lx-pojemnik--szeroki g-dla">
          <div>
            <p className="g-nad">Dla kogo</p>
            <h2 className="g-tytul">Dla Ciebie, jeśli</h2>
            <p className="g-lead">Ta sama baza i ta sama wyszukiwarka — każdy pyta o coś innego.</p>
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
          <p className="g-lead">Wybierz temat najbliższy Twojej sytuacji — każdy otwiera wyszukiwarkę z gotowym pytaniem.</p>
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
          <p className="g-uwaga">Nie widzisz swojego tematu? Wyszukiwarka nie potrzebuje kategorii — zobacz <Link href="/zagadnienia">wszystkie tematy</Link> albo <Link href="/szukaj">zadaj pytanie wprost</Link>.</p>
        </div>
      </section>

      {/* DWA PRODUKTY */}
      <section className="g-sekcja">
        <div className="lx-pojemnik lx-pojemnik--szeroki">
          <p className="g-nad">Dwa produkty</p>
          <h2 className="g-tytul">Osobno przeglądasz, osobno pytasz</h2>
          <p className="g-lead g-lead--szeroki">Biblioteka jest do czytania prawa. Wyszukiwarka jest do pytania o nie. Obie korzystają z tej samej bazy.</p>
          <div className="g-produkty">
            <div className="g-produkt">
              <Znaczek />
              <span className="g-produkt__ikona"><Library size={22} strokeWidth={1.75} aria-hidden="true" /></span>
              <p className="g-produkt__nad">Produkt pierwszy</p>
              <h3 className="g-produkt__tytul">Biblioteka prawa</h3>
              <p className="g-produkt__tresc">Ustawy w brzmieniu z dowolnej daty, wyroki, komentarze, linie orzecznicze i klauzule niedozwolone — powiązane ze sobą, a nie rozrzucone po kilku portalach.</p>
              <ul className="g-produkt__lista">
                {[`${liczbaZ(STAN_BAZY.akty, AKTY)} z informacją, czy przepis obowiązuje`, "Co sądy mówiły o tym artykule — wyroki przypięte do przepisu", "Każdy wyrok do pobrania w PDF, z tezą i pełnym uzasadnieniem"].map((x) => (
                  <li key={x}><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{x}</span></li>
                ))}
              </ul>
              <div className="g-produkt__akcje"><Link href="/repozytorium" className="g-btn g-btn--zielony g-btn--maly">Poznaj bibliotekę <ArrowRight size={14} aria-hidden="true" /></Link><Link href="/repo" className="g-btn g-btn--zloty-obrys g-btn--maly">Wejdź</Link></div>
            </div>
            <div className="g-produkt">
              <Znaczek />
              <span className="g-produkt__ikona"><Search size={22} strokeWidth={1.75} aria-hidden="true" /></span>
              <p className="g-produkt__nad">Produkt drugi</p>
              <h3 className="g-produkt__tytul">Inteligentna wyszukiwarka</h3>
              <p className="g-produkt__tresc">Piszesz zwykłym zdaniem, a wyszukiwarka sama układa zapytania, przegląda bazę i wraca z odpowiedzią, w której każde zdanie ma źródło.</p>
              <ul className="g-produkt__lista">
                {["Kilka zapytań do bazy na jedno Twoje pytanie", "Lista tego, co sprawdzono, i ile dało trafień", "Kolejne pytanie pogłębia wątek zamiast zaczynać od zera"].map((x) => (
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
            <p className="g-lead" style={undefined}>{OKRES_PROBNY_DNI} dni bezpłatnie, potem {PRO.cena} miesięcznie. Rezygnujesz jednym kliknięciem w panelu, bez okresu wypowiedzenia. Strony tematyczne i słownik zostają otwarte dla każdego.</p>
            <ul className="g-cennik__argumenty">
              <li><Clock size={15} strokeWidth={2} aria-hidden="true" /> Bez karty w okresie bezpłatnym</li>
              <li><Wallet size={15} strokeWidth={2} aria-hidden="true" /> Faktura do każdej płatności</li>
              <li><KeyRound size={15} strokeWidth={2} aria-hidden="true" /> Konto bez hasła — logowanie linkiem</li>
            </ul>
          </div>
          <div className="g-cennik__karta g-cennik__karta--reczne">
            <p className="g-cennik__nazwa">Ręczne szukanie</p>
            <p className="g-cennik__cena">godziny</p>
            <p className="g-cennik__opis">Sejmowa baza ustaw, osobne portale orzeczeń Sądu Najwyższego, sądów powszechnych i administracyjnych — każdy inaczej działa.</p>
            <ul className="g-cennik__lista g-cennik__lista--minus">
              <li><X size={14} aria-hidden="true" /> Sam wymyślasz hasła i poprawiasz je, gdy nie trafią</li>
              <li><X size={14} aria-hidden="true" /> Wyroki i przepisy w kilku różnych miejscach</li>
              <li><X size={14} aria-hidden="true" /> Nie wiesz, czego nie sprawdziłeś</li>
              <li><X size={14} aria-hidden="true" /> Brzmienie przepisu sprzed lat trzeba składać samemu</li>
            </ul>
          </div>
          <div className="g-cennik__karta g-cennik__karta--pro">
            <span className="g-cennik__odznaka">Lepsza opcja</span>
            <p className="g-cennik__nazwa">Danaco LEX · {PRO.nazwa}</p>
            <p className="g-cennik__cena">{PRO.cena}<small>/ {PRO.okres}</small></p>
            <p className="g-cennik__opis">Jedna opłata miesięczna — bez ukrytych kosztów i bez umowy na czas określony.</p>
            <ul className="g-cennik__lista">
              {PRO.zawiera.slice(0, 6).map((x) => <li key={x}><Check size={14} strokeWidth={2.5} aria-hidden="true" /> {x}</li>)}
            </ul>
            <Link href="/rejestracja" className="g-btn g-btn--zielony g-btn--pelny">Załóż konto &rarr;</Link>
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
            <p className="g-lead">Wyszukiwarka może powołać tylko wyroki i przepisy, które naprawdę znalazła. Zdanie bez źródła nie trafia na ekran.</p>
            <dl className="g-liczby">
              <div><dt>{liczba(STAN_BAZY.orzeczenia)}</dt><dd>orzeczeń w bazie</dd></div>
              <div><dt>{liczba(STAN_BAZY.artykuly)}</dt><dd>przepisów w bazie</dd></div>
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
          <p className="g-nad">Prawdziwe odpowiedzi</p>
          <h2 className="g-tytul">Pytania, na które baza już odpowiedziała</h2>
          <p className="g-lead g-lead--szeroki">Trzy odpowiedzi wykonane naprawdę, bez retuszu. Przy każdym zdaniu źródło, pod każdą odpowiedzią lista tego, co sprawdzono.</p>
          <div className="g-biegi">
            {BIEGI.map((b, i) => {
              const zdania = b.wynik.odpowiedz.filter((z) => z.kotwica);
              return (
                <Link key={i} href="/przyklady" className="g-bieg">
                  <p className="g-bieg__nad"><Quote size={13} aria-hidden="true" /> Pytanie {i + 1}</p>
                  <p className="g-bieg__pytanie">{b.pytanie}</p>
                  <p className="g-bieg__zdanie">{zdania[0]?.zdanie}<span className="g-dok__kotwica">{zdania[0]?.kotwica}</span></p>
                  <div className="g-bieg__meta">
                    <span><Timer size={12} aria-hidden="true" /> <strong>{b.czas_ms ? `${Math.round(b.czas_ms / 1000)} s` : "—"}</strong></span>
                    <span><ListChecks size={12} aria-hidden="true" /> <strong>{b.wynik.zapytania.length}</strong> zapytań</span>
                    <span><MessageSquareQuote size={12} aria-hidden="true" /> <strong>{zdania.length}</strong> zdań ze źródłem</span>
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
          <h2 className="g-tytul" style={undefined}>Wyroki według sądów</h2>
          <p className="g-lead" style={{ marginInline: "auto", maxWidth: "44rem" }}>Każdy sąd ma osobny przegląd: co znajdziesz, ile tego jest i przykładowe pytania, które prowadzą prosto do wyszukiwarki.</p>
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
        <h2 className="g-koniec__tytul">Zadaj pierwsze pytanie — <em>odpowiedź w kilka minut.</em></h2>
        <p className="g-koniec__lead">Wystarczy adres e-mail, żeby założyć konto. Bez hasła, bez zobowiązań.</p>
        <div className="g-koniec__cta"><Link href="/szukaj" className="g-btn g-btn--zielony">Zadaj pytanie &rarr;</Link></div>
        <p className="g-koniec__chipy"><span><Check size={13} aria-hidden="true" /> Bez hasła</span><span><Check size={13} aria-hidden="true" /> Źródło przy każdym zdaniu</span><span><Check size={13} aria-hidden="true" /> Rezygnacja w każdej chwili</span></p>
      </section>
    </>
  );
}
