import type { Metadata } from "next";
import KontoWkrotce from "@/components/layout/KontoWkrotce";

export const metadata: Metadata = {
  title: "Logowanie",
  description:
    "Logowanie do Danaco LEX bedzie dzialac linkiem wysylanym na adres poczty. " +
    "Dzis baza i wyszukiwarka sa dostepne bez konta.",
  robots: { index: false, follow: true },
};

export default function Strona() {
  return <KontoWkrotce tytul="Logowanie" />;
}
