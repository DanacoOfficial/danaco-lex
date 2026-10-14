import type { Metadata } from "next";
import Link from "next/link";
import { redirect } from "next/navigation";
import { sesja } from "@/lib/sesja";
import { komunikat } from "@/lib/konta";

export const metadata: Metadata = { title: "Usunięcie konta", robots: { index: false, follow: false } };

export default async function Strona({ searchParams }: { searchParams: Promise<{ blad?: string }> }) {
  const s = await sesja();
  if (!s.ok || !s.zalogowany) redirect("/zaloguj?powrot=/wypisz");
  const { blad } = await searchParams;
  return (
    <section className="sekcja lx-pojemnik">
      <div className="bramka">
        <div className="bramka__tresc">
          <p className="sekcja__nad"><Link href="/panel">Panel</Link> · Usunięcie konta</p>
          <h1 className="sekcja__tytul">Usunąć konto?</h1>
          <p className="sekcja__lead">
            Usuwamy adres poczty, sesje i zapisane materiały. Treść wcześniejszych pytań zostaje
            zanonimizowana, a liczniki biegów pozostają w statystykach bez powiązania z osobą.
            Tej operacji nie da się cofnąć.
          </p>
          <p className="konto__drobne">Aktywną subskrypcję trzeba najpierw wyłączyć w <Link href="/panel/subskrypcja">panelu subskrypcji</Link>.</p>
        </div>
        <form className="lx-karta bramka__karta konto__formularz" action="/api/konto/wypisz" method="post">
          <h2 className="karta__tytul">Potwierdzenie</h2>
          {blad && <p className="lx-pole__blad" role="alert">{blad === "potwierdzenie" ? "Wpisz słowo USUWAM." : komunikat(blad)}</p>}
          <div className="lx-pole">
            <label className="lx-pole__etykieta" htmlFor="potwierdzam">Wpisz słowo USUWAM</label>
            <input id="potwierdzam" name="potwierdzam" className="lx-pole__wejscie" autoComplete="off" required />
          </div>
          <button type="submit" className="lx-btn lx-btn--obrys konto__przycisk konto__przycisk--uwaga">Usuń konto bezpowrotnie</button>
        </form>
      </div>
    </section>
  );
}
