import type { Metadata } from "next";
import Link from "next/link";
import { notFound, redirect } from "next/navigation";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta } from "@/lib/konta";
import { stanSilnika } from "@/lib/silnik";

export const metadata: Metadata = { title: "Administracja", robots: { index: false, follow: false } };

type Raport = {
  konta: Record<string, number>; subskrypcje: Record<string, number>; platnosci_30d: { liczba: number; suma_grosze: number };
  biegi_7d: { razem: number; udane: number; sredni_czas_ms: number; po_kodzie: { kod: string; n: number }[]; po_koncie: { konto: string; n: number }[] };
  kredyty_7d: number; lejek_7d: { linki: number; potwierdzenia: number }; poczta: Record<string, number>; najaktywniejsi_30d: { email: string; biegi: number }[];
};

function Tabela({ tytul, dane }: { tytul: string; dane: Record<string, number | string> }) {
  return (<div className="lx-karta repo__karta"><h2 className="karta__tytul">{tytul}</h2><dl className="repo-metryka">{Object.entries(dane).map(([k, v]) => <div key={k}><dt>{k.replace(/_/g, " ")}</dt><dd>{typeof v === "number" ? v.toLocaleString("pl-PL") : v}</dd></div>)}</dl></div>);
}

/** Zaplecze: raport dla roli administratora. Dla pozostałych strona nie istnieje (404), nie 403. */
export default async function Strona() {
  const s = await sesja();
  if (!s.ok || !s.zalogowany) redirect("/zaloguj?powrot=/administracja");
  if (s.uzytkownik.rola !== "administrator") notFound();
  const [r, silnik] = await Promise.all([konta<{ raport: Raport; wygenerowano: string }>("/administracja", { sesja: await tokenSesji() }), stanSilnika()]);
  if (!r.ok) notFound();
  const x = r.raport;
  return (
    <section className="sekcja lx-pojemnik">
      <p className="sekcja__nad"><Link href="/panel">Panel</Link> · Administracja</p>
      <h1 className="sekcja__tytul">Zaplecze serwisu</h1>
      <p className="sekcja__lead">Raport z usługi kont na {new Date(r.wygenerowano).toLocaleString("pl-PL")}. Silnik: {silnik ? `${String(silnik.model)}, w toku ${String(silnik.w_toku)}, na karencji ${String(silnik.na_karencji)}` : "niedostępny"}.</p>
      <div className="siatka siatka--3">
        <Tabela tytul="Konta" dane={x.konta} />
        <Tabela tytul="Subskrypcje" dane={x.subskrypcje} />
        <Tabela tytul="Płatności 30 dni" dane={{ liczba: x.platnosci_30d.liczba, suma: `${(x.platnosci_30d.suma_grosze / 100).toLocaleString("pl-PL")} zł` }} />
        <Tabela tytul="Biegi 7 dni" dane={{ razem: x.biegi_7d.razem, udane: x.biegi_7d.udane, sredni_czas: `${Math.round(x.biegi_7d.sredni_czas_ms / 1000)} s`, kredyty: x.kredyty_7d }} />
        <Tabela tytul="Lejek 7 dni" dane={{ ...x.lejek_7d, skutecznosc: x.lejek_7d.linki ? `${Math.round((100 * x.lejek_7d.potwierdzenia) / x.lejek_7d.linki)} %` : "—" }} />
        <Tabela tytul="Poczta" dane={x.poczta} />
      </div>
      <h2 className="sekcja__tytul sekcja__tytul--maly">Błędy silnika i konta (7 dni)</h2>
      <div className="siatka siatka--2">
        <div className="lx-karta repo__karta"><dl className="repo-metryka">{x.biegi_7d.po_kodzie.length ? x.biegi_7d.po_kodzie.map((k) => <div key={k.kod}><dt>{k.kod || "?"}</dt><dd>{k.n}</dd></div>) : <div><dt>błędy</dt><dd>brak</dd></div>}</dl></div>
        <div className="lx-karta repo__karta"><dl className="repo-metryka">{x.biegi_7d.po_koncie.map((k) => <div key={k.konto || "?"}><dt>{k.konto || "?"}</dt><dd>{k.n}</dd></div>)}</dl></div>
      </div>
      <h2 className="sekcja__tytul sekcja__tytul--maly">Najaktywniejsi (30 dni)</h2>
      <div className="przewijana"><table className="tabela"><thead><tr><th>Adres</th><th>Biegi</th></tr></thead><tbody>{x.najaktywniejsi_30d.map((u) => <tr key={u.email}><td>{u.email}</td><td>{u.biegi}</td></tr>)}</tbody></table></div>
    </section>
  );
}
