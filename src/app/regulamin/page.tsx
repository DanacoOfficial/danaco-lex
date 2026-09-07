import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Regulamin",
  description: "Regulamin korzystania z serwisu danaco-lex.pl.",
  alternates: { canonical: "https://danaco-lex.pl/regulamin" },
  openGraph: {
    title: "Regulamin",
    description: "Regulamin korzystania z serwisu danaco-lex.pl.",
    url: "https://danaco-lex.pl/regulamin",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function Strona() {
  return (
    <Dokument
      nadtytul="Dokumenty"
      tytul="Regulamin serwisu"
      wprowadzenie="Zasady korzystania z danaco-lex.pl. Biblioteka i wyszukiwarka są dostępne po rejestracji: 7 dni bezpłatnie, potem w płatnym pakiecie Pro. Korzystanie nie oznacza zawarcia umowy o świadczenie usług prawnych."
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
        { id: "p9", nazwa: "§ 9. Konto i okres bezpłatny" },
        { id: "p10", nazwa: "§ 10. Pakiet Pro i płatności" },
        { id: "p11", nazwa: "§ 11. Limit pytań i pobrań PDF" },
        { id: "p12", nazwa: "§ 12. Odstąpienie od umowy i rezygnacja" },
      ]}
    >
      <h2 id="p1">§ 1. Postanowienia ogólne</h2>
      <ol>
        <li>
          Serwis danaco-lex.pl (dalej: „Serwis") prowadzi Danaco Holding Group sp. z o.o.
          z siedzibą w Cieszynie, wpisana do rejestru przedsiębiorców Krajowego Rejestru Sądowego
          pod numerem KRS 0000882447, NIP 5482734802, REGON 388115432, adres: ul. gen. J. Hallera 81,
          43-400 Cieszyn, e-mail: support@danaco-core.pl (dalej: „Usługodawca"), w ramach systemu
          Danaco Core CRS.
        </li>
        <li>
          Regulamin określa zasady udostępniania bazy źródeł prawa polskiego (biblioteka)
          wraz z wyszukiwarką: po rejestracji, przez okres bezpłatny, a następnie w ramach
          odpłatnego pakietu Pro (§ 9–12).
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
          Serwis udostępnia przepisy i wyroki: teksty aktów prawnych, orzeczenia, komentarze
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
          Wyszukiwanie jest wykonywane z udziałem wyszukiwarki, który dobiera i wykonuje
          zapytania w bazie. Sposób działania opisuje{" "}
          <Link href="/jak-to-dziala">Zasada działania</Link>, a ograniczenia —{" "}
          <Link href="/granice">Czego nie robimy</Link>.
        </li>
      </ol>

      <h2 id="p3">§ 3. Zakres i sposób korzystania</h2>
      <ol>
        <li>
          Strony tematyczne, słownik, metodyka i dokumenty Serwisu są dostępne nieodpłatnie
          i bez konta. Biblioteka i wyszukiwarka wymagają konta (§ 9) i — po okresie
          bezpłatnym — pakietu Pro (§ 10).
        </li>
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


      <h2 id="p9">§ 9. Konto i okres bezpłatny</h2>
      <ol>
        <li>
          Konto zakłada się przez podanie adresu poczty elektronicznej i potwierdzenie go
          jednorazowym odsyłaczem z listu. Serwis nie używa haseł; każde logowanie odbywa
          się takim odsyłaczem.
        </li>
        <li>
          Od chwili potwierdzenia adresu Użytkownik ma 7 dni bezpłatnego dostępu do biblioteki i wyszukiwarki, z limitem 20 pytań do wyszukiwarki i 5 pobrań PDF
          na dobę (dokument w tym okresie nosi znak wodny). Nie wymagamy karty ani innego
          instrumentu płatniczego.
        </li>
        <li>
          Po upływie 7 dni konto pozostaje aktywne, a dostęp do biblioteki i wyszukiwarki
          wymaga pakietu Pro. Zapisane materiały i historia wyszukiwań pozostają na koncie.
        </li>
        <li>
          Użytkownik może w każdej chwili usunąć konto w panelu. Usunięcie jest nieodwracalne;
          zasady przetwarzania danych po usunięciu opisuje <Link href="/polityka-prywatnosci">polityka prywatności</Link>.
        </li>
        <li>Jedna osoba może posiadać jedno konto. Konto jest niezbywalne i nie może być współdzielone.</li>
      </ol>

      <h2 id="p10">§ 10. Pakiet Pro i płatności</h2>
      <ol>
        <li>
          Pakiet Pro to odpłatna usługa subskrypcyjna w cenie <strong>299 zł brutto miesięcznie</strong>
          (cena zawiera podatek VAT w obowiązującej stawce), obejmująca repozytorium bez
          ograniczeń oraz wyszukiwarkę z limitem 200 pytań miesięcznie.
        </li>
        <li>
          Umowa o pakiet Pro zawierana jest na czas nieokreślony z miesięcznym okresem
          rozliczeniowym. Opłata pobierana jest z góry za każdy okres i odnawia się
          automatycznie, dopóki Użytkownik nie wyłączy subskrypcji w panelu.
        </li>
        <li>
          Płatności obsługuje operator płatności (karta, BLIK, przelew online). Usługodawca
          nie przechowuje danych karty. Do każdej płatności wystawiana jest faktura dostępna
          w panelu; Użytkownik będący przedsiębiorcą podaje NIP przy zakupie.
        </li>
        <li>
          Wyłączenie subskrypcji nie wymaga okresu wypowiedzenia: pakiet działa do końca
          opłaconego okresu, po czym kolejna opłata nie jest pobierana.
        </li>
        <li>
          Jeżeli operator płatności nie zdoła pobrać opłaty za kolejny okres, Usługodawca
          ponawia próbę przez 7 dni, a następnie ogranicza dostęp do zakresu konta bez pakietu.
        </li>
        <li>Zmiana ceny pakietu jest ogłaszana co najmniej 30 dni wcześniej i obowiązuje od następnego okresu rozliczeniowego.</li>
      </ol>

      <h2 id="p11">§ 11. Limit pytań i pobrań PDF</h2>
      <ol>
        <li>
          Jedno pytanie z limitu to jedno udane wyszukiwanie (pytanie zadane zwykłym zdaniem).
          Pytanie jest odliczane od limitu wyłącznie po dostarczeniu odpowiedzi; błąd usługi albo
          przekroczenie czasu nie zużywają limitu. Przeglądanie biblioteki nie zużywa limitu pytań.
        </li>
        <li>Pytania są przypisane do okresu rozliczeniowego, nie przechodzą na kolejny okres i nie podlegają przeliczeniu na pieniądze.</li>
        <li>
          Pobranie orzeczenia jako pliku PDF nie zużywa pytania, ale podlega limitowi dobowemu
          (30 dokumentów i 6 pakietów w pakiecie Pro). Limity chronią bazę przed masowym
          zrzutem i mogą być korygowane z zachowaniem § 8.
        </li>
        <li>Zabronione jest zautomatyzowane wywoływanie wyszukiwarki lub pobrań poza interfejsem Serwisu i API.</li>
      </ol>

      <h2 id="p12">§ 12. Odstąpienie od umowy i rezygnacja</h2>
      <ol>
        <li>
          Konsument oraz osoba fizyczna zawierająca umowę bezpośrednio związaną z jej
          działalnością gospodarczą, gdy z treści umowy wynika, że nie ma ona dla niej
          charakteru zawodowego, może odstąpić od umowy o pakiet Pro w terminie 14 dni od
          jej zawarcia bez podania przyczyny, składając oświadczenie na adres
          support@danaco-core.pl albo z panelu.
        </li>
        <li>
          Pakiet Pro jest usługą cyfrową świadczoną od chwili zakupu. Rozpoczęcie
          korzystania przed upływem terminu odstąpienia odbywa się na wyraźne żądanie
          Użytkownika; w razie odstąpienia zwrot jest pomniejszany proporcjonalnie o zakres
          usługi wykonanej do chwili odstąpienia.
        </li>
        <li>Rezygnacja z subskrypcji po upływie terminu odstąpienia następuje przez jej wyłączenie w panelu (§ 10 ust. 4).</li>
        <li>
          Reklamacje dotyczące płatności i dostępu rozpatrujemy na zasadach § 7 w terminie
          14 dni. Konsument może skorzystać z pozasądowych sposobów rozpatrywania reklamacji,
          w tym z platformy ODR Komisji Europejskiej.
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
