import type { Metadata } from "next";
import { Suspense } from "react";
import Link from "next/link";
import Wyszukiwarka from "@/components/szukaj/Wyszukiwarka";
import Bramka from "@/components/konto/Bramka";
import OknoPro from "@/components/konto/OknoPro";
import { sesja } from "@/lib/sesja";
import { dataPl } from "@/lib/konta";

export const metadata: Metadata = {
  title: "Wyszukiwarka bazy prawa",
  description:
    "Napisz zwykłym zdaniem, czego szukasz. Wyszukiwarka Danaco LEX ułoży zapytania, " +
    "wykona je w bazie 3,17 mln orzeczeń i 870 tys. przepisów, i pokaże źródła.",
  alternates: { canonical: "https://danaco-lex.pl/szukaj" },
};

export default async function Strona({
  searchParams,
}: {
  searchParams: Promise<{ q?: string }>;
}) {
  const parametry = await searchParams;
  const pytanie = (parametry.q || "").slice(0, 500);
  const powrot = pytanie ? `/szukaj?q=${encodeURIComponent(pytanie)}` : "/szukaj";

  // Bramka po stronie serwera: strona wyszukiwarki istnieje tylko dla sesji
  // z dostępem. Bez sesji — zaproszenie; po okresie bezpłatnym — okno Pro.
  const s = await sesja();
  if (!s.ok) {
    return (
      <section className="sekcja lx-pojemnik">
        <h1 className="sekcja__tytul">Wyszukiwarka chwilowo niedostępna</h1>
        <p className="sekcja__lead">Usługa kont nie odpowiada. Przeglądanie stron tematycznych działa normalnie. <Link href="/status">Stan usługi</Link>.</p>
      </section>
    );
  }
  if (!s.zalogowany) {
    return <Bramka co="Inteligentna wyszukiwarka" powrot={powrot} tytul="Wyszukiwarka działa po zalogowaniu" />;
  }
  if (s.dostep.stan === "wygasly") {
    return <OknoPro dostep={s.dostep} co="Wyszukiwarka" />;
  }
  const k = s.dostep.kredyty;
  return (
    <>
      <p className="szukaj__kredyty">
        Kredyty: <strong>{Math.max(0, k.przydzial - k.zuzyto)} z {k.przydzial}</strong>
        {k.okres_do ? ` do ${dataPl(k.okres_do)}` : ""}
        {!s.dostep.wyszukiwarka ? " — limit wyczerpany, repozytorium działa bez ograniczeń." : "."}
        {" "}<Link href="/panel">Panel</Link>
      </p>
      <Suspense>
        <Wyszukiwarka pytanieStartowe={pytanie} />
      </Suspense>
    </>
  );
}
