import type { MetadataRoute } from "next";
import { tokeny } from "@/data/tokeny";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Danaco LEX — baza polskiego prawa",
    short_name: "Danaco LEX",
    description:
      "Baza polskiego prawa z wyszukiwarką, która układa i wykonuje zapytania za Ciebie.",
    start_url: "/",
    display: "standalone",
    background_color: tokeny.kolor.bgPage,
    theme_color: tokeny.kolor.bgHero,
    lang: "pl",
    icons: [
      { src: "/icon-192.png", sizes: "192x192", type: "image/png" },
      { src: "/icon-512.png", sizes: "512x512", type: "image/png" },
      { src: "/icon-maskable-512.png", sizes: "512x512", type: "image/png", purpose: "maskable" },
    ],
  };
}
