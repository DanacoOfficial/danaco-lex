import type { Metadata } from "next";
import Link from "next/link";
import HeroPodstrony from "@/components/layout/HeroPodstrony";

export const metadata: Metadata = {
  title: "Klauzule niedozwolone — rejestr z wyszukiwarką",
  description: "7 463 klauzule niedozwolone z rejestru UOKiK: treść, sygnatura SOKiK, branża i data wpisu. Szukaj po słowach z klauzuli albo przeglądaj po branży.",
  alternates: { canonical: "https://danaco-lex.pl/klauzule" },
  openGraph: {
    title: "Klauzule niedozwolone — rejestr z wyszukiwarką",
    description: "7 463 klauzule niedozwolone z rejestru UOKiK: treść, sygnatura SOKiK, branża i data wpisu. Szukaj po słowach z klauzuli albo przeglądaj po branży.",
    url: "https://danaco-lex.pl/klauzule",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const BRANZE = [["HANDEL ELEKTRONICZNY", 1853], ["INNE USŁUGI", 1317], ["TURYSTYKA", 1126], ["NIERUCHOMOŚCI", 609], ["USŁUGI BANKOWE", 457], ["SPRZEDAŻ KONSUMENCKA", 456], ["SYSTEM ARGENTYŃSKI", 330], ["USŁUGI INTERNETOWE", 300]] as const;

export default function Strona() {
  return (
    <>
      <HeroPodstrony nadtytul="Biblioteka · klauzule niedozwolone" tytul="Rejestr klauzul" wyrozniony="niedozwolonych" lead={<>7 463 postanowienia wzorców umów uznane za niedozwolone — z treścią, sygnaturą Sądu Ochrony Konkurencji i Konsumentów, branżą i datą wpisu. Do sprawdzenia własnej umowy albo cudzego regulaminu.</>} dzialania={[{ href: "/repo/klauzule", nazwa: <>Otwórz rejestr &rarr;</>, glowne: true }, { href: "/zagadnienia/klauzule-niedozwolone", nazwa: "Czym są klauzule niedozwolone" }]} />
      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Branże</p>
        <h2 className="sekcja__tytul">Najliczniejsze działy rejestru</h2>
        <ul className="lista-czysta repo-sady">
          {BRANZE.map(([b, n]) => <li key={b}><Link href={`/repo/klauzule?branza=${encodeURIComponent(b)}`} className="lx-karta repo-sady__poz"><span className="repo-sady__nazwa">{b.charAt(0) + b.slice(1).toLowerCase()}</span><span className="repo-sady__n">{n.toLocaleString("pl-PL")}</span></Link></li>)}
        </ul>
      </section>
      <section className="sekcja sekcja--tlo"><div className="lx-pojemnik">
        <p className="sekcja__nad">Jak korzystać</p>
        <div className="siatka siatka--3">
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Szukaj po słowach</h3><p className="repo__opis">„odstąpienie od umowy”, „kara umowna”, „zmiana ceny” — wyszukiwanie pełnotekstowe po treści klauzuli, bez odmiany.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Przejdź do orzeczenia</h3><p className="repo__opis">Wpis prowadzi do orzeczenia SOKiK w bazie, gdy jest — z pełnym uzasadnieniem.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Zapytaj wyszukiwarkę</h3><p className="repo__opis">„czy klauzula o karze umownej 30% w umowie z konsumentem jest dozwolona” — odpowiedź ze źródłami do art. 385¹ KC i orzecznictwa.</p></div>
        </div>
        <p className="konto__drobne">Rejestr jest dostępny po zalogowaniu. Wpis w rejestrze dotyczy konkretnego wzorca i przedsiębiorcy; ocena innej umowy wymaga własnej analizy — serwis nie udziela porady prawnej.</p>
      </div></section>
    </>
  );
}
