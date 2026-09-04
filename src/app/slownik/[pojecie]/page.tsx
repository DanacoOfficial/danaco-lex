import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import Dokument from "@/components/layout/Dokument";
import { SLOWNIK } from "@/data/slownik";
import { STAN_BAZY } from "@/data/baza";

export function slugPojecia(termin: string): string {
  return termin.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/ł/g, "l").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export async function generateStaticParams() { return SLOWNIK.map((h) => ({ pojecie: slugPojecia(h.termin) })); }

export async function generateMetadata({ params }: { params: Promise<{ pojecie: string }> }): Promise<Metadata> {
  const { pojecie } = await params; const h = SLOWNIK.find((x) => slugPojecia(x.termin) === pojecie);
  if (!h) return {};
  return { title: `${h.termin} — słownik Danaco LEX`, description: h.opis.slice(0, 155), alternates: { canonical: `https://danaco-lex.pl/slownik/${pojecie}` } };
}

export default async function Strona({ params }: { params: Promise<{ pojecie: string }> }) {
  const { pojecie } = await params; const h = SLOWNIK.find((x) => slugPojecia(x.termin) === pojecie);
  if (!h) notFound();
  const sasiednie = SLOWNIK.filter((x) => x.grupa === h.grupa && x.termin !== h.termin);
  return (
    <Dokument nadtytul={`Słownik · ${h.grupa}`} tytul={h.termin} wprowadzenie={h.opis} aktualizacja={STAN_BAZY.data}>
      <h2>Gdzie to zobaczysz</h2>
      <p>{h.grupa === "Wynik wyszukiwania" ? "W widoku wyniku wyszukiwarki, przy każdej odpowiedzi." : "W repozytorium prawa — przy aktach, jednostkach redakcyjnych i orzeczeniach."} Pojęcie opisuje to, co widać na ekranie, nie termin ustawowy; definicji prawnych szukaj w przepisach przez <Link href="/szukaj">wyszukiwarkę</Link>.</p>
      {sasiednie.length > 0 && (<><h2>Pojęcia z tej grupy</h2><ul>{sasiednie.map((x) => <li key={x.termin}><Link href={`/slownik/${slugPojecia(x.termin)}`}>{x.termin}</Link></li>)}</ul></>)}
      <p><Link href="/slownik">Cały słownik</Link></p>
    </Dokument>
  );
}
