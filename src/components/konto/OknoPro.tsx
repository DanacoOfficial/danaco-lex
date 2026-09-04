import Link from "next/link";
import { Check, Lock } from "lucide-react";
import { PRO, OKRES_PROBNY_DNI } from "@/data/cennik";
import { dataPl, type Dostep } from "@/lib/konta";

/**
 * Okno zakupu po okresie bezpłatnym. Pojawia się wyłącznie przy wejściu do
 * strefy zamkniętej (repozytorium, wyszukiwarka) — nigdy na stronach otwartych.
 */
export default function OknoPro({ dostep, co }: { dostep: Dostep; co: string }) {
  return (
    <section className="sekcja lx-pojemnik">
      <div className="okno-pro">
        <div className="okno-pro__tresc">
          <p className="sekcja__nad"><Lock size={13} aria-hidden="true" /> Okres bezpłatny zakończony</p>
          <h1 className="sekcja__tytul">{co} czeka w pakiecie {PRO.nazwa}</h1>
          <p className="sekcja__lead">
            {OKRES_PROBNY_DNI} dni bezpłatnego dostępu minęło {dostep.okres_do ? dataPl(dostep.okres_do) : ""}.
            Konto, zapisane materiały i historia wyszukiwań zostały. Strony tematyczne, słownik
            i dokumenty serwisu są nadal otwarte.
          </p>
          <ul className="produkt__lista">
            {PRO.zawiera.slice(0, 4).map((p) => (
              <li key={p} className="produkt__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" /><span>{p}</span></li>
            ))}
          </ul>
          <div className="hero__cta sekcja__cta">
            <Link href="/panel/subskrypcja" className="btn-hero btn-hero--glowny">Przejdź na {PRO.nazwa} — {PRO.cena} miesięcznie &rarr;</Link>
            <Link href="/cennik" className="btn-hero btn-hero--obrys">Zobacz cennik</Link>
          </div>
        </div>
      </div>
    </section>
  );
}
