import type { Metadata } from "next";
import Link from "next/link";
import HeroPodstrony from "@/components/layout/HeroPodstrony";
import PRZYKLADY from "@/data/przyklady.json";
import type { WynikSzukania } from "@/lib/silnik";
import { OKRES_PROBNY_DNI } from "@/data/cennik";
import { nazwaNarzedzia } from "@/lib/narzedzia";

export const metadata: Metadata = {
  title: "Przykładowe odpowiedzi wyszukiwarki",
  description: "Prawdziwe wyniki wyszukiwarki Danaco LEX: pytanie zwykłym zdaniem, odpowiedź z źródłami, lista sprawdzonych zapytań, przepisy i orzeczenia — bez konta.",
  alternates: { canonical: "https://danaco-lex.pl/przyklady" },
  openGraph: {
    title: "Przykładowe odpowiedzi wyszukiwarki",
    description: "Prawdziwe wyniki wyszukiwarki Danaco LEX: pytanie zwykłym zdaniem, odpowiedź z źródłami, lista sprawdzonych zapytań, przepisy i orzeczenia — bez konta.",
    url: "https://danaco-lex.pl/przyklady",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

type Bieg = { pytanie: string; wynik: WynikSzukania; czas_ms?: number };
const BIEGI = PRZYKLADY as unknown as Bieg[];

export default function Strona() {
  return (
    <>
      <HeroPodstrony nadtytul="Wyszukiwarka · przykłady" tytul="Prawdziwe odpowiedzi," wyrozniony="nie makiety" lead={<>Poniżej wyniki wykonane w bazie kontem testowym {BIEGI[0]?.wynik._meta?.wykonano ? `w dniu ${BIEGI[0].wynik._meta.wykonano.slice(0, 10)}` : ""}. Nic nie zostało dopisane ani poprawione: to, co widzisz, to dokładnie to, co dostaje użytkownik — łącznie ze listą sprawdzonych zapytań i zdaniami, które mają źródło.</>} dzialania={[{ href: "/rejestracja", nazwa: <>Załóż konto &rarr;</>, glowne: true }, { href: "/jak-to-dziala", nazwa: "Jak to działa" }]} />
      {BIEGI.map((b, i) => (
        <section key={i} className={`sekcja ${i % 2 ? "sekcja--tlo" : ""}`}>
          <div className="lx-pojemnik">
            <p className="sekcja__nad">Odpowiedź {i + 1} · {b.wynik.zapytania.length} zapytań · {b.czas_ms ? `${Math.round(b.czas_ms / 1000)} s` : ""}</p>
            <h2 className="sekcja__tytul">„{b.pytanie}”</h2>
            <div className="lx-powloka dokument">
              <div className="dokument__tresc">
                <p className="lx-etykieta">Odpowiedź ze źródłami</p>
                {b.wynik.odpowiedz.filter((z) => z.kotwica).map((z, j) => (
                  <p key={j} className="dokument__zdanie">{z.zdanie}<span className="kotwica">{z.kotwica}</span></p>
                ))}
                <p className="lx-etykieta dokument__etykieta">Co sprawdziliśmy</p>
                <ul className="lista-czysta dokument__slad">
                  {b.wynik.zapytania.map((q, j) => <li key={j}><span>{nazwaNarzedzia(q.narzedzie)}</span> „{q.fraza}” <span className="dokument__trafien">{q.trafien} trafień</span></li>)}
                </ul>
                {(b.wynik.przepisy.length > 0 || b.wynik.orzeczenia.length > 0) && (
                  <div className="dokument__zrodla">
                    {b.wynik.przepisy.map((p, j) => <div key={"p" + j} className="dokument__zrodlo"><span className="lx-etykieta">Przepis</span><strong className="mono">{p.jednostka} {p.akt}</strong><span>{p.tytul}</span>{p.dlaczego && <span>{p.dlaczego}</span>}</div>)}
                    {b.wynik.orzeczenia.map((o, j) => <div key={"o" + j} className="dokument__zrodlo"><span className="lx-etykieta">Orzeczenie</span><strong className="mono">{o.sygnatura}</strong><span>{o.sad}{o.data ? ` · ${o.data}` : ""}</span>{o.dlaczego && <span>{o.dlaczego}</span>}</div>)}
                  </div>
                )}
                {b.wynik.dalej.length > 0 && (<><p className="lx-etykieta dokument__etykieta">Co dalej</p><div className="dokument__dalej">{b.wynik.dalej.map((d, j) => <span key={j}>{d}</span>)}</div></>)}
              </div>
              <div className="dokument__stopka"><span>Wynik wyszukiwarki Danaco LEX</span><span className="mono">{b.czas_ms ? `${Math.round(b.czas_ms / 1000)} s` : ""} · {b.wynik.zapytania.length} zapytań</span></div>
            </div>
          </div>
        </section>
      ))}
      <section className="sekcja lx-pojemnik">
        <p className="sekcja__nad">Czytaj krytycznie</p>
        <h2 className="sekcja__tytul">Co te przykłady pokazują, a czego nie</h2>
        <div className="siatka siatka--3">
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Pokazują</h3><p className="repo__opis">Jak wyszukiwarka układa zapytania, ile trafień daje każde i jak wygląda odpowiedź, w której każde zdanie ma źródło.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Nie pokazują</h3><p className="repo__opis">Twojej sprawy. To samo pytanie zadane innego dnia może dać inny dobór fraz i inne orzeczenia; baza rośnie codziennie.</p></div>
          <div className="lx-karta repo__karta"><h3 className="repo__nazwa">Zawsze sprawdź</h3><p className="repo__opis">Brzmienie przepisu w publikatorze i uzasadnienie orzeczenia w <Link href="/repo">bibliotece</Link>. Serwis nie udziela porady prawnej.</p></div>
        </div>
      </section>
    </>
  );
}
