import type { Metadata } from "next";
import Link from "next/link";
import { Clock } from "lucide-react";
import { DOSTEP, OKRES_PROBNY_DNI, PRO } from "@/data/cennik";

/**
 * Strona przejsciowa. Konta wchodza etapem B; do tego czasu dostep do bazy
 * i wyszukiwarki jest otwarty, wiec ta strona mowi to wprost, zamiast udawac
 * formularz, ktory nic nie robi.
 */
export const metadata: Metadata = {
  title: "Konto",
  description:
    `Konta w Danaco LEX uruchamiamy wkrotce: rejestracja otworzy ${OKRES_PROBNY_DNI} dni ` +
    `bezplatnego dostepu, a pakiet ${PRO.nazwa} kosztuje ${PRO.cena} miesiecznie. ` +
    "Dzis baza i wyszukiwarka sa dostepne bez konta.",
  robots: { index: false, follow: true },
  alternates: { canonical: "https://danaco-lex.pl/cennik" },
};

export default function KontoWkrotce({ tytul }: { tytul: string }) {
  return (
    <section className="sekcja lx-pojemnik">
      <div className="lx-karta repo__karta" style={{ maxWidth: "56ch", margin: "0 auto" }}>
        <Clock size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
        <p className="repo__jednostka">Wkrótce</p>
        <h1 className="sekcja__tytul" style={{ marginTop: 0 }}>{tytul}</h1>
        <p className="repo__opis">
          Konta jeszcze nie działają. Dziś repozytorium i wyszukiwarka są dostępne bez
          rejestracji — możesz z nich korzystać od razu, bez zakładania konta.
        </p>
        <p className="repo__opis">
          {DOSTEP.probny} Po uruchomieniu kont ta strona zamieni się w formularz.
        </p>
        <div className="hero__cta">
          <Link href="/szukaj" className="btn-hero btn-hero--glowny">
            Otwórz wyszukiwarkę &rarr;
          </Link>
          <Link href="/cennik" className="btn-hero btn-hero--obrys">Zobacz cennik</Link>
        </div>
      </div>
    </section>
  );
}
