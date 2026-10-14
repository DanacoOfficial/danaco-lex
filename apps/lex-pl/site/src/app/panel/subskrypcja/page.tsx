import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { Check } from "lucide-react";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta, dataPl, type Dostep } from "@/lib/konta";
import { PRO, OKRES_PROBNY_DNI } from "@/data/cennik";

export const metadata: Metadata = { title: "Subskrypcja", robots: { index: false, follow: false } };

type Panel = {
  dostep: Dostep;
  subskrypcja: { stan: string; okres_od: string; okres_do: string; anulowana_na_koniec: number } | null;
  platnosci: { rodzaj: string; kwota_grosze: number; waluta: string; stan: string; faktura_url: string | null; utworzono: string }[];
};

export default async function Strona() {
  const s = await sesja();
  if (!s.ok || !s.zalogowany) redirect("/zaloguj?powrot=/panel/subskrypcja");
  const p = await konta<Panel>("/panel", { sesja: await tokenSesji() });
  if (!p.ok) redirect("/zaloguj");
  const d = p.dostep;
  const platnosciWlaczone = process.env.NEXT_PUBLIC_PLATNOSCI === "1";
  return (
    <section className="sekcja lx-pojemnik">
      <p className="sekcja__nad"><Link href="/panel">Panel</Link> · Subskrypcja</p>
      <h1 className="sekcja__tytul">{d.stan === "pro" ? `Pakiet ${PRO.nazwa}` : `Przejście na ${PRO.nazwa}`}</h1>
      <div className="cennik-skrot">
        <div className="lx-karta cennik-skrot__karta">
          <p className="cennik__nazwa">{PRO.nazwa}</p>
          <p className="cennik__cena">{PRO.cena}<span className="cennik__okres"> / {PRO.okres}</span></p>
          <ul className="cennik__lista">
            {PRO.zawiera.map((x) => (
              <li key={x} className="cennik__poz"><Check size={16} strokeWidth={2.5} aria-hidden="true" className="cennik__tak" /><span>{x}</span></li>
            ))}
          </ul>
          {d.stan === "pro" ? (
            <>
            <p className="cennik__drobne">
              Opłacony okres do {dataPl(d.okres_do)}.{" "}
              {d.anulowana_na_koniec ? "Subskrypcja jest wyłączona i nie odnowi się." : "Odnawia się automatycznie; wyłączenie działa do końca opłaconego okresu."}
            </p>
            {!d.anulowana_na_koniec && (
              <form action="/api/platnosci/anuluj" method="post">
                <button type="submit" className="lx-btn lx-btn--obrys">Wyłącz subskrypcję z końcem okresu</button>
              </form>
            )}
            </>
          ) : platnosciWlaczone ? (
            <form action="/api/platnosci/zamow" method="post">
              <button type="submit" className="btn-hero btn-hero--glowny cennik__akcja">Zapłać {PRO.cena} i włącz {PRO.nazwa} &rarr;</button>
            </form>
          ) : (
            <>
              <p className="cennik__drobne">
                Płatność kartą i BLIK uruchamiamy w najbliższych dniach. Do tego czasu pakiet włączamy ręcznie —
                napisz przez <Link href="/kontakt">kontakt</Link>, podając adres konta.
              </p>
              <Link href="/kontakt" className="btn-hero btn-hero--glowny cennik__akcja">Poproś o włączenie {PRO.nazwa} &rarr;</Link>
            </>
          )}
        </div>
        <div className="cennik-skrot__argument">
          <div className="cennik-skrot__punkt"><span className="cennik-skrot__punkt-ikona"><Check size={18} /></span><div><h3>Bez umowy na czas określony</h3><p>Rozliczenie miesięczne. Wyłączenie z panelu, bez okresu wypowiedzenia; opłacony miesiąc działa do końca.</p></div></div>
          <div className="cennik-skrot__punkt"><span className="cennik-skrot__punkt-ikona"><Check size={18} /></span><div><h3>Faktura do każdej płatności</h3><p>Dokument jest dostępny tu, w panelu, zaraz po zaksięgowaniu płatności.</p></div></div>
          <div className="cennik-skrot__punkt"><span className="cennik-skrot__punkt-ikona"><Check size={18} /></span><div><h3>Odstąpienie</h3><p>Konsument ma 14 dni na odstąpienie od umowy zawartej na odległość; zasady w <Link href="/regulamin">regulaminie</Link>.</p></div></div>
          {d.stan === "probny" && <p className="konto__drobne">Trwa jeszcze okres bezpłatny ({OKRES_PROBNY_DNI} dni). Zakup nie skraca go — pakiet zacznie się po jego końcu.</p>}
        </div>
      </div>
      {p.platnosci.length > 0 && (
        <>
          <h2 className="sekcja__tytul sekcja__tytul--maly">Płatności</h2>
          <div className="przewijana"><table className="tabela">
            <thead><tr><th>Data</th><th>Rodzaj</th><th>Kwota</th><th>Stan</th><th>Faktura</th></tr></thead>
            <tbody>{p.platnosci.map((x) => (
              <tr key={x.utworzono + x.rodzaj}><td>{dataPl(x.utworzono)}</td><td>{x.rodzaj}</td><td>{(x.kwota_grosze / 100).toLocaleString("pl-PL", { style: "currency", currency: (x.waluta || "pln").toUpperCase() })}</td><td>{x.stan}</td><td>{x.faktura_url ? <a href={x.faktura_url} rel="noopener">Pobierz</a> : "—"}</td></tr>
            ))}</tbody>
          </table></div>
        </>
      )}
    </section>
  );
}
