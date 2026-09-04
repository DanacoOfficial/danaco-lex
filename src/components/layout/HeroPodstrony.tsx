import Link from "next/link";
import type { ReactNode } from "react";

export type Dzialanie = { href: string; nazwa: ReactNode; glowne?: boolean };

/**
 * Hero podstron ofertowych — odpowiednik SubpageHero z e-kancelaria.app.
 * Zdjęcie po prawej z maską wygaszającą w lewo, żeby kolumna tekstu stała
 * na jednolitym tle; bez zdjęcia prawa połowa hero zostawała pusta.
 */
export default function HeroPodstrony({
  nadtytul,
  tytul,
  wyrozniony,
  lead,
  dzialania = [],
}: {
  nadtytul: string;
  tytul: string;
  wyrozniony?: string;
  lead: ReactNode;
  dzialania?: Dzialanie[];
}) {
  return (
    <section className="hero hero--dokument hero--zdjecie">
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img
        src="/hero-podstrona-1400.webp"
        srcSet="/hero-podstrona-900.webp 900w, /hero-podstrona-1400.webp 1400w"
        sizes="(max-width:900px) 100vw, 58vw"
        width={1400}
        height={787}
        alt=""
        aria-hidden="true"
        className="hero__zdjecie hero__zdjecie--podstrona"
        fetchPriority="high"
      />
      <div className="hero__pojemnik lx-pojemnik lx-pojemnik--szeroki">
        <div className="hero__tresc">
          <p className="hero__nad">{nadtytul}</p>
          <h1 className="hero__tytul">
            {tytul}
            {wyrozniony && (
              <>
                <br />
                <em>{wyrozniony}</em>
              </>
            )}
          </h1>
          <p className="hero__lead">{lead}</p>
          {dzialania.length > 0 && (
            <div className="hero__cta">
              {dzialania.map((d) => (
                <Link
                  key={d.href}
                  href={d.href}
                  className={`btn-hero ${d.glowne ? "btn-hero--glowny" : "btn-hero--obrys"}`}
                >
                  {d.nazwa}
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
