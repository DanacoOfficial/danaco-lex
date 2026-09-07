import type { Metadata } from "next";
import Link from "next/link";
import Dokument from "@/components/layout/Dokument";
import { stanSilnika } from "@/lib/silnik";
import { STAN_BAZY } from "@/data/baza";

export const metadata: Metadata = {
  title: "Stan usługi",
  description: "Bieżący stan witryny, silnika wyszukiwania i połączenia z bazą Danaco LEX.",
  alternates: { canonical: "https://danaco-lex.pl/status" },
  openGraph: {
    title: "Stan usługi",
    description: "Bieżący stan witryny, silnika wyszukiwania i połączenia z bazą Danaco LEX.",
    url: "https://danaco-lex.pl/status",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
  robots: { index: false, follow: true },
};

export const dynamic = "force-dynamic";
export const revalidate = 0;

function Wiersz({ nazwa, sprawny, opis }: { nazwa: string; sprawny: boolean; opis: string }) {
  return (
    <div
      className="lx-karta"
      style={{
        padding: "1rem 1.25rem",
        display: "flex",
        alignItems: "center",
        gap: "1rem",
        flexWrap: "wrap",
      }}
    >
      <span className={`stan ${sprawny ? "stan-obowiazujacy" : "stan-uchylony"}`}>
        {sprawny ? "sprawny" : "niedostępny"}
      </span>
      <div style={{ minWidth: 0, flex: 1 }}>
        <p style={{ margin: 0, fontWeight: 600 }}>{nazwa}</p>
        <p style={{ margin: 0, fontSize: "0.875rem", color: "var(--color-text-secondary)" }}>
          {opis}
        </p>
      </div>
    </div>
  );
}

export default async function Strona() {
  const silnik = await stanSilnika();
  const kont = typeof silnik?.profile === "number" ? (silnik.profile as number) : 0;
  const karencja = typeof silnik?.na_karencji === "number" ? (silnik.na_karencji as number) : 0;
  const dostepne = Math.max(0, kont - karencja);

  return (
    <Dokument
      nadtytul="Usługa"
      tytul="Stan usługi"
      wprowadzenie="Odczyt na żywo, przy wejściu na tę stronę. Bez pamięci podręcznej."
      aktualizacja={STAN_BAZY.data}
    >
      <div style={{ display: "grid", gap: "0.75rem", margin: "1.5rem 0 2.5rem" }}>
        <Wiersz
          nazwa="Witryna"
          sprawny
          opis="Strony opisowe i dokumentacyjne odpowiadają."
        />
        <Wiersz
          nazwa="Silnik wyszukiwania"
          sprawny={Boolean(silnik)}
          opis={
            silnik
              ? `Silnik wyszukiwarki · ${dostepne} z ${kont} kont dostępnych · ${String(silnik.w_toku ?? 0)} zapytań w toku`
              : "Silnik nie odpowiada. Przeglądanie stron działa, wyszukiwanie nie."
          }
        />
        <Wiersz
          nazwa="Baza prawa"
          sprawny={Boolean(silnik)}
          opis="Połączenie tunelem prywatnym; baza nie jest wystawiona na sieć publiczną."
        />
      </div>

      {karencja > 0 && (
        <div
          className="lx-karta"
          style={{
            padding: "1rem 1.25rem",
            borderColor: "var(--color-warning)",
            background: "var(--color-warning-bg)",
            marginBottom: "2rem",
          }}
        >
          <p style={{ margin: 0, fontSize: "0.9375rem" }}>
            {karencja} {karencja === 1 ? "konto wyszukiwarki wyczerpało" : "konta wyszukiwarki wyczerpały"}{" "}
            limit i {karencja === 1 ? "jest" : "są"} chwilowo pomijane w rotacji. Wyszukiwanie
            działa na pozostałych — może być wolniejsze przy większym ruchu.
          </p>
        </div>
      )}

      <h2>Co oznaczają te pozycje</h2>
      <p>
        <strong>Witryna</strong> to serwer stron. Jeśli czytasz tę stronę, działa.
      </p>
      <p>
        <strong>Silnik wyszukiwania</strong> stoi na osobnej maszynie zaplecza i to on
        układa oraz wykonuje zapytania. Korzysta z kilku kont rozliczeniowych używanych
        wymiennie; konto, które wyczerpie limit, jest pomijane do czasu odnowienia, a jego
        pracę przejmuje następne.
      </p>
      <p>
        <strong>Baza prawa</strong> jest osiągalna wyłącznie przez tunel prywatny między
        maszynami. Nie ma publicznego adresu — również dlatego jej stan widać tu pośrednio,
        przez silnik.
      </p>

      <h2>Awaria</h2>
      <p>
        Gdy silnik jest niedostępny, wyszukiwanie zwraca komunikat zamiast wyniku, a strony
        opisowe działają normalnie. Zgłoszenia:{" "}
        <a href="mailto:support@danaco-core.pl">support@danaco-core.pl</a>.
      </p>
      <p>
        Odczyt maszynowy tego samego stanu: <code>GET /api/stan</code>. Zobacz też{" "}
        <Link href="/dokumentacja/api">API dla instytucji</Link>.
      </p>
    </Dokument>
  );
}
