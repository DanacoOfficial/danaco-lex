import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Zastrzeżenia prawne",
  description:
    "Serwis nie świadczy pomocy prawnej. Zastrzeżenia dotyczące charakteru treści, " +
    "odpowiedzialności i obowiązku weryfikacji w publikatorze urzędowym.",
  alternates: { canonical: "https://danaco-lex.pl/zastrzezenia" },
  openGraph: {
    title: "Zastrzeżenia prawne",
    description: "Serwis nie świadczy pomocy prawnej. Zastrzeżenia dotyczące charakteru treści, " +
    "odpowiedzialności i obowiązku weryfikacji w publikatorze urzędowym.",
    url: "https://danaco-lex.pl/zastrzezenia",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Zastrzeżenia prawne"
      wprowadzenie="Zwięźle i bez łagodzenia: czym te treści są, a czym nie są."
      aktualizacja={STAN_BAZY.data}
    >
      <div
        className="lx-karta"
        style={{
          padding: "1.375rem 1.625rem",
          borderLeft: "3px solid var(--color-warning)",
          background: "var(--color-warning-bg)",
          marginBottom: "2rem",
        }}
      >
        <p style={{ margin: 0, fontSize: "1rem", color: "var(--color-text-primary)" }}>
          <strong>
            Treści w Serwisie nie stanowią porady prawnej ani opinii prawnej i nie zastępują
            pomocy adwokata lub radcy prawnego.
          </strong>{" "}
          Serwis udostępnia przepisy i wyroki i narzędzie do jego wyszukiwania.
        </p>
      </div>

      <h2>Charakter treści</h2>
      <p>
        Serwis podaje teksty przepisów i orzeczeń oraz wskazuje, co z nich wynika dla
        zadanego pytania. Nie ocenia indywidualnej sprawy, nie przewiduje rozstrzygnięcia
        i nie rekomenduje czynności prawnej ani procesowej.
      </p>
      <p>
        Korzystanie z Serwisu nie tworzy stosunku zlecenia ani pełnomocnictwa i nie jest
        objęte tajemnicą zawodową.
      </p>

      <h2>Obowiązek weryfikacji</h2>
      <p>
        <strong>
          Przed powołaniem przepisu lub orzeczenia w piśmie procesowym sprawdź jego treść
          w publikatorze urzędowym albo w oryginalnym tekście orzeczenia.
        </strong>
      </p>
      <p>
        Streszczenie tezy w polu odpowiedzi jest sformułowaniem systemu, a nie cytatem
        z orzeczenia. Do cytowania służy uzasadnienie.
      </p>

      <h2>Kompletność i aktualność</h2>
      <p>
        Baza nie jest kompletnym zbiorem orzecznictwa — brak wyniku nie dowodzi, że
        orzeczenia nie ma. Dane odzwierciedlają stan z dnia wskazanego jako data odniesienia;
        stan prawny mógł się po tej dacie zmienić.
      </p>

      <h2>Udział wyszukiwarki</h2>
      <p>
        Wyszukiwanie prowadzi wyszukiwarka. Wyszukiwarka może źle zrozumieć pytanie, dobrać
        nietrafione frazy albo błędnie streścić znalezioną tezę. Konstrukcja Serwisu
        ogranicza szkodę — sygnatura i przepis muszą pochodzić z wyniku wyszukiwania,
        a zdanie bez wskazania źródła nie jest pokazywane — ale jej nie usuwa.
      </p>

      <h2>Odpowiedzialność</h2>
      <p>
        Usługodawca nie ponosi odpowiedzialności za skutki decyzji podjętych wyłącznie na
        podstawie treści z Serwisu. Zastrzeżenie to nie dotyczy szkody wyrządzonej umyślnie
        ani przypadków, w których wyłączenie odpowiedzialności jest niedopuszczalne z mocy
        prawa, i nie narusza uprawnień konsumenta wynikających z przepisów bezwzględnie
        obowiązujących.
      </p>

      <p style={{ marginTop: "2rem" }}>
        Pełne wyliczenie ograniczeń: <Link href="/granice">Czego nie robimy</Link>. Zasady
        korzystania: <Link href="/regulamin">Regulamin</Link>.
      </p>
    </Dokument>
  );
}
