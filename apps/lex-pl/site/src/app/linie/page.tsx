import type { Metadata } from "next";
import Link from "next/link";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Linie orzecznicze",
  description: `${liczba(STAN_BAZY.linie)} linii orzeczniczych: ustalone kierunki wykładni z listą orzeczeń, które je tworzą, razem z rozbieżnościami.`,
  alternates: { canonical: "https://danaco-lex.pl/linie" },
  openGraph: {
    title: "Linie orzecznicze",
    description: `${liczba(STAN_BAZY.linie)} linii orzeczniczych: ustalone kierunki wykładni z listą orzeczeń, które je tworzą, razem z rozbieżnościami.`,
    url: "https://danaco-lex.pl/linie",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const DZIEDZINY = [["cywilne", "Prawo cywilne i postępowanie"], ["administracyjne", "Prawo i postępowanie administracyjne"], ["karne", "Prawo karne"], ["pracy-i-ubezpieczen", "Prawo pracy i ubezpieczeń"], ["gospodarcze", "Prawo gospodarcze"]];

export default function Strona() {
  return (
    <>
      <HeroPodstrony nadtytul="Repozytorium · linie orzecznicze" tytul="Linie" wyrozniony="orzecznicze" lead={<>{liczba(STAN_BAZY.linie)} opracowań, z których każde spina orzeczenia rozstrzygające to samo zagadnienie — razem z rozbieżnościami. Odpowiedź na pytanie „jak sądy zwykle to rozstrzygają”, zanim zaczniesz czytać sto uzasadnień.</>} dzialania={[{ href: "/repo/linie", nazwa: <>Otwórz linie &rarr;</>, glowne: true }, { href: "/orzecznictwo", nazwa: "Orzecznictwo w bazie" }]} />
      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Dziedziny</p>
        <h2 className="sekcja__tytul">Wejdź od dziedziny</h2>
        <ul className="lista-czysta repo-sady">{DZIEDZINY.map(([k, n]) => <li key={k}><Link href={`/repo/linie?dziedzina=${k}`} className="lx-karta repo-sady__poz"><span className="repo-sady__nazwa">{n}</span><span className="repo-sady__n">&rarr;</span></Link></li>)}</ul>
        <p className="konto__drobne">Linie są dostępne po zalogowaniu. Każda linia prowadzi do orzeczeń w bazie; sygnatury spoza bazy są oznaczone.</p>
      </section>
    </>
  );
}
