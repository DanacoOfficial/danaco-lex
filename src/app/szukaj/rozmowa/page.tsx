import type { Metadata } from "next";
import { Suspense } from "react";
import Link from "next/link";
import OknoRozmowy from "@/components/szukaj/OknoRozmowy";
import Bramka from "@/components/konto/Bramka";
import OknoPro from "@/components/konto/OknoPro";
import { sesja } from "@/lib/sesja";
import { dataPl } from "@/lib/konta";

/**
 * Okno rozmowy wyszukiwarki analitycznej.
 *
 * Trasa stoi obok `/szukaj`, nie zamiast niej. Produkcyjne wyszukiwanie działa
 * bez zmian do chwili, w której Operator zdecyduje o przepięciu — a przepięcie
 * to podmiana jednego komponentu w `app/szukaj/page.tsx`, nie przebudowa.
 */

export const metadata: Metadata = {
  title: "Wyszukiwarka — rozmowa",
  description:
    "Opisz sprawę zwykłym zdaniem. Wyszukiwarka Danaco LEX rozbierze pytanie, przeszuka bazę " +
    "w kilku rundach i pokaże przebieg oraz źródła — bez skracania treści.",
  alternates: { canonical: "https://danaco-lex.pl/szukaj/rozmowa" },
  robots: { index: false, follow: false },
};

export default async function Strona({
  searchParams,
}: {
  searchParams: Promise<{ q?: string }>;
}) {
  const parametry = await searchParams;
  const fraza = (parametry.q || "").slice(0, 2000);
  const powrot = fraza ? `/szukaj/rozmowa?q=${encodeURIComponent(fraza)}` : "/szukaj/rozmowa";

  const s = await sesja();
  if (!s.ok) {
    return (
      <section className="sekcja lx-pojemnik">
        <h1 className="sekcja__tytul">Wyszukiwarka chwilowo niedostępna</h1>
        <p className="sekcja__lead">
          Usługa kont nie odpowiada. Przeglądanie stron tematycznych działa normalnie.{" "}
          <Link href="/status">Stan usługi</Link>.
        </p>
      </section>
    );
  }
  if (!s.zalogowany) {
    return <Bramka co="Wyszukiwarka analityczna" powrot={powrot} tytul="Rozmowa działa po zalogowaniu" />;
  }
  if (s.dostep.stan === "wygasly") {
    return <OknoPro dostep={s.dostep} co="Wyszukiwarka" />;
  }

  const k = s.dostep.kredyty;
  return (
    <div className="lx-pojemnik" style={{ paddingBlock: "2rem 4rem" }}>
      <p className="szukaj__kredyty">
        Pytania:{" "}
        <strong>
          {Math.max(0, k.przydzial - k.zuzyto)} z {k.przydzial}
        </strong>
        {k.okres_do ? ` do ${dataPl(k.okres_do)}` : ""}
        {!s.dostep.wyszukiwarka ? " — limit wyczerpany, biblioteka działa bez ograniczeń." : "."}{" "}
        <Link href="/panel">Panel</Link>
      </p>

      <p className="sekcja__nad" style={{ marginBottom: ".5rem" }}>Wyszukiwarka</p>
      <h1 className="lx-naglowek" style={{ marginBottom: ".625rem" }}>
        Opisz sprawę — zobaczysz, czego szukam i co znalazłem
      </h1>
      <p className="lx-tresc" style={{ margin: "0 0 1.75rem", maxWidth: "62ch" }}>
        Wyszukiwarka rozbiera pytanie na wątki, układa zapytania i wykonuje je w bazie rundami.
        Przebieg jest widoczny na bieżąco, a każde źródło pokazywane w całości — bez skracania.
      </p>

      <Suspense>
        <OknoRozmowy frazaStartowa={fraza} />
      </Suspense>
    </div>
  );
}
