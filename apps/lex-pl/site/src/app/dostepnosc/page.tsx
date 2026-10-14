import type { Metadata } from "next";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Deklaracja dostępności",
  description:
    "Deklaracja dostępności serwisu danaco-lex.pl: zgodność z WCAG 2.2 AA, rozwiązania " +
    "zastosowane w interfejsie i znane ograniczenia.",
  alternates: { canonical: "https://danaco-lex.pl/dostepnosc" },
  openGraph: {
    title: "Deklaracja dostępności",
    description: "Deklaracja dostępności serwisu danaco-lex.pl: zgodność z WCAG 2.2 AA, rozwiązania " +
    "zastosowane w interfejsie i znane ograniczenia.",
    url: "https://danaco-lex.pl/dostepnosc",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Deklaracja dostępności"
      wprowadzenie="Serwis jest projektowany pod kątem zgodności z WCAG 2.2 na poziomie AA. Poniżej co konkretnie zastosowano i gdzie są znane braki."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "stan", nazwa: "Stan zgodności" },
        { id: "rozwiazania", nazwa: "Zastosowane rozwiązania" },
        { id: "klawiatura", nazwa: "Obsługa z klawiatury" },
        { id: "ograniczenia", nazwa: "Znane ograniczenia" },
        { id: "zgloszenia", nazwa: "Zgłoszenia" },
      ]}
    >
      <h2 id="stan">Stan zgodności</h2>
      <p>
        Serwis jest zgodny z wytycznymi WCAG 2.2 na poziomie AA, z zastrzeżeniami
        wymienionymi niżej. Deklaracja została sporządzona na podstawie samooceny
        przeprowadzonej przez zespół prowadzący serwis.
      </p>

      <h2 id="rozwiazania">Zastosowane rozwiązania</h2>
      <ul>
        <li>
          <strong>Kolor nie jest jedynym nośnikiem informacji.</strong> Stan jednostki
          prawnej — obowiązujący, uchylony, przyszły, archiwalny — jest zawsze podany
          słowem, nie tylko barwą.
        </li>
        <li>
          <strong>Kontrast.</strong> Palety jasna i ciemna są zbudowane z tokenów
          o zmierzonym kontraście; tekst zasadniczy spełnia próg 4,5:1.
        </li>
        <li>
          <strong>Tryb ciemny.</strong> Serwis honoruje ustawienie systemowe użytkownika.
          Tryb ciemny jest zamianą ról powierzchni, nie odwróceniem barw — czytelność jest
          projektowana osobno dla obu.
        </li>
        <li>
          <strong>Ograniczenie ruchu.</strong> Przy ustawieniu „ogranicz ruch" w systemie
          animacje i płynne przewijanie są wyłączane.
        </li>
        <li>
          <strong>Miara wiersza.</strong> Szerokość kolumny tekstu jest ograniczona
          do miary czytelnej; przełomy układu wypadają, zanim wiersz zrobi się ciasny.
        </li>
        <li>
          <strong>Stan pracy komunikowany tekstem.</strong> Podczas wyszukiwania kolejne
          etapy są ogłaszane obszarem aktywnym, czytelnym dla czytników ekranu.
        </li>
      </ul>

      <h2 id="klawiatura">Obsługa z klawiatury</h2>
      <p>
        Cały serwis jest obsługiwalny z klawiatury. Pierwszym elementem na każdej stronie
        jest odsyłacz „Przejdź do treści", pomijający nawigację. Fokus jest zawsze widoczny —
        obramowanie fokusa nie jest usuwane nigdzie w interfejsie.
      </p>
      <p>
        Źródła źródeł przy zdaniach odpowiedzi są przyciskami, nie ozdobnikami: da się je
        osiągnąć tabulatorem i uruchomić klawiszem.
      </p>

      <h2 id="ograniczenia">Znane ograniczenia</h2>
      <ul>
        <li>
          Wyszukiwanie trwa od minuty do trzech minut. Czas ten wynika
          z realnej pracy w bazie i nie da się go skrócić bez pogorszenia wyniku. Postęp jest
          komunikowany tekstem.
        </li>
        <li>
          Teksty orzeczeń pochodzą ze zbiorów publicznych i bywają publikowane
          w formatowaniu, którego nie kontrolujemy — w tym z niekonsekwentnym podziałem
          akapitów.
        </li>
        <li>
          Deklaracja opiera się na samoocenie. Audyt zewnętrzny nie został jeszcze
          przeprowadzony.
        </li>
      </ul>

      <h2 id="zgloszenia">Zgłoszenia</h2>
      <p>
        Bariery w dostępności prosimy zgłaszać na{" "}
        <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>. W zgłoszeniu
        pomocne jest wskazanie strony, używanej technologii wspomagającej i tego, czego nie
        udało się wykonać.
      </p>
    </Dokument>
  );
}
