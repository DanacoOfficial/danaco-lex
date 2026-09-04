import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Regulamin",
  description: "Regulamin korzystania z serwisu danaco-lex.pl.",
  alternates: { canonical: "https://danaco-lex.pl/regulamin" },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Regulamin serwisu"
      wprowadzenie="Zasady korzystania z danaco-lex.pl. Repozytorium i wyszukiwarka są dostępne po rejestracji: 7 dni bezpłatnie, potem w płatnym pakiecie Pro. Korzystanie nie oznacza zawarcia umowy o świadczenie usług prawnych."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "p1", nazwa: "§ 1. Postanowienia ogólne" },
        { id: "p2", nazwa: "§ 2. Charakter serwisu" },
        { id: "p3", nazwa: "§ 3. Zakres i sposób korzystania" },
        { id: "p4", nazwa: "§ 4. Ograniczenia techniczne" },
        { id: "p5", nazwa: "§ 5. Odpowiedzialność" },
        { id: "p6", nazwa: "§ 6. Prawa do treści" },
        { id: "p7", nazwa: "§ 7. Reklamacje i zgłoszenia" },
        { id: "p8", nazwa: "§ 8. Zmiany regulaminu" },
      ]}
    >
      <h2 id="p1">§ 1. Postanowienia ogólne</h2>
      <ol>
        <li>
          Serwis danaco-lex.pl (dalej: „Serwis") prowadzi Danaco Holding Group Sp. z o.o.
          (dalej: „Usługodawca") w ramach systemu Danaco Core CRS.
        </li>
        <li>
          Regulamin określa zasady nieodpłatnego udostępniania bazy źródeł prawa polskiego
          wraz z wyszukiwarką.
        </li>
        <li>
          Korzystanie z Serwisu jest równoznaczne z zapoznaniem się z Regulaminem
          i zaakceptowaniem jego treści.
        </li>
        <li>
          Korzystanie nie wymaga rejestracji, zakładania konta ani podawania danych
          identyfikujących.
        </li>
      </ol>

      <h2 id="p2">§ 2. Charakter serwisu</h2>
      <ol>
        <li>
          Serwis udostępnia materiał źródłowy: teksty aktów prawnych, orzeczenia, komentarze
          i opracowania pomocnicze, wraz z narzędziem wyszukiwawczym.
        </li>
        <li>
          <strong>
            Serwis nie świadczy pomocy prawnej w rozumieniu przepisów o adwokaturze ani
            o radcach prawnych.
          </strong>{" "}
          Treści udostępniane w Serwisie nie stanowią porady prawnej, opinii prawnej ani
          rekomendacji co do czynności prawnej lub procesowej.
        </li>
        <li>
          Korzystanie z Serwisu nie tworzy stosunku zlecenia ani pełnomocnictwa i nie jest
          objęte tajemnicą zawodową.
        </li>
        <li>
          Wyszukiwanie jest wykonywane z udziałem modelu językowego, który dobiera i wykonuje
          zapytania w bazie. Sposób działania opisuje{" "}
          <Link href="/jak-to-dziala">Zasada działania</Link>, a ograniczenia —{" "}
          <Link href="/granice">Granice systemu</Link>.
        </li>
      </ol>

      <h2 id="p3">§ 3. Zakres i sposób korzystania</h2>
      <ol>
        <li>Korzystanie z Serwisu jest nieodpłatne.</li>
        <li>
          Użytkownik zobowiązuje się korzystać z Serwisu zgodnie z prawem i Regulaminem,
          w szczególności nie podejmować działań zakłócających jego działanie.
        </li>
        <li>
          Usługodawca może stosować limity liczby zapytań w jednostce czasu w celu
          zapewnienia dostępności Serwisu dla wszystkich użytkowników.
        </li>
        <li>
          Dostęp maszynowy do bazy odbywa się na zasadach określonych w{" "}
          <Link href="/dokumentacja/api">dokumentacji API</Link> i wymaga uzyskania klucza.
        </li>
        <li>
          Zabronione jest automatyczne pobieranie zawartości Serwisu z pominięciem API oraz
          obchodzenie limitów przez zwielokrotnianie kluczy lub adresów.
        </li>
      </ol>

      <h2 id="p4">§ 4. Ograniczenia techniczne</h2>
      <ol>
        <li>
          Baza nie jest kompletnym zbiorem orzecznictwa. Brak wyniku nie dowodzi, że dane
          orzeczenie lub przepis nie istnieje.
        </li>
        <li>
          Dane odzwierciedlają stan z dnia wskazanego jako data odniesienia. Stan prawny mógł
          ulec zmianie po tej dacie.
        </li>
        <li>
          Usługodawca nie gwarantuje nieprzerwanej dostępności Serwisu. Bieżący stan usługi
          jest publikowany na stronie <Link href="/status">Stan usługi</Link>.
        </li>
      </ol>

      <h2 id="p5">§ 5. Odpowiedzialność</h2>
      <ol>
        <li>
          Usługodawca dokłada staranności, aby udostępniane treści były zgodne ze źródłami,
          nie ponosi jednak odpowiedzialności za skutki decyzji podjętych wyłącznie na
          podstawie treści z Serwisu.
        </li>
        <li>
          <strong>
            Przed powołaniem przepisu lub orzeczenia w piśmie procesowym Użytkownik
            obowiązany jest sprawdzić jego treść w publikatorze urzędowym lub w oryginalnym
            tekście orzeczenia.
          </strong>
        </li>
        <li>
          Ograniczenie odpowiedzialności nie dotyczy szkody wyrządzonej umyślnie ani
          przypadków, w których wyłączenie odpowiedzialności jest niedopuszczalne z mocy
          prawa. Nie narusza też uprawnień konsumenta wynikających z przepisów bezwzględnie
          obowiązujących.
        </li>
      </ol>

      <h2 id="p6">§ 6. Prawa do treści</h2>
      <ol>
        <li>
          Teksty aktów prawnych i orzeczeń nie są przedmiotem prawa autorskiego w rozumieniu
          art. 4 ustawy o prawie autorskim i prawach pokrewnych.
        </li>
        <li>
          Opracowania własne Serwisu — układ, autotezy, linie orzecznicze, oznaczenia
          i interfejs — podlegają ochronie. Zasady korzystania określa{" "}
          <Link href="/licencja">Licencja i źródła</Link>.
        </li>
      </ol>

      <h2 id="p7">§ 7. Reklamacje i zgłoszenia</h2>
      <ol>
        <li>
          Zgłoszenia błędów w treści oraz reklamacje przyjmuje adres
          support@danaco-core.pl.
        </li>
        <li>
          Zgłoszenie powinno zawierać treść zapytania oraz wskazanie, co jest nieprawidłowe.
        </li>
        <li>
          Usługodawca rozpatruje zgłoszenia w terminie 30 dni od otrzymania kompletnej
          informacji.
        </li>
      </ol>

      <h2 id="p8">§ 8. Zmiany regulaminu</h2>
      <ol>
        <li>
          Usługodawca może zmienić Regulamin z ważnych przyczyn, w szczególności zmiany
          przepisów lub zakresu Serwisu.
        </li>
        <li>
          Zmieniony Regulamin jest publikowany w Serwisie wraz z datą aktualizacji i wiąże od
          dnia publikacji.
        </li>
        <li>
          W sprawach nieuregulowanych stosuje się przepisy prawa polskiego.
        </li>
      </ol>
    </Dokument>
  );
}
