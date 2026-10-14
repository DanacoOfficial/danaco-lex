import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta } from "@/lib/konta";

export const metadata: Metadata = { title: "Historia wyszukiwań", robots: { index: false, follow: false } };

type Bieg = { id: string; pytanie: string; zakres: string; ok: number; kod: string | null; czas_ms: number | null; kredyt: number; utworzono: string };

export default async function Strona() {
  const s = await sesja();
  if (!s.ok || !s.zalogowany) redirect("/zaloguj?powrot=/panel/historia");
  const h = await konta<{ biegi: Bieg[] }>("/historia", { sesja: await tokenSesji() });
  const biegi = h.ok ? h.biegi : [];
  return (
    <section className="sekcja lx-pojemnik">
      <p className="sekcja__nad"><Link href="/panel">Panel</Link> · Historia</p>
      <h1 className="sekcja__tytul">Historia wyszukiwań</h1>
      <p className="sekcja__lead">Ostatnie sto biegów. Otwarcie zapisanego wyniku nie zużywa kredytu; ponowienie nieudanego biegu — tak.</p>
      {biegi.length === 0 ? (
        <p className="repo__opis">Jeszcze nic tu nie ma. <Link href="/szukaj">Zadaj pierwsze pytanie</Link>.</p>
      ) : (
        <div className="przewijana">
          <table className="tabela">
            <thead><tr><th>Kiedy</th><th>Pytanie</th><th>Zakres</th><th>Wynik</th><th>Czas</th><th></th></tr></thead>
            <tbody>
              {biegi.map((b) => (
                <tr key={b.id}>
                  <td className="tabela__data">{new Date(b.utworzono).toLocaleString("pl-PL", { dateStyle: "short", timeStyle: "short" })}</td>
                  <td>{b.pytanie}</td>
                  <td>{b.zakres}</td>
                  <td>{b.ok ? <span className="stan stan-obowiazujacy">udany{b.kredyt ? " · 1 pytanie" : ""}</span> : <span className="stan stan-uchylony">{b.kod || "błąd"}</span>}</td>
                  <td className="tabela__data">{b.czas_ms ? `${Math.round(b.czas_ms / 1000)} s` : ""}</td>
                  <td>{b.ok ? <Link href={`/szukaj?bieg=${b.id}`}>Otwórz wynik &rarr;</Link> : <Link href={`/szukaj?q=${encodeURIComponent(b.pytanie)}`}>Ponów &rarr;</Link>}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
