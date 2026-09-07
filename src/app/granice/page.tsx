import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Czego nie robimy",
  description:
    "Czego Danaco LEX nie robi i czego nie wie. Pełne wyliczenie ograniczeń serwisu, " +
    "spisane wprost zamiast ukrywania ich w regulaminie.",
  alternates: { canonical: "https://danaco-lex.pl/granice" },
  openGraph: {
    title: "Czego nie robimy",
    description: "Czego Danaco LEX nie robi i czego nie wie. Pełne wyliczenie ograniczeń serwisu, " +
    "spisane wprost zamiast ukrywania ich w regulaminie.",
    url: "https://danaco-lex.pl/granice",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Zastrzeżenia"
      tytul="Czego nie robimy"
      wprowadzenie="Produkt prawniczy, który nie mówi wprost, czego nie potrafi, jest niebezpieczny. Poniżej pełna lista — bez łagodzenia."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "nie-porada", nazwa: "To nie jest porada prawna" },
        { id: "kompletnosc", nazwa: "Baza nie jest kompletna" },
        { id: "aktualnosc", nazwa: "Dane mają datę" },
        { id: "model", nazwa: "Ograniczenia wyszukiwarki" },
        { id: "wyszukiwanie", nazwa: "Ograniczenia wyszukiwania" },
        { id: "co-robic", nazwa: "Jak z tym pracować" },
      ]}
    >
      <h2 id="nie-porada">To nie jest porada prawna</h2>
      <p>
        Serwis podaje przepisy i wyroki i wskazuje, co z niego wynika dla zadanego pytania.
        Nie ocenia Twojej sprawy, nie przewiduje rozstrzygnięcia i nie rekomenduje czynności
        procesowej.
      </p>
      <p>
        Nie powstaje tu stosunek zlecenia ani pełnomocnictwa. Nie obejmuje Cię tajemnica
        adwokacka. Decyzję o czynności prawnej podejmujesz Ty, na własną odpowiedzialność,
        najlepiej po konsultacji z adwokatem lub radcą prawnym.
      </p>

      <h2 id="kompletnosc">Baza nie jest kompletna</h2>
      <p>
        Baza zawiera bardzo dużo, ale nie wszystko. Sufit źródeł jest realny: nie każde
        orzeczenie sądu powszechnego trafia do publicznych zbiorów, a te, które trafiają,
        bywają publikowane z opóźnieniem albo w wersji zanonimizowanej tak, że tracą część
        kontekstu.
      </p>
      <p>
        Brak trafienia nie dowodzi, że orzeczenia nie ma. Dowodzi tylko, że nie ma go
        w tej bazie albo że zapytanie go nie objęło.
      </p>

      <h2 id="aktualnosc">Dane mają datę</h2>
      <p>
        Przy każdym wyniku widzisz datę odniesienia. Stan prawny zmienia się między datą
        pobrania danych a chwilą, w której czytasz odpowiedź. Przepis mógł zostać
        znowelizowany, uchylony albo zastąpiony.
      </p>
      <p>
        Przed powołaniem się na przepis w piśmie procesowym sprawdź jego brzmienie
        w publikatorze urzędowym. Serwis podaje metrykę aktu właśnie po to, żeby dało się
        to zrobić szybko.
      </p>

      <h2 id="model">Ograniczenia wyszukiwarki</h2>
      <p>
        Wyszukiwanie prowadzi wyszukiwarka. Wyszukiwarka może źle zrozumieć pytanie, dobrać
        nietrafione frazy albo błędnie streścić znalezioną tezę.
      </p>
      <p>
        Konstrukcja serwisu ogranicza szkodę, ale jej nie usuwa: wyszukiwarka nie ma prawa podać
        sygnatury ani przepisu spoza wyniku narzędzia, a zdanie bez wskazania źródła jest
        pomijane. Mimo to <strong>streszczenie tezy zawsze sprawdzaj
        w oryginale</strong> — od tego jest pełny tekst orzeczenia.
      </p>

      <h2 id="wyszukiwanie">Ograniczenia wyszukiwania</h2>
      <ul>
        <li>
          Wyszukiwarka wykonuje kilka zapytań, nie zapytanie wyczerpującą. To rozpoznanie,
          nie badanie.
        </li>
        <li>
          Warstwa znaczeniowa działa dobrze na zagadnieniach opisanych w orzecznictwie
          obszernie; przy zagadnieniach rzadkich trafność spada.
        </li>
        <li>
          Pytanie zawierające kilka niezależnych zagadnień naraz da wynik płytszy niż trzy
          pytania zadane osobno.
        </li>
        <li>
          Serwis nie odróżnia stanu prawnego sprzed nowelizacji od obecnego inaczej niż
          przez metrykę aktu — nie prowadzi automatycznej analizy intertemporalnej.
        </li>
      </ul>

      <h2 id="co-robic">Jak z tym pracować</h2>
      <p>
        Traktuj wynik jak notatkę od dobrze przygotowanego aplikanta: warto od niej zacząć,
        nie wolno na niej poprzestać. Sprawdź listę wykonanych zapytań, otwórz źródła,
        przeczytaj uzasadnienia, zweryfikuj brzmienie przepisu.
      </p>
      <p>
        Gdy znajdziesz błąd w treści — zły przepis, przekręconą tezę, nieaktualne brzmienie —
        napisz do nas. Dane wejściowe poprawiamy u źródła, nie obchodzimy ich w interfejsie.{" "}
        <Link href="/kontakt">Kontakt</Link>.
      </p>
    </Dokument>
  );
}
