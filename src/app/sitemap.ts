import type { MetadataRoute } from "next";
import { STAN_BAZY } from "@/data/baza";
import { KODEKSY_STRONY } from "@/data/kodeksy-strony";
import { ZAGADNIENIA } from "@/data/zagadnienia";
import { SLOWNIK } from "@/data/slownik";
import { slugPojecia } from "./slownik/[pojecie]/page";

const BAZA = "https://danaco-lex.pl";

/** Data stanu, nie chwila żądania — inaczej lastmod zmienia się przy każdym
 *  pobraniu mapy i traci znaczenie dla robota. */
const ZMIANA = new Date(STAN_BAZY.data);

const STRONY: { sciezka: string; waga: number; czestosc: MetadataRoute.Sitemap[number]["changeFrequency"] }[] = [
  { sciezka: "", waga: 1.0, czestosc: "daily" },
  { sciezka: "/szukaj", waga: 0.95, czestosc: "daily" },
  { sciezka: "/repozytorium", waga: 0.9, czestosc: "weekly" },
  { sciezka: "/wyszukiwarka", waga: 0.9, czestosc: "weekly" },
  { sciezka: "/cennik", waga: 0.85, czestosc: "monthly" },
  { sciezka: "/rejestracja", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/przepisy", waga: 0.9, czestosc: "weekly" },
  { sciezka: "/orzecznictwo", waga: 0.9, czestosc: "weekly" },
  { sciezka: "/komentarze", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/zagadnienia", waga: 0.85, czestosc: "weekly" },
  { sciezka: "/przewodniki", waga: 0.75, czestosc: "monthly" },
  { sciezka: "/slownik", waga: 0.65, czestosc: "monthly" },
  { sciezka: "/o-bazie", waga: 0.8, czestosc: "weekly" },
  { sciezka: "/aktualnosc", waga: 0.7, czestosc: "weekly" },
  { sciezka: "/jak-to-dziala", waga: 0.85, czestosc: "monthly" },
  { sciezka: "/metodyka", waga: 0.75, czestosc: "monthly" },
  { sciezka: "/granice", waga: 0.8, czestosc: "monthly" },
  { sciezka: "/dokumentacja", waga: 0.75, czestosc: "monthly" },
  { sciezka: "/dokumentacja/api", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/dla-kancelarii", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/dla-firm", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/dla-uczelni", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/faq", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/cennik", waga: 0.85, czestosc: "monthly" },
  { sciezka: "/rejestracja", waga: 0.8, czestosc: "monthly" },
  { sciezka: "/repozytorium", waga: 0.85, czestosc: "monthly" },
  { sciezka: "/wyszukiwarka", waga: 0.85, czestosc: "monthly" },
  { sciezka: "/porownanie", waga: 0.7, czestosc: "monthly" },
  { sciezka: "/dla-mediow", waga: 0.5, czestosc: "monthly" },
  { sciezka: "/klauzule", waga: 0.8, czestosc: "weekly" },
  { sciezka: "/linie", waga: 0.75, czestosc: "weekly" },
  { sciezka: "/przyklady", waga: 0.75, czestosc: "monthly" },
  { sciezka: "/o-nas", waga: 0.6, czestosc: "monthly" },
  { sciezka: "/kontakt", waga: 0.6, czestosc: "monthly" },
  { sciezka: "/regulamin", waga: 0.4, czestosc: "yearly" },
  { sciezka: "/polityka-prywatnosci", waga: 0.4, czestosc: "yearly" },
  { sciezka: "/polityka-cookies", waga: 0.3, czestosc: "yearly" },
  { sciezka: "/licencja", waga: 0.5, czestosc: "yearly" },
  { sciezka: "/zastrzezenia", waga: 0.5, czestosc: "yearly" },
  { sciezka: "/dostepnosc", waga: 0.4, czestosc: "yearly" },
  { sciezka: "/mapa-strony", waga: 0.4, czestosc: "monthly" },
];

export default function sitemap(): MetadataRoute.Sitemap {
  const stale = STRONY.map((s) => ({
    url: `${BAZA}${s.sciezka}`,
    lastModified: ZMIANA,
    changeFrequency: s.czestosc,
    priority: s.waga,
  }));

  const kodeksy = KODEKSY_STRONY.map((k) => ({
    url: `${BAZA}/przepisy/${k.slug}`,
    lastModified: ZMIANA,
    changeFrequency: "monthly" as const,
    priority: 0.8,
  }));

  const zagadnienia = ZAGADNIENIA.map((z) => ({
    url: `${BAZA}/zagadnienia/${z.slug}`,
    lastModified: ZMIANA,
    changeFrequency: "monthly" as const,
    priority: 0.75,
  }));

  const sady = ["sn", "sa", "so", "sr", "nsa", "wsa", "tk", "kio", "interpretacje"].map((s) => ({
    url: `${BAZA}/orzecznictwo/przeglad/${s}`, lastModified: ZMIANA, changeFrequency: "monthly" as const, priority: 0.7,
  }));
  const slownik = SLOWNIK.map((h) => ({ url: `${BAZA}/slownik/${slugPojecia(h.termin)}`, lastModified: ZMIANA, changeFrequency: "monthly" as const, priority: 0.5 }));
  return [...stale, ...kodeksy, ...zagadnienia, ...sady, ...slownik];
}
