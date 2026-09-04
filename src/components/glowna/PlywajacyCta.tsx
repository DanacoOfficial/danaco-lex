"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { MessageSquareText, Search } from "lucide-react";

/**
 * Pływające wejście do wyszukiwarki — odpowiednik przycisku „Zapytaj Pana
 * Paragrafa" z e-kancelarii. Na stronach wyszukiwarki i panelu jest zbędne.
 */
export default function PlywajacyCta() {
  const sciezka = usePathname();
  if (!sciezka || sciezka.startsWith("/szukaj") || sciezka.startsWith("/panel") || sciezka.startsWith("/repo") || sciezka.startsWith("/administracja")) return null;
  return (
    <div className="g-plyw">
      <Link href="/szukaj" className="g-plyw__dymek"><MessageSquareText size={15} aria-hidden="true" /> Zadaj pytanie bazie</Link>
      <Link href="/szukaj" className="g-plyw__kolo" aria-label="Otwórz wyszukiwarkę">
        <Search size={22} aria-hidden="true" />
        <span className="g-plyw__licznik" aria-hidden="true">7</span>
      </Link>
    </div>
  );
}
