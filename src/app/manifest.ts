import type { MetadataRoute } from "next";

export default function manifest(): MetadataRoute.Manifest {
  return {
    name: "Danaco LEX — baza polskiego prawa",
    short_name: "Danaco LEX",
    description:
      "Baza polskiego prawa z wyszukiwarką, która układa i wykonuje zapytania za Ciebie.",
    start_url: "/",
    display: "standalone",
    background_color: "#F3F1EB",
    theme_color: "#0C1F14",
    lang: "pl",
  };
}
