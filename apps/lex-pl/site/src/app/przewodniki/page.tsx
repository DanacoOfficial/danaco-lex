import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Jak pytać, żeby znaleźć",
  description:
    "Praktyczny przewodnik po zadawaniu pytań wyszukiwarce Danaco LEX: co daje dobry wynik, " +
    "co go psuje i jak czytać lista sprawdzonych zapytań.",
  alternates: { canonical: "https://danaco-lex.pl/przewodniki" },
  openGraph: {
    title: "Jak pytać, żeby znaleźć",
    description: "Praktyczny przewodnik po zadawaniu pytań wyszukiwarce Danaco LEX: co daje dobry wynik, " +
    "co go psuje i jak czytać lista sprawdzonych zapytań.",
    url: "https://danaco-lex.pl/przewodniki",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

const PARY = [
  {
    zle: "umowa",
    dobrze: "czy umowa zawarta przez telefon bez potwierdzenia na piśmie jest ważna",
    dlaczego:
      "Jedno słowo nie zawiera zagadnienia. Wyszukiwarka nie ma z czego wyprowadzić fraz i szuka po omacku.",
  },
  {
    zle: "chcę wiedzieć wszystko o przedawnieniu i o nakazach zapłaty i o egzekucji",
    dobrze: "jak podnieść zarzut przedawnienia na etapie egzekucji",
    dlaczego:
      "Trzy zagadnienia naraz dają wynik płytszy niż trzy pytania zadane osobno. Rozbij je.",
  },
  {
    zle: "czy wygram tę sprawę",
    dobrze: "jakie przyczyny wypowiedzenia sąd uznaje za nieuzasadnione",
    dlaczego:
      "Serwis nie ocenia sprawy. Pytaj o to, co jest w źródłach, a nie o rozstrzygnięcie.",
  },
  {
    zle: "art 118",
    dobrze: "art. 118 KC",
    dlaczego:
      "Bez oznaczenia aktu nie wiadomo, o który kodeks chodzi. Ze skrótem pole " +
      "rozpozna tryb \u201eprzepis\u201d i pobierze brzmienie wprost.",
  },
];

export default function Strona() {
  return (
    <Dokument
      nadtytul="Pomoc"
      tytul="Jak pytać, żeby znaleźć"
      wprowadzenie="Wyszukiwarka układa zapytania za Ciebie, ale robi to na podstawie tego, co napiszesz. Kilka rzeczy realnie zmienia jakość wyniku."
      aktualizacja={STAN_BAZY.data}
      spis={[
        { id: "zasada", nazwa: "Zasada podstawowa" },
        { id: "pary", nazwa: "Cztery pary: gorzej i lepiej" },
        { id: "tryby", nazwa: "Cztery tryby pola" },
        { id: "slad", nazwa: "Czytanie listy sprawdzonych zapytań" },
        { id: "dalej", nazwa: "Praca krokami" },
      ]}
    >
      <h2 id="zasada">Zasada podstawowa</h2>
      <p>
        <strong>Opisz sytuację, nie hasło.</strong> Zdanie, którym opisałbyś sprawę drugiemu
        człowiekowi, jest lepszym zapytaniem niż lista słów kluczowych. Wyszukiwarka potrzebuje
        kontekstu, żeby dobrać terminologię prawniczą — a to jest dokładnie ta praca, którą
        wykonuje za Ciebie.
      </p>

      <h2 id="pary">Cztery pary: gorzej i lepiej</h2>
      <div style={{ display: "grid", gap: "1rem", margin: "1.5rem 0 2.5rem" }}>
        {PARY.map((p) => (
          <div key={p.zle} className="lx-karta" style={{ padding: "1.125rem 1.375rem" }}>
            <p
              style={{
                margin: "0 0 0.5rem",
                fontFamily: "var(--font-legal)",
                fontSize: "0.875rem",
                color: "var(--color-stan-uchylony)",
              }}
            >
              słabo: {p.zle}
            </p>
            <p
              style={{
                margin: "0 0 0.625rem",
                fontFamily: "var(--font-legal)",
                fontSize: "0.875rem",
                color: "var(--color-stan-obowiazujacy)",
              }}
            >
              lepiej:{" "}
              <Link href={`/szukaj?q=${encodeURIComponent(p.dobrze)}`}>{p.dobrze}</Link>
            </p>
            <p style={{ margin: 0, fontSize: "0.9375rem", color: "var(--color-text-secondary)" }}>
              {p.dlaczego}
            </p>
          </div>
        ))}
      </div>

      <h2 id="tryby">Cztery tryby pola</h2>
      <p>
        Pole rozpoznaje postać wpisu i pokazuje to żetonem po lewej, zanim naciśniesz Enter.
        Sprawdź żeton — jeśli system zrozumiał wpis inaczej, niż chciałeś, popraw zapis.
      </p>
      <div className="przewijana">
        <table>
          <thead>
            <tr>
              <th>Żeton</th>
              <th>Kiedy się pojawia</th>
              <th>Co robi</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td>pytanie</td>
              <td>zwykłe zdanie</td>
              <td>Układa i wykonuje kilka zapytań w bazie.</td>
            </tr>
            <tr>
              <td>przepis</td>
              <td>
                <code>art. 118 KC</code>
              </td>
              <td>Pobiera brzmienie jednostki i orzecznictwo do niej.</td>
            </tr>
            <tr>
              <td>sygnatura</td>
              <td>
                <code>III CZP 29/16</code>
              </td>
              <td>Otwiera orzeczenie wprost.</td>
            </tr>
            <tr>
              <td>dziennik ustaw</td>
              <td>
                <code>Dz.U. 1964/16/93</code>
              </td>
              <td>Otwiera akt spod wskazanej pozycji.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2 id="slad">Czytanie listy sprawdzonych zapytań</h2>
      <p>
        Pod odpowiedzią rozwija się lista wykonanych zapytań. To najważniejszy element
        kontroli, jaki masz.
      </p>
      <ul>
        <li>
          <strong>Wszystkie frazy podobne do siebie</strong> — wyszukiwarka utknąła w jednym ujęciu.
          Zadaj pytanie innymi słowami albo z innego punktu widzenia.
        </li>
        <li>
          <strong>Trafień bardzo dużo</strong> — pytanie było zbyt szerokie. Dopytaj o wycinek.
        </li>
        <li>
          <strong>Trafień zero albo prawie zero</strong> — albo zagadnienie jest rzadkie, albo
          terminologia rozminęła się z bazą. Spróbuj sformułowania bliższego językowi ustawy.
        </li>
      </ul>

      <h2 id="dalej">Praca krokami</h2>
      <p>
        Pod każdą odpowiedzią są gotowe propozycje następnego kroku. Wyszukiwanie zagadnienia
        rzadko kończy się na pierwszym pytaniu — i nie powinno. Zacznij szeroko, potem zawężaj:
        najpierw przepis, potem orzecznictwo do niego, potem konkretny wątek sporny.
      </p>
      <p>
        Zobacz też <Link href="/slownik">Słownik pojęć</Link> i{" "}
        <Link href="/granice">Czego nie robimy</Link>.
      </p>
    </Dokument>
  );
}
