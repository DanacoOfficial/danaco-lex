import type { Metadata } from "next";
import Link from "next/link";
import { bramkaRepozytorium } from "@/lib/repo-bramka";
import { repo, adresAktu, dataPl, STATUS_KLASA, type Akt } from "@/lib/repo";
import { NaglowekRepo, Niedostepne, StanAktu, Stronicowanie } from "@/components/repo/Repo";
import { liczba } from "@/data/baza";

export const metadata: Metadata = { title: "Akty prawne", robots: { index: false, follow: false } };

const STATUSY = [["", "wszystkie"], ["obowiazujacy", "obowiązujące"], ["uchylony", "uchylone"], ["tekst_jednolity", "objęte tekstem jednolitym"], ["wygasly", "wygasłe"], ["jednorazowy", "jednorazowe"]];

export default async function Strona({ searchParams }: { searchParams: Promise<{ q?: string; status?: string; strona?: string }> }) {
  const p = await searchParams;
  const powrot = `/repo/akty${p.q || p.status ? `?q=${encodeURIComponent(p.q || "")}&status=${p.status || ""}` : ""}`;
  const b = await bramkaRepozytorium(powrot);
  if (!b.ok) return b.element;
  const d = await repo<{ razem: number; strona: number; na_strone: number; akty: Akt[] }>("/akty", { q: p.q, status: p.status, strona: p.strona });
  if (!d.ok) return <Niedostepne kod={d.kod} />;
  const baza = `/repo/akty?q=${encodeURIComponent(p.q || "")}&status=${p.status || ""}`;
  return (
    <section className="sekcja lx-pojemnik">
      <NaglowekRepo sciezka={[{ nazwa: "Akty prawne" }]} tytul="Akty prawne" lead={`${liczba(d.razem)} aktów spełnia warunki. Kodeksy stoją na początku listy.`} />
      <form method="get" className="repo-filtry" role="search">
        <div className="lx-pole repo-filtry__pole">
          <label className="lx-pole__etykieta" htmlFor="q">Nazwa, skrót albo publikator</label>
          <input id="q" name="q" defaultValue={p.q || ""} className="lx-pole__wejscie" placeholder="np. ochronie danych, KPC, Dz.U. 2020 poz. 2127" />
        </div>
        <div className="lx-pole">
          <label className="lx-pole__etykieta" htmlFor="status">Stan</label>
          <select id="status" name="status" defaultValue={p.status || ""} className="lx-pole__wejscie">
            {STATUSY.map(([k, n]) => <option key={k} value={k}>{n}</option>)}
          </select>
        </div>
        <button type="submit" className="lx-btn lx-btn--glowny">Filtruj</button>
      </form>
      <div className="przewijana">
        <table className="tabela repo-tabela">
          <thead><tr><th>Skrót</th><th>Nazwa</th><th>Publikator</th><th>Data</th><th>Stan</th><th>Jednostek</th></tr></thead>
          <tbody>
            {d.akty.map((a) => (
              <tr key={a.skrot}>
                <td className="tabela__data"><Link href={`/repo/akty/${adresAktu(a.skrot)}`}>{a.skrot}</Link></td>
                <td><Link href={`/repo/akty/${adresAktu(a.skrot)}`}>{a.nazwa}</Link></td>
                <td className="tabela__data">{a.publikator || ""}</td>
                <td className="tabela__data">{dataPl(a.data_aktu)}</td>
                <td><StanAktu grupa={a.status_grupa} surowy={a.status} klasa={`${STATUS_KLASA[a.status_grupa] || "lx-stan"} lx-stan--maly`} /></td>
                <td className="tabela__data">{a.jednostek ? liczba(a.jednostek) : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <Stronicowanie razem={d.razem} strona={d.strona} naStrone={d.na_strone} baza={baza} />
    </section>
  );
}
