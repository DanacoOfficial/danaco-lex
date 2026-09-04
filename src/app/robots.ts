import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: [
      {
        userAgent: "*",
        allow: "/",
        // /szukaj z parametrem uruchamia bieg modelu i zapytania do bazy —
        // robot nie ma powodu tego wywoływać, a koszt byłby realny.
        disallow: ["/api/", "/szukaj?", "/status", "/panel", "/potwierdz-email", "/wypisz", "/zaloguj", "/repo/", "/administracja"],
      },
    ],
    sitemap: "https://danaco-lex.pl/sitemap.xml",
    host: "https://danaco-lex.pl",
  };
}
