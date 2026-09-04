import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Bookmark, History, CreditCard, Search, Library, LogOut, UserX } from "lucide-react";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta, dataPl, type Dostep, type Uzytkownik } from "@/lib/konta";
import { PRO, OKRES_PROBNY_DNI } from "@/data/cennik";
import { liczbaZ, DNI, KREDYTY } from "@/lib/odmiana";

export const metadata: Metadata = { title: "Panel", robots: { index: false, follow: false } };

type Panel = {
  uzytkownik: Uzytkownik;
  dostep: Dostep;
  subskrypcja: { stan: string; okres_do: string; anulowana_na_koniec: number } | null;
  platnosci: { rodzaj: string; kwota_grosze: number; waluta: string; stan: string; faktura_url: string | null; utworzono: string }[];
  liczby: { zapisane: number; biegi: number; pobrania_pdf_dzis: number };
};

function OpisStanu({ d }: { d: Dostep }) {
  if (d.stan === "pro") {
    return <>Pakiet {PRO.nazwa} aktywny do {dataPl(d.okres_do)}{d.anulowana_na_koniec ? " — wyłączony, nie odnowi się" : ", odnawia się automatycznie"}.</>;
  }
  if (d.stan === "probny") {
    return <>Okres bezpłatny: zostało {liczbaZ(d.dni_pozostale ?? 0, DNI)} (do {dataPl(d.okres_do)}).</>;
  }
  return <>Okres bezpłatny zakończył się {dataPl(d.okres_do)}. Repozytorium i wyszukiwarka wymagają pakietu {PRO.nazwa}.</>;
}

export default async function Strona({ searchParams }: { searchParams: Promise<{ witaj?: string }> }) {
  const s = await sesja();
  if (!s.ok || !s.zalogowany) redirect("/zaloguj?powrot=/panel");
  const { witaj } = await searchParams;
  const p = await konta<Panel>("/panel", { sesja: await tokenSesji() });
  if (!p.ok) redirect("/zaloguj?blad=" + p.kod);
  const d = p.dostep;
  const k = d.kredyty;
  return (
    <section className="sekcja lx-pojemnik">
      <p className="sekcja__nad">Panel</p>
      <h1 className="sekcja__tytul">{witaj ? "Konto potwierdzone" : "Twoje konto"}</h1>
      <p className="sekcja__lead">
        {p.uzytkownik.email}. <OpisStanu d={d} />
      </p>

      <div className="panel">
        <div className={`lx-karta panel__karta ${d.stan === "wygasly" ? "panel__karta--uwaga" : ""}`}>
          <CreditCard size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
          <p className="repo__jednostka">Dostęp</p>
          <h2 className="karta__tytul">{d.stan === "pro" ? `Pakiet ${PRO.nazwa}` : d.stan === "probny" ? `${OKRES_PROBNY_DNI} dni bezpłatnie` : "Bez dostępu do bazy"}</h2>
          <p className="repo__opis"><OpisStanu d={d} /></p>
          <p className="repo__opis">
            Kredyty wyszukiwania: <strong>{Math.max(0, k.przydzial - k.zuzyto)} z {k.przydzial}</strong>
            {k.okres_do ? ` do ${dataPl(k.okres_do)}` : ""}. Przeglądanie repozytorium nie zużywa kredytów.
          </p>
          <Link href="/panel/subskrypcja" className="cennik__odsylacz">{d.stan === "pro" ? "Subskrypcja i faktury" : `Przejdź na ${PRO.nazwa}`} &rarr;</Link>
        </div>

        <Link href="/szukaj" className="lx-karta panel__karta">
          <Search size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
          <p className="repo__jednostka">Wyszukiwarka</p>
          <h2 className="karta__tytul">Zadaj pytanie bazie</h2>
          <p className="repo__opis">Zwykłym zdaniem. {d.wyszukiwarka ? `Masz ${liczbaZ(Math.max(0, k.przydzial - k.zuzyto), KREDYTY)}.` : "Dziś niedostępna — zob. Dostęp."}</p>
        </Link>

        <Link href="/repozytorium" className="lx-karta panel__karta">
          <Library size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
          <p className="repo__jednostka">Repozytorium</p>
          <h2 className="karta__tytul">Przeglądaj prawo</h2>
          <p className="repo__opis">Akty, przepisy, orzecznictwo, komentarze, linie orzecznicze.</p>
        </Link>

        <Link href="/panel/historia" className="lx-karta panel__karta">
          <History size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
          <p className="repo__jednostka">Historia</p>
          <h2 className="karta__tytul">{liczbaZ(p.liczby.biegi, ["wyszukiwanie", "wyszukiwania", "wyszukiwań"])}</h2>
          <p className="repo__opis">Własne biegi z możliwością powrotu do pytania.</p>
        </Link>

        <Link href="/panel/zapisane" className="lx-karta panel__karta">
          <Bookmark size={20} strokeWidth={1.75} aria-hidden="true" className="repo__ikona" />
          <p className="repo__jednostka">Zapisane</p>
          <h2 className="karta__tytul">{liczbaZ(p.liczby.zapisane, ["pozycja", "pozycje", "pozycji"])}</h2>
          <p className="repo__opis">Akty, przepisy i orzeczenia odłożone na później.</p>
        </Link>
      </div>

      <div className="panel__dol">
        <form action="/api/konto/wyloguj" method="post">
          <button type="submit" className="lx-btn lx-btn--obrys"><LogOut size={16} aria-hidden="true" /> Wyloguj</button>
        </form>
        <Link href="/wypisz" className="panel__usun"><UserX size={15} aria-hidden="true" /> Usuń konto</Link>
      </div>
    </section>
  );
}
