import Link from "next/link";
import type { ReactNode } from "react";
import { dataPl, naZdaniu, numerPozycji, tezaWykazu, SADY_NAZWY, type OrzeczenieSkrot } from "@/lib/repo";

/** Nagłówek strony repozytorium: ścieżka, tytuł, lead, po prawej narzędzia. */
export function NaglowekRepo({ sciezka, tytul, lead, children, narzedzia }: {
  sciezka: { href?: string; nazwa: string }[]; tytul: ReactNode; lead?: ReactNode; children?: ReactNode; narzedzia?: ReactNode;
}) {
  return (
    <header className="repo-naglowek">
      <p className="sekcja__nad repo-naglowek__sciezka">
        <Link href="/repo">Repozytorium</Link>
        {sciezka.map((s, i) => (
          <span key={i}> · {s.href ? <Link href={s.href}>{s.nazwa}</Link> : s.nazwa}</span>
        ))}
      </p>
      <div className="repo-naglowek__rzad">
        <div>
          <h1 className="sekcja__tytul repo-naglowek__tytul">{tytul}</h1>
          {lead && <p className="sekcja__lead repo-naglowek__lead">{lead}</p>}
          {children}
        </div>
        {narzedzia && <div className="repo-naglowek__narzedzia">{narzedzia}</div>}
      </div>
    </header>
  );
}

export function Stronicowanie({ razem, strona, naStrone, baza, przyblizone }: { razem: number; strona: number; naStrone: number; baza: string; przyblizone?: boolean }) {
  const stron = Math.max(1, Math.ceil(Math.min(razem, 5000) / naStrone));
  if (stron <= 1) return null;
  const sep = baza.includes("?") ? "&" : "?";
  return (
    <nav className="stronicowanie" aria-label="Strony wyników">
      <span>Strona {strona} z {stron}{przyblizone ? " (co najmniej)" : ""}</span>
      {strona > 1 && <Link href={`${baza}${sep}strona=${strona - 1}`} className="lx-btn lx-btn--obrys">&larr; Poprzednia</Link>}
      {strona < stron && <Link href={`${baza}${sep}strona=${strona + 1}`} className="lx-btn lx-btn--obrys">Następna &rarr;</Link>}
    </nav>
  );
}

/**
 * Wykaz orzeczeń wg § 7: sama teza (a gdy jej brak — tytuł), bez ucinania
 * wielokropkiem. Dłuższa teza kończy się na zdaniu, reszta stoi za „Pokaż
 * więcej”; pełne uzasadnienie otwiera dokument orzeczenia. Nad wierszem
 * numer pozycji `DanacoLex<numer>`.
 */
export function ListaOrzeczen({ orzeczenia, pusta }: { orzeczenia: OrzeczenieSkrot[]; pusta?: string }) {
  if (orzeczenia.length === 0) return <p className="repo__opis">{pusta || "Brak orzeczeń spełniających warunki."}</p>;
  return (
    <div className="repo-orzeczenia">
      {orzeczenia.map((o) => {
        const teza = tezaWykazu(o);
        const [widoczna, reszta] = naZdaniu(teza);
        const numer = numerPozycji(o);
        return (
          <article key={o.id} className="repo-orz">
            <div className="repo-orz__gora">
              <Link href={`/repo/orzeczenia/${o.id}`} className="repo-orz__sygnatura">{o.sygnatura}</Link>
              {numer && <span className="repo-orz__numer">{numer}</span>}
              <span className="repo-orz__meta">
                {SADY_NAZWY[o.sad_typ] || o.sad}
                {o.data_wyroku ? ` · ${dataPl(o.data_wyroku)}` : ""}
                {o.teza_pochodna ? " · teza pochodna" : ""}
              </span>
            </div>
            {teza ? (
              <div className="repo-orz__teza">
                <p>{widoczna}</p>
                {reszta && (
                  <details className="repo-orz__wiecej">
                    <summary>Pokaż więcej</summary>
                    <p>{reszta}</p>
                  </details>
                )}
              </div>
            ) : (
              <p className="repo-orz__teza repo-orz__teza--brak">Baza nie ma tezy tego orzeczenia; pełny tekst jest w dokumencie.</p>
            )}
            <p className="repo-orz__stopka">
              <Link href={`/repo/orzeczenia/${o.id}`}>Pełne uzasadnienie</Link>
              {" · "}
              <Link href={`/repo/orzeczenia/${o.id}/pdf`}>PDF</Link>
              {" · "}
              <Link href="/repo/orzecznictwo">Drzewo orzecznictwa</Link>
            </p>
          </article>
        );
      })}
    </div>
  );
}

export function StanAktu({ grupa, surowy, klasa }: { grupa: string; surowy?: string | null; klasa: string }) {
  const nazwa = ({ obowiazujacy: "obowiązujący", uchylony: "uchylony", tekst_jednolity: "tekst jednolity", wygasly: "wygasły", jednorazowy: "jednorazowy", bez_statusu: surowy || "bez statusu" } as Record<string, string>)[grupa] || surowy || "";
  return <span className={klasa}>{nazwa}</span>;
}

export function Niedostepne({ kod }: { kod: string }) {
  const tresc: Record<string, string> = {
    brak_polaczenia: "Usługa odczytu bazy nie odpowiada. Spróbuj za chwilę.",
    baza_zajeta: "Baza jest w tej chwili aktualizowana. Spróbuj za chwilę.",
    brak_sekretu: "Repozytorium nie jest skonfigurowane na tym serwerze.",
    puste_zapytanie: "Wpisz co najmniej jedno słowo.",
  };
  return (
    <section className="sekcja lx-pojemnik">
      <h1 className="sekcja__tytul">Repozytorium chwilowo niedostępne</h1>
      <p className="sekcja__lead">{tresc[kod] || "Nie udało się pobrać danych z bazy."} <Link href="/status">Stan usługi</Link>.</p>
    </section>
  );
}
