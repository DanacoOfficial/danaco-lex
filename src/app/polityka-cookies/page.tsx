import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Polityka cookies",
  description:
    "Serwis danaco-lex.pl nie używa ciasteczek śledzących ani analitycznych. " +
    "Wyjaśnienie, co to oznacza w praktyce.",
  alternates: { canonical: "https://danaco-lex.pl/polityka-cookies" },
  openGraph: {
    title: "Polityka cookies",
    description: "Serwis danaco-lex.pl nie używa ciasteczek śledzących ani analitycznych. " +
    "Wyjaśnienie, co to oznacza w praktyce.",
    url: "https://danaco-lex.pl/polityka-cookies",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Polityka cookies"
      wprowadzenie="Krótka, bo nie ma o czym pisać: serwis nie używa ciasteczek śledzących ani analitycznych i nie wyświetla okna zgody, bo nie ma na co jej zbierać."
      aktualizacja={STAN_BAZY.data}
    >
      <h2>Czego nie ma</h2>
      <ul>
        <li>Ciasteczek analitycznych i statystycznych.</li>
        <li>Ciasteczek reklamowych i śledzących.</li>
        <li>Pikseli i skryptów sieci reklamowych.</li>
        <li>Profilowania i budowania historii wyszukiwań.</li>
      </ul>
      <p>
        Dlatego nie zobaczysz tu okna zgody na ciasteczka. Okno, które i tak nie miałoby
        czego pytać, byłoby tylko przeszkodą.
      </p>

      <h2>Co jest</h2>
      <p>
        Serwis może korzystać z pamięci przeglądarki wyłącznie w zakresie technicznie
        niezbędnym do działania strony — na przykład do zapamiętania wybranego trybu jasnego
        lub ciemnego. Takie dane pozostają w Twojej przeglądarce i nie są do nas przesyłane.
      </p>

      <h2>Kroje pisma</h2>
      <p>
        Serwis korzysta z krojów Plus Jakarta Sans, Cormorant Garamond i IBM Plex Mono.
        Pliki krojów są serwowane wraz ze stroną, bez odwołania do zewnętrznych dostawców
        w chwili wyświetlenia.
      </p>

      <h2>Dzienniki serwera i pomiar</h2>
      <p>
        Niezależnie od ciasteczek serwer zapisuje standardowe dzienniki żądań, zawierające
        adres IP i dane techniczne przeglądarki. Służą one bezpieczeństwu, naliczaniu limitów
        i statystyce odwiedzin; pełny adres IP przechowujemy 90 dni. Krótki skrypt serwisu mierzy
        też czas widoczności strony i przewinięcie — bez ciasteczek i bez zapisu w przeglądarce.
        Szczegóły w <Link href="/polityka-prywatnosci#pomiar">Polityce prywatności</Link>.
      </p>
    </Dokument>
  );
}
