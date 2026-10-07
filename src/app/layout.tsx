import type { Metadata } from "next";
import Script from "next/script";
import { Plus_Jakarta_Sans, Cormorant_Garamond, IBM_Plex_Mono } from "next/font/google";
import "./globals.css";
import Naglowek from "@/components/layout/Naglowek";
import Stopka from "@/components/layout/Stopka";
import PlywajacyCta from "@/components/glowna/PlywajacyCta";

const ui = Plus_Jakarta_Sans({
  subsets: ["latin", "latin-ext"],
  variable: "--font-ui-google",
  display: "swap",
});
const display = Cormorant_Garamond({
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-display-google",
  display: "swap",
});
const mono = IBM_Plex_Mono({
  subsets: ["latin", "latin-ext"],
  weight: ["400", "500", "600"],
  variable: "--font-legal-google",
  display: "swap",
});

export const metadata: Metadata = {
  metadataBase: new URL("https://danaco-lex.pl"),
  title: {
    default: "Danaco LEX — baza polskiego prawa z wyszukiwarką, która szuka za Ciebie",
    template: "%s | Danaco LEX",
  },
  description:
    "Baza polskiego prawa online: 3,17 mln orzeczeń, 912 tys. przepisów, 38 tys. ustaw. " +
    "Zadajesz pytanie własnymi słowami, a wyszukiwarka szuka za Ciebie i przy każdym zdaniu odpowiedzi wskazuje przepis albo wyrok.",
  keywords: [
    "baza orzeczeń",
    "wyszukiwarka orzeczeń",
    "polskie prawo",
    "kodeks cywilny",
    "orzecznictwo SN",
    "przepisy online",
    "baza aktów prawnych",
  ],
  robots: {
    index: true,
    follow: true,
    googleBot: { index: true, follow: true, "max-image-preview": "large", "max-snippet": -1 },
  },
  alternates: { canonical: "https://danaco-lex.pl" },
  openGraph: {
    title: "Danaco LEX — baza polskiego prawa z wyszukiwarką, która szuka za Ciebie",
    description:
      "3,17 mln orzeczeń i 912 tys. przepisów. Zadajesz pytanie własnymi słowami — wyszukiwarka robi resztę.",
    url: "https://danaco-lex.pl",
    siteName: "Danaco LEX",
    locale: "pl_PL",
    type: "website",
  },
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pl" className={`${ui.variable} ${display.variable} ${mono.variable}`}>
      <body>
        <a href="#tresc" className="przeskocz">
          Przejdź do treści
        </a>
        <Naglowek />
        <main id="tresc">{children}</main>
        <Stopka />
        <PlywajacyCta />
        <Script src="/_o.js" strategy="afterInteractive" />
      </body>
    </html>
  );
}
