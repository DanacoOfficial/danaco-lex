"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ChevronDown, Menu, X, Search, LogIn, ArrowRight, LayoutDashboard } from "lucide-react";
import { NAWIGACJA_GLOWNA } from "@/data/nawigacja";
import Znak from "./Znak";

/**
 * Nagłówek na wzorze e-kancelaria.app: przypięty do góry, przezroczysty nad
 * ciemnym hero i pełny po przewinięciu, grupy rozwijane, dwa działania po prawej.
 * Pasek trzyma pięć pozycji — trzynaście nie mieści się poniżej 1650 px.
 */
export default function Naglowek() {
  const sciezka = usePathname();
  const [przewiniete, ustawPrzewiniete] = useState(false);
  const [otwarteMenu, ustawOtwarteMenu] = useState(false);
  const [otwartaGrupa, ustawOtwartaGrupe] = useState<string | null>(null);
  // Stan zalogowania pobierany po stronie klienta, zeby strony zostaly statyczne.
  const [zalogowany, ustawZalogowany] = useState(false);
  useEffect(() => {
    let zywy = true;
    if (!document.cookie.split(";").some((c) => c.trim() === "lex_z=1")) { ustawZalogowany(false); return; }
    fetch("/api/konto/sesja", { cache: "no-store" })
      .then((o) => (o.ok ? o.json() : { zalogowany: false }))
      .then((d) => { if (zywy) ustawZalogowany(!!d.zalogowany); })
      .catch(() => {});
    return () => { zywy = false; };
  }, [sciezka]);
  // Strony bez ciemnego hero potrzebuja pelnego tla naglowka od pierwszej chwili.
  // Naglowek rozpoznaje to sam z drzewa, zeby nie oznaczac 46 stron po jednej.
  const [maCiemneHero, ustawMaCiemneHero] = useState(false);
  const grupaRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    const naPrzewiniecie = () => ustawPrzewiniete(window.scrollY > 24);
    naPrzewiniecie();
    window.addEventListener("scroll", naPrzewiniecie, { passive: true });
    return () => window.removeEventListener("scroll", naPrzewiniecie);
  }, []);

  useEffect(() => {
    const pierwsza = document.querySelector("main")?.firstElementChild;
    ustawMaCiemneHero(!!pierwsza?.classList.contains("hero"));
  }, [sciezka]);

  // Zmiana strony domyka wszystko — inaczej rozwinięta grupa zostaje na nowym widoku.
  useEffect(() => {
    ustawOtwartaGrupe(null);
    ustawOtwarteMenu(false);
  }, [sciezka]);

  useEffect(() => {
    if (!otwartaGrupa) return;
    const naKlik = (e: MouseEvent) => {
      if (grupaRef.current && !grupaRef.current.contains(e.target as Node)) ustawOtwartaGrupe(null);
    };
    const naKlawisz = (e: KeyboardEvent) => { if (e.key === "Escape") ustawOtwartaGrupe(null); };
    document.addEventListener("mousedown", naKlik);
    document.addEventListener("keydown", naKlawisz);
    return () => { document.removeEventListener("mousedown", naKlik); document.removeEventListener("keydown", naKlawisz); };
  }, [otwartaGrupa]);

  const naJasnym = !maCiemneHero || przewiniete;

  const aktywna = (href?: string) =>
    !!href && (sciezka === href || sciezka.startsWith(href + "/"));

  return (
    <header className={`naglowek${przewiniete ? " naglowek--przewiniete" : ""}${naJasnym ? " naglowek--na-jasnym" : ""}`}>
      <div className="naglowek__rzad lx-pojemnik lx-pojemnik--szeroki" ref={grupaRef}>
        <Link href="/" aria-label="Danaco LEX — strona główna" className="naglowek__znak">
          <Znak wysokosc={32} naCiemnym={!naJasnym} />
        </Link>

        <nav className="naglowek__naw" aria-label="Nawigacja główna">
          {NAWIGACJA_GLOWNA.map((g) => {
            const maGrupe = g.pozycje.length > 0;
            const czyAktywna = aktywna(g.href) || g.pozycje.some((p) => aktywna(p.href));
            if (!maGrupe) {
              return (
                <Link
                  key={g.nazwa}
                  href={g.href || "/"}
                  aria-current={czyAktywna ? "page" : undefined}
                  className={`naglowek__link${czyAktywna ? " naglowek__link--aktywny" : ""}`}
                >
                  {g.nazwa}
                </Link>
              );
            }
            const rozwinieta = otwartaGrupa === g.nazwa;
            return (
              <div key={g.nazwa} className="naglowek__grupa">
                <button
                  type="button"
                  className={`naglowek__link naglowek__link--grupa${czyAktywna ? " naglowek__link--aktywny" : ""}`}
                  aria-expanded={rozwinieta}
                  onClick={() => ustawOtwartaGrupe(rozwinieta ? null : g.nazwa)}
                >
                  {g.nazwa}
                  <ChevronDown size={15} strokeWidth={2} aria-hidden="true"
                    style={{ transform: rozwinieta ? "rotate(180deg)" : "none", transition: "transform 160ms" }} />
                </button>
                {rozwinieta && (
                  <div className="naglowek__pod" role="menu" aria-label={g.nazwa}>
                    {g.href && (
                      <Link href={g.href} role="menuitem" className="naglowek__pod-poz naglowek__pod-poz--glowna">
                        <span className="naglowek__pod-nazwa">{g.nazwa} — przegląd</span>
                      </Link>
                    )}
                    {g.pozycje.map((p) => (
                      <Link key={p.href} href={p.href} role="menuitem" className="naglowek__pod-poz">
                        <span className="naglowek__pod-nazwa">{p.nazwa}</span>
                        {p.opis && <span className="naglowek__pod-opis">{p.opis}</span>}
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            );
          })}
        </nav>

        <div className="naglowek__dzialania">
          <Link href="/szukaj" className="naglowek__ikona" aria-label="Szukaj w bazie">
            <Search size={17} strokeWidth={2} aria-hidden="true" />
          </Link>
          {zalogowany ? (
            <Link href="/panel" className="naglowek__wejscie naglowek__wejscie--panel"><LayoutDashboard size={15} aria-hidden="true" /> Panel</Link>
          ) : (
            <>
              <Link href="/zaloguj" className="naglowek__wejscie"><LogIn size={15} aria-hidden="true" /> Zaloguj</Link>
              <Link href="/rejestracja" className="naglowek__cta">Wypróbuj 7 dni <ArrowRight size={15} aria-hidden="true" /></Link>
            </>
          )}
        </div>

        <button
          type="button"
          className="naglowek__menu"
          aria-expanded={otwarteMenu}
          aria-label={otwarteMenu ? "Zamknij menu" : "Otwórz menu"}
          onClick={() => ustawOtwarteMenu((v) => !v)}
        >
          {otwarteMenu ? <X size={20} strokeWidth={2} /> : <Menu size={20} strokeWidth={2} />}
        </button>
      </div>

      {otwarteMenu && (
        <nav className="naglowek__waskie" aria-label="Nawigacja główna, widok wąski">
          <div className="lx-pojemnik">
            {NAWIGACJA_GLOWNA.map((g) => (
              <div key={g.nazwa} className="naglowek__waskie-grupa">
                {g.href ? (
                  <Link href={g.href} className="naglowek__waskie-tyt">{g.nazwa}</Link>
                ) : (
                  <p className="naglowek__waskie-tyt">{g.nazwa}</p>
                )}
                {g.pozycje.map((p) => (
                  <Link key={p.href} href={p.href} className="naglowek__waskie-poz">{p.nazwa}</Link>
                ))}
              </div>
            ))}
            <div className="naglowek__waskie-dzialania">
              {zalogowany ? (
                <Link href="/panel" className="naglowek__wejscie naglowek__wejscie--panel"><LayoutDashboard size={15} aria-hidden="true" /> Panel</Link>
              ) : (
                <>
                  <Link href="/zaloguj" className="naglowek__wejscie"><LogIn size={15} aria-hidden="true" /> Zaloguj</Link>
                  <Link href="/rejestracja" className="naglowek__cta">Wypróbuj 7 dni <ArrowRight size={15} aria-hidden="true" /></Link>
                </>
              )}
            </div>
          </div>
        </nav>
      )}
    </header>
  );
}
