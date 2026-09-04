import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { sesja, tokenSesji } from "@/lib/sesja";
import { konta } from "@/lib/konta";

export const metadata: Metadata = { title: "Zapisane", robots: { index: false, follow: false } };

type Zapis = { rodzaj: string; klucz: string; tytul: string; dane: Record<string, unknown>; utworzono: string };
const NAZWY: Record<string, string> = { przepis: "Przepis", orzeczenie: "Orzeczenie", akt: "Akt prawny", wyszukanie: "Wyszukanie" };

export default async function Strona() {
  const s = await sesja();
  if (!s.ok || !s.zalogowany) redirect("/zaloguj?powrot=/panel/zapisane");
  const z = await konta<{ zapisane: Zapis[] }>("/zapisane", { sesja: await tokenSesji(), dzialanie: "lista" });
  const lista = z.ok ? z.zapisane : [];
  return (
    <section className="sekcja lx-pojemnik">
      <p className="sekcja__nad"><Link href="/panel">Panel</Link> · Zapisane</p>
      <h1 className="sekcja__tytul">Zapisane materiały</h1>
      <p className="sekcja__lead">Akty, przepisy i orzeczenia odłożone przyciskiem „Zapisz” w repozytorium i w wynikach wyszukiwania.</p>
      {lista.length === 0 ? (
        <p className="repo__opis">Lista jest pusta. Zapisywać można z widoku przepisu, orzeczenia i z wyników wyszukiwania.</p>
      ) : (
        <ul className="lista-czysta zapisane">
          {lista.map((p) => (
            <li key={`${p.rodzaj}:${p.klucz}`} className="lx-karta zapisane__poz">
              <p className="repo__jednostka">{NAZWY[p.rodzaj] || p.rodzaj}</p>
              <h2 className="karta__tytul">{p.tytul || p.klucz}</h2>
              <p className="repo__opis">
                {typeof p.dane.href === "string" ? <Link href={p.dane.href}>Otwórz &rarr;</Link> : p.klucz}
              </p>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
