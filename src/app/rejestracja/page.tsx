import type { Metadata } from "next";
import KontoWkrotce from "@/components/layout/KontoWkrotce";

export const metadata: Metadata = {
  title: "Rejestracja",
  description:
    "Rejestracja w Danaco LEX otworzy siedem dni bezplatnego dostepu do repozytorium " +
    "prawa i wyszukiwarki. Dzis baza jest dostepna bez konta.",
  robots: { index: false, follow: true },
};

export default function Strona() {
  return <KontoWkrotce tytul="Rejestracja" />;
}
