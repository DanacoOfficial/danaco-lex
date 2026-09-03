import type { Metadata } from "next";
import { Suspense } from "react";
import Wyszukiwarka from "@/components/szukaj/Wyszukiwarka";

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

  return (
    <Suspense>
      <Wyszukiwarka pytanieStartowe={pytanie} />
    </Suspense>
  );
}
