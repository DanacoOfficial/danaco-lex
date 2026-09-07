import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY, liczba } from "@/data/baza";

export const metadata: Metadata = {
  title: "Jak działa wyszukiwarka",
  description:
    "Piszesz zwykłym zdaniem, wyszukiwarka układa i wykonuje zapytania w bazie prawa, a wynik " +
    "wraca ze wskazaniem źródła przy każdym zdaniu. Opis drogi zapytania od pola do bazy.",
  alternates: { canonical: "https://danaco-lex.pl/jak-to-dziala" },
  openGraph: {
    title: "Jak działa wyszukiwarka",
    description: "Piszesz zwykłym zdaniem, wyszukiwarka układa i wykonuje zapytania w bazie prawa, a wynik " +
    "wraca ze wskazaniem źródła przy każdym zdaniu. Opis drogi zapytania od pola do bazy.",
    url: "https://danaco-lex.pl/jak-to-dziala",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Zasada działania"
      tytul="Jak działa wyszukiwarka Danaco LEX"
      wprowadzenie="Zwykła wyszukiwarka wymaga, żebyś wiedział, czego szukasz i jak to nazwać. Ta odwraca układ: opisujesz problem, a pracę wyszukiwawczą wykonuje system."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "problem", nazwa: "Problem, który to rozwiązuje" },
        { id: "droga", nazwa: "Droga zapytania" },
        { id: "kotwice", nazwa: "Dlaczego każde zdanie ma źródło" },
        { id: "slad", nazwa: "Widzisz, czego szukano" },
        { id: "czas", nazwa: "Dlaczego to trwa" },
        { id: "czego-nie-robi", nazwa: "Czego wyszukiwarka nie zrobi" },
      ]}
    >
      <h2 id="problem">Problem, który to rozwiązuje</h2>
      <p>
        Bazy prawa są zbudowane dla osób, które umieją w nich szukać. Trzeba znać nazwę
        aktu, numer artykułu albo przynajmniej termin, którym ustawodawca posłużył się
        w danym miejscu. Kto tego nie wie, dostaje albo zero trafień, albo trzy tysiące.
      </p>
      <p>
        Danaco LEX zdejmuje ten wymóg. Wpisujesz zdanie po polsku — takie, jakim opisałbyś
        sprawę drugiemu człowiekowi. Reszta należy do systemu.
      </p>

      <h2 id="droga">Droga zapytania</h2>
      <p>
        Zapytanie przechodzi przez trzy maszyny, każda z inną rolą. Podział nie jest
        techniczną ozdobą: baza prawa nigdy nie jest wystawiona na sieć, a witryna nigdy
        nie sięga do niej wprost.
      </p>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Etap</th>
              <th>Gdzie</th>
              <th>Co się dzieje</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>1. Pole zapytania</td>
              <td>przeglądarka</td>
              <td>Rozpoznanie trybu wpisu: pytanie, sygnatura, przepis, pozycja dziennika.</td>
            </tr>
            <tr>
              <td>2. Witryna</td>
              <td>serwer witryn</td>
              <td>Sprawdzenie żądania, limit zapytań, przekazanie tunelem prywatnym.</td>
            </tr>
            <tr>
              <td>3. Silnik</td>
              <td>serwer zaplecza</td>
              <td>
                Wyszukiwarka dobiera frazy, wykonuje zwykle od czterech do siedmiu zapytań, czyta wyniki
                i składa odpowiedź.
              </td>
            </tr>
            <tr>
              <td>4. Baza</td>
              <td>serwer bazodanowy</td>
              <td>
                Wyszukiwanie pełnotekstowe i znaczeniowe w {liczba(STAN_BAZY.orzeczenia)}{" "}
                orzeczeniach i {liczba(STAN_BAZY.artykuly)} przepisach.
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <p>
        Szczegóły metody wyszukiwania — warstwa pełnotekstowa, warstwa znaczeniowa
        i sposób ich scalania — opisuje <Link href="/metodyka">Metodyka wyszukiwania</Link>.
      </p>

      <h2 id="kotwice">Dlaczego każde zdanie ma źródło</h2>
      <p>
        Wyszukiwarka potrafi napisać zdanie o prawie, które brzmi poprawnie i jest
        nieprawdziwe. To nie jest usterka do naprawienia lepszym promptem — to właściwość
        narzędzia. Dlatego serwis nie pyta wyszukiwarki o wiedzę, tylko o wykonanie wyszukiwania.
      </p>
      <p>
        Konsekwencja jest widoczna na ekranie: <strong>każde zdanie odpowiedzi ma źródło</strong>{" "}
        do artykułu albo sygnatury. Zdanie, dla którego wyszukiwarka nie wskazała
        źródła, nie trafia na ekran, a serwis pisze, ile
        takich zdań pominął.
      </p>
      <p>
        Jeśli baza nic nie zwróciła, dostajesz pustą listę i zdanie o tym wprost. Pusty
        wynik jest poprawną odpowiedzią. Wymyślona sygnatura nie jest.
      </p>

      <h2 id="slad">Widzisz, czego szukano</h2>
      <p>
        Skoro zapytania układa system, musisz wiedzieć, jakie padły — inaczej nie wiesz,
        czego <em>nie</em> sprawdzono. Pod każdą odpowiedzią jest rozwijana lista wykonanych
        zapytań: użyte narzędzie, dokładna fraza i liczba trafień.
      </p>
      <p>
        Tam też najszybciej zobaczysz, że pytanie było zbyt szerokie albo zbyt wąskie — i
        poprawisz je jednym kliknięciem w podpowiedź z sekcji „Co dalej".
      </p>

      <h2 id="czas">Dlaczego to trwa</h2>
      <p>
        Wyszukiwanie zajmuje zwykle od minuty do trzech minut. To nie jest
        opóźnienie sieci — to czas realnej pracy: kilka zapytań do bazy liczącej ponad trzy
        miliony orzeczeń, pobranie brzmienia przepisów i złożenie odpowiedzi.
      </p>
      <p>
        Dla porównania: samodzielne przejście tej samej ścieżki w klasycznej bazie zajmuje
        kilkanaście minut i wymaga wiedzy, od czego zacząć.
      </p>

      <h2 id="czego-nie-robi">Czego wyszukiwarka nie zrobi</h2>
      <ul>
        <li>Nie rozstrzygnie Twojej sprawy ani nie powie, czy wygrasz.</li>
        <li>Nie napisze pisma procesowego — od tego jest osobna usługa.</li>
        <li>Nie zastąpi adwokata ani radcy prawnego.</li>
        <li>Nie poda przepisu ani orzeczenia, którego nie ma w bazie.</li>
      </ul>
      <p>
        Pełne wyliczenie ograniczeń znajdziesz w <Link href="/granice">Granicach systemu</Link>.
      </p>
    </Dokument>
  );
}
