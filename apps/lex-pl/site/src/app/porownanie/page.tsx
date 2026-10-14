import type { Metadata } from "next";
import Link from "next/link";
import { Check, X, Minus } from "lucide-react";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import { STAN_BAZY, liczba } from "@/data/baza";
import { PRO, OKRES_PROBNY_DNI } from "@/data/cennik";

export const metadata: Metadata = {
  title: "Danaco LEX a ręczne szukanie",
  description: "Porównanie: ISAP, portale orzeczeń SN, sądów powszechnych, NSA i KIO wobec jednej bazy z wyszukiwarką, która układa zapytania za Ciebie.",
  alternates: { canonical: "https://danaco-lex.pl/porownanie" },
  openGraph: {
    title: "Danaco LEX a ręczne szukanie",
    description: "Porównanie: ISAP, portale orzeczeń SN, sądów powszechnych, NSA i KIO wobec jednej bazy z wyszukiwarką, która układa zapytania za Ciebie.",
    url: "https://danaco-lex.pl/porownanie",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const WIERSZE: { cecha: string; reczne: string | boolean; lex: string | boolean }[] = [
  { cecha: "Kto układa zapytania", reczne: "Ty — osobno w każdym portalu, każdy ma inną składnię", lex: "Wyszukiwarka: od czterech do siedmiu zapytań na jedno pytanie" },
  { cecha: "Źródła w jednym miejscu", reczne: false, lex: `Przepisy, ${liczba(STAN_BAZY.orzeczenia)} orzeczeń, komentarze, linie, klauzule` },
  { cecha: "Orzecznictwo do konkretnego artykułu", reczne: "Ręczne przeglądanie trafień pełnotekstowych", lex: "16 mln powiązań orzeczenie–przepis; wejście od strony jednostki" },
  { cecha: "Brzmienie przepisu na dzień zdarzenia", reczne: "Rekonstrukcja z Dziennika Ustaw", lex: "Wersje czasowe aktu w metryce" },
  { cecha: "Wiedza o tym, czego nie sprawdzono", reczne: false, lex: "Pełna lista sprawdzonych zapytań z liczbą trafień" },
  { cecha: "Zdanie bez źródła", reczne: "Możliwe — zależy od Ciebie", lex: "Nie trafia na ekran" },
  { cecha: "Orzeczenie do akt", reczne: "Kopiuj–wklej", lex: "PDF z tezą, autotezą i pełnym uzasadnieniem" },
  { cecha: "Czas na typowe pytanie", reczne: "od 30 minut do kilku godzin", lex: "od minuty do trzech" },
  { cecha: "Koszt", reczne: "Twój czas", lex: `${PRO.cena} miesięcznie, bez umowy na czas określony` },
  { cecha: "Zastępuje adwokata lub radcę prawnego", reczne: false, lex: false },
];

function Kom({ w }: { w: string | boolean }) {
  if (w === true) return <span className="por__tak"><Check size={16} aria-hidden="true" /> tak</span>;
  if (w === false) return <span className="por__nie"><X size={16} aria-hidden="true" /> nie</span>;
  return <span>{w}</span>;
}

export default function Strona() {
  return (
    <>
      <HeroPodstrony nadtytul="Porównanie" tytul="Ręczne szukanie" wyrozniony="a Danaco LEX" lead={<>Ta sama praca: znaleźć przepis, orzecznictwo do niego i sprawdzić, czy nic nie umknęło. Różnica jest w tym, kto ją wykonuje i co zostaje po drodze.</>} dzialania={[{ href: "/rejestracja", nazwa: <>Załóż konto &rarr;</>, glowne: true }, { href: "/przyklady", nazwa: "Przykładowe odpowiedzi" }]} />
      <section className="sekcja lx-pojemnik">
        <div className="przewijana">
          <table className="tabela por">
            <thead><tr><th>Cecha</th><th>Ręczne szukanie (ISAP, portale sądów)</th><th>Danaco LEX</th></tr></thead>
            <tbody>{WIERSZE.map((w) => (<tr key={w.cecha}><th scope="row">{w.cecha}</th><td><Kom w={w.reczne} /></td><td><Kom w={w.lex} /></td></tr>))}</tbody>
          </table>
        </div>
        <p className="konto__drobne"><Minus size={12} aria-hidden="true" /> Ostatni wiersz jest celowy: ani portale, ani Danaco LEX nie udzielają porady prawnej. Serwis podaje przepisy i wyroki i wskazuje, co z niego wynika. <Link href="/granice">Czego nie robimy</Link>.</p>
      </section>
      <section className="sekcja sekcja--tlo"><div className="lx-pojemnik">
        <p className="sekcja__nad">Uczciwie</p>
        <h2 className="sekcja__tytul">Czego ręczne szukanie robi lepiej</h2>
        <div className="siatka siatka--3">
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Kompletność zbiorów urzędowych</h3><p className="repo__opis">Portal Orzeczeń Sądów Powszechnych i ISAP są źródłami pierwotnymi. Baza Danaco LEX pochodzi z tych zbiorów, ale nie jest kompletna — zob. <Link href="/o-bazie">co jest w bazie</Link>.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Brzmienie z publikatora</h3><p className="repo__opis">Przed powołaniem przepisu w piśmie sprawdź brzmienie w Dzienniku Ustaw. Serwis podaje datę odniesienia właśnie po to.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Sprawy nietypowe</h3><p className="repo__opis">Przy zagadnieniu bez orzecznictwa wyszukiwarka wraca z pustą listą — i mówi o tym wprost. Wtedy zostaje lektura komentarzy i doktryny.</p></div>
        </div>
      </div></section>
    </>
  );
}
