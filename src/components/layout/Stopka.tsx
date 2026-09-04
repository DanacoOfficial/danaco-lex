"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Mail, Globe, Lock, Shield, CheckCircle, ArrowRight, ArrowUp, Send, ChevronDown } from "lucide-react";
import { STOPKA } from "@/data/nawigacja";
import { STAN_BAZY, liczba } from "@/data/baza";
import { OKRES_PROBNY_DNI, PRO } from "@/data/cennik";
import Znak from "./Znak";

const WIDOCZNYCH = 6;

/** Kolumna odsyłaczy zrównana z pozostałymi; nadmiar za rozwinięciem — jak w stopce e-kancelarii. */
function Kolumna({ tytul, pozycje, waska }: { tytul: string; pozycje: { href: string; nazwa: string }[]; waska?: boolean }) {
  const [rozwinieta, ustawRozwinieta] = useState(false);
  const ukryte = pozycje.length - WIDOCZNYCH;
  return (
    <div>
      <p className="g-stopka__kol-tyt">{tytul}</p>
      <ul className="g-stopka__kol-lista">
        {pozycje.map((p, i) => (
          <li key={p.href} hidden={!waska && !rozwinieta && i >= WIDOCZNYCH}><Link href={p.href}>{p.nazwa}</Link></li>
        ))}
      </ul>
      {!waska && ukryte > 0 && (
        <button type="button" className="g-stopka__wiecej" aria-expanded={rozwinieta} onClick={() => ustawRozwinieta((v) => !v)}>
          {rozwinieta ? "Pokaż mniej" : `Pokaż więcej (${ukryte})`} <ChevronDown size={14} aria-hidden="true" />
        </button>
      )}
    </div>
  );
}

export default function Stopka() {
  const [naGore, ustawNaGore] = useState(false);
  const [email, ustawEmail] = useState("");
  const [info, ustawInfo] = useState<string | null>(null);
  const [blad, ustawBlad] = useState<string | null>(null);

  useEffect(() => {
    const naPrzewiniecie = () => ustawNaGore(window.scrollY > 600);
    window.addEventListener("scroll", naPrzewiniecie, { passive: true });
    return () => window.removeEventListener("scroll", naPrzewiniecie);
  }, []);

  function zapiszNewsletter(e: React.FormEvent) {
    e.preventDefault();
    ustawBlad(null);
    const adres = email.trim().toLowerCase();
    if (!/^[^\s@]+@[^\s@]+\.[a-zA-Z]{2,63}$/.test(adres) || adres.length > 254) { ustawBlad("Podaj prawidłowy adres e-mail"); return; }
    try {
      const lista = JSON.parse(localStorage.getItem("lex_newsletter") || "[]") as string[];
      if (!lista.includes(adres)) { lista.push(adres); localStorage.setItem("lex_newsletter", JSON.stringify(lista)); }
    } catch { /* pamięć niedostępna — zapis pomijamy */ }
    ustawInfo("Dziękujemy! Powiadomimy Cię, gdy uruchomimy newsletter prawny.");
    ustawEmail("");
    setTimeout(() => ustawInfo(null), 4000);
  }

  return (
    <>
      <footer className="g-stopka">
        <div className="g-stopka__b2b">
          <div className="lx-pojemnik lx-pojemnik--szeroki g-stopka__b2b-w">
            <div className="g-stopka__b2b-karta">
              <div>
                <p className="g-stopka__b2b-tyt">Prowadzisz kancelarię, dział prawny albo uczelnię?</p>
                <p className="g-stopka__b2b-opis">Licencje zespołowe, API do systemów wewnętrznych i materiały dla mediów — osobna oferta Danaco LEX dla instytucji.</p>
              </div>
              <Link href="/dla-kancelarii" className="g-btn g-btn--zloty g-btn--maly">Dla instytucji <ArrowRight size={16} aria-hidden="true" /></Link>
            </div>
          </div>
        </div>

        <div className="lx-pojemnik lx-pojemnik--szeroki g-stopka__glowna">
          <div className="g-stopka__uklad">
            <div className="g-stopka__marka">
              <div className="g-stopka__znak"><Znak wysokosc={44} naCiemnym /></div>
              <p className="g-stopka__opis">Baza polskiego prawa z wyszukiwarką, która układa zapytania za Ciebie. Repozytorium, wynik ze źródłem przy każdym zdaniu, PDF orzeczeń. Pierwsze {OKRES_PROBNY_DNI} dni bezpłatnie, potem {PRO.cena} miesięcznie.</p>
              <div className="g-stopka__kontakt">
                <Link href="/kontakt"><Mail size={14} aria-hidden="true" /> Formularz kontaktowy</Link>
                <a href="https://danaco-lex.pl"><Globe size={14} aria-hidden="true" /> danaco-lex.pl</a>
              </div>
              <div className="g-stopka__odznaki">
                <span><Lock size={11} aria-hidden="true" /> SSL/TLS</span>
                <span><Shield size={11} aria-hidden="true" /> RODO</span>
                <span><CheckCircle size={11} aria-hidden="true" /> Konto bez hasła</span>
                <span>🇪🇺 Serwery UE</span>
              </div>
              <Link href="/rejestracja" className="g-btn g-btn--zloty g-btn--maly g-stopka__cta">Wypróbuj {OKRES_PROBNY_DNI} dni <ArrowRight size={14} aria-hidden="true" /></Link>
              <p className="g-stopka__dowod"><strong>{liczba(STAN_BAZY.orzeczenia)}</strong> orzeczeń i <strong>{liczba(STAN_BAZY.artykuly)}</strong> przepisów · stan na {STAN_BAZY.data}</p>
              <div>
                <p className="g-stopka__newsletter-tyt">Newsletter prawny</p>
                <form onSubmit={zapiszNewsletter} className="g-stopka__newsletter">
                  <label htmlFor="newsletter-email" className="przeskocz-etykieta">Adres e-mail do newslettera</label>
                  <input id="newsletter-email" type="email" value={email} onChange={(e) => ustawEmail(e.target.value)} placeholder="Twój e-mail" />
                  <button type="submit" aria-label="Zapisz się do newslettera"><Send size={13} aria-hidden="true" /></button>
                </form>
                {blad && <p className="g-stopka__newsletter-blad">{blad}</p>}
                {info && <p className="g-stopka__newsletter-info">{info}</p>}
              </div>
            </div>

            <nav className="g-stopka__kolumny" aria-label="Odsyłacze stopki">
              {STOPKA.map((g) => <Kolumna key={g.tytul} tytul={g.tytul} pozycje={g.pozycje} />)}
            </nav>
            <nav className="g-stopka__kolumny-waskie" aria-label="Odsyłacze stopki, widok wąski">
              {STOPKA.map((g) => <Kolumna key={g.tytul} tytul={g.tytul} pozycje={g.pozycje} waska />)}
            </nav>
          </div>

          <div className="g-stopka__dol">
            <div className="g-stopka__dol-rzad">
              <p>Płatności: karta · Operator: Stripe (PCI DSS Level 1) · faktura do każdej płatności</p>
              <Link href="/mapa-strony">Mapa strony</Link>
            </div>
            <div className="g-stopka__dol-rzad">
              <p>danaco-lex.pl · Danaco LEX v1.0.0 · &copy; {new Date().getFullYear()} Danaco Holding Group. Wszelkie prawa zastrzeżone.</p>
              <p>Serwis udostępnia materiał źródłowy. Nie stanowi porady prawnej i nie zastępuje adwokata lub radcy prawnego.</p>
            </div>
          </div>
        </div>
      </footer>

      {naGore && (
        <button type="button" className="g-na-gore" onClick={() => window.scrollTo({ top: 0, behavior: "smooth" })} aria-label="Wróć na górę strony">
          <ArrowUp size={18} aria-hidden="true" />
        </button>
      )}
    </>
  );
}
